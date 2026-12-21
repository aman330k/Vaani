"""Core flow: audio bytes -> raw transcript -> styled text."""

from dataclasses import dataclass

from vaani.errors import NoSpeechError, VaaniError
from vaani.lenses import Lens
from vaani.providers.base import Formatter, Transcriber


@dataclass(frozen=True)
class Result:
    raw: str
    final: str
    warning: str | None = None


class Pipeline:
    def __init__(self, transcriber: Transcriber, formatter: Formatter) -> None:
        self._transcriber = transcriber
        self._formatter = formatter

    def run(self, wav: bytes, lens: Lens) -> Result:
        raw = self._transcriber.transcribe(wav).strip()
        if not raw:
            raise NoSpeechError("No speech detected")
        return self.reformat(raw, lens)

    def reformat(self, raw: str, lens: Lens) -> Result:
        """Cleanup step alone. Also used to re-run a saved transcript with another Lens."""
        try:
            final = self._formatter.format(raw, lens) or raw
        except VaaniError as exc:
            # A dictation is never lost: fall back to the raw transcript.
            return Result(raw=raw, final=raw, warning=f"Cleanup skipped: {exc}")
        return Result(raw=raw, final=final)
