"""Hold-to-talk key handling. The detector is pure logic; pynput wiring is separate."""

from collections.abc import Callable


class HoldDetector:
    """Turns raw press/release events into one on_hold_start / on_hold_end pair.

    Holding a key makes the OS send repeated press events; those are ignored.
    """

    def __init__(self, key, on_hold_start: Callable[[], None], on_hold_end: Callable[[], None]) -> None:
        self._key = key
        self._on_start = on_hold_start
        self._on_end = on_hold_end
        self._held = False

    def press(self, key) -> None:
        if key == self._key and not self._held:
            self._held = True
            self._on_start()

    def release(self, key) -> None:
        if key == self._key and self._held:
            self._held = False
            self._on_end()


HOTKEY_CHOICES = {
    "right_option": "alt_r",
    "right_command": "cmd_r",
    "right_control": "ctrl_r",
}


def listen(on_hold_start: Callable[[], None], on_hold_end: Callable[[], None], key_name: str = "right_option"):
    """Start a global listener for the chosen key. Returns the running pynput listener.

    Needs macOS Input Monitoring permission for the host app (e.g. Terminal).
    """
    from pynput import keyboard  # lazy: importing may touch macOS APIs

    key = getattr(keyboard.Key, HOTKEY_CHOICES[key_name])
    detector = HoldDetector(key, on_hold_start, on_hold_end)
    listener = keyboard.Listener(on_press=detector.press, on_release=detector.release)
    listener.start()
    return listener
