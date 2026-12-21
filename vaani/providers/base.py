"""Provider interfaces. Anything with these methods works (structural typing)."""

from typing import Protocol

from vaani.lenses import Lens


class Transcriber(Protocol):
    def transcribe(self, wav: bytes) -> str: ...


class Formatter(Protocol):
    def format(self, text: str, lens: Lens) -> str: ...
