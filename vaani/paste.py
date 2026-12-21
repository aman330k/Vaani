"""Paste logic. OS specifics (pasteboard, key events) are injected; see macos.py."""

import time
from collections.abc import Callable
from typing import Any, Protocol

from vaani import config
from vaani.errors import PasteBlockedError


class Clipboard(Protocol):
    def snapshot(self) -> Any: ...
    def set_text(self, text: str) -> None: ...
    def change_count(self) -> int: ...
    def restore(self, snapshot: Any) -> None: ...


class KeySender(Protocol):
    def send_paste(self) -> None: ...


class PasteService:
    """Puts text at the cursor via ⌘V, then restores whatever was on the clipboard."""

    def __init__(
        self,
        clipboard: Clipboard,
        sender: KeySender,
        is_trusted: Callable[[], bool],
        restore_delay: float = config.PASTE_RESTORE_DELAY_SECONDS,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self._clipboard = clipboard
        self._sender = sender
        self._is_trusted = is_trusted
        self._restore_delay = restore_delay
        self._sleep = sleep

    def paste(self, text: str) -> None:
        if not self._is_trusted():
            # Can't synthesize ⌘V without Accessibility: leave text for a manual paste.
            self._clipboard.set_text(text)
            raise PasteBlockedError("Accessibility permission missing. Text copied; press ⌘V to paste.")
        previous = self._clipboard.snapshot()
        self._clipboard.set_text(text)
        ours = self._clipboard.change_count()
        self._sender.send_paste()
        self._sleep(self._restore_delay)
        # If something else wrote to the clipboard meanwhile, don't clobber it.
        if self._clipboard.change_count() == ours:
            self._clipboard.restore(previous)
