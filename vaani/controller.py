"""State machine that ties hotkey, recorder, pipeline, history and paste together.

IDLE -> RECORDING -> PROCESSING -> IDLE   (errors report via notify and return to IDLE)
One dictation at a time: presses while busy are ignored.
"""

import threading
from collections.abc import Callable
from enum import Enum

from vaani.errors import PasteBlockedError, VaaniError
from vaani.history import Entry, HistoryStore
from vaani.lenses import get_lens
from vaani.paste import PasteService
from vaani.pipeline import Pipeline
from vaani.settings import Settings


class State(Enum):
    IDLE = "idle"
    RECORDING = "recording"
    PROCESSING = "processing"
    ERROR = "error"


def run_in_thread(fn: Callable[[], None]) -> None:
    threading.Thread(target=fn, daemon=True).start()


class Controller:
    def __init__(
        self,
        recorder,
        pipeline_factory: Callable[[], Pipeline],
        paste: PasteService,
        history: HistoryStore,
        get_settings: Callable[[], Settings],
        notify: Callable[[str, bool], None],
        on_state: Callable[[State], None],
        run_async: Callable[[Callable[[], None]], None] = run_in_thread,
    ) -> None:
        self._recorder = recorder
        self._pipeline_factory = pipeline_factory  # built per dictation so key changes apply at once
        self._paste = paste
        self._history = history
        self._get_settings = get_settings
        self._notify = notify
        self._on_state = on_state
        self._run_async = run_async
        self._lock = threading.Lock()
        self.state = State.IDLE

    # --- hotkey events (called from the listener thread) ---

    def on_hold_start(self) -> None:
        with self._lock:
            if self.state is not State.IDLE:
                return
            self.state = State.RECORDING
        try:
            self._recorder.start()
        except Exception as exc:  # I/O boundary: PortAudio errors have many types
            self._fail(f"Microphone unavailable ({type(exc).__name__}). Check mic permission.")
            return
        self._on_state(State.RECORDING)

    def on_hold_end(self) -> None:
        with self._lock:
            if self.state is not State.RECORDING:
                return
            wav = self._recorder.stop()
            if wav is None:  # too short: accidental tap
                self.state = State.IDLE
                self._on_state(State.IDLE)
                return
            self.state = State.PROCESSING
        self._on_state(State.PROCESSING)
        self._run_async(lambda: self._process(wav))

    # --- other actions ---

    def rerun(self, entry: Entry, lens_name: str) -> str:
        """Re-format a saved transcript with another Lens. Returns the new text."""
        settings = self._get_settings()
        lens = get_lens(lens_name, settings.custom_lenses)
        return self._pipeline_factory().reformat(entry.raw, lens).final

    # --- internals ---

    def _process(self, wav: bytes) -> None:
        try:
            settings = self._get_settings()
            try:
                lens = get_lens(settings.default_lens, settings.custom_lenses)
            except ValueError:
                lens = get_lens("plain")
                self._notify(f"Unknown Lens '{settings.default_lens}', using plain.", False)
            result = self._pipeline_factory().run(wav, lens)
            self._history.enabled = settings.history_enabled
            self._history.add(lens.name, result.raw, result.final)
            if result.warning:
                self._notify(result.warning, False)
            self._paste.paste(result.final)
        except PasteBlockedError as exc:
            self._notify(str(exc), False)
        except VaaniError as exc:
            self._notify(str(exc), True)
            self._on_state(State.ERROR)
        except Exception as exc:  # never leave the app stuck in PROCESSING
            self._notify(f"Unexpected error ({type(exc).__name__}).", True)
            self._on_state(State.ERROR)
        finally:
            with self._lock:
                self.state = State.IDLE
            self._on_state(State.IDLE)

    def _fail(self, message: str) -> None:
        with self._lock:
            self.state = State.IDLE
        self._notify(message, True)
        self._on_state(State.ERROR)
        self._on_state(State.IDLE)
