import pytest

from vaani.errors import PasteBlockedError
from vaani.paste import PasteService


class FakeClipboard:
    def __init__(self, content="old"):
        self.content, self.count, self.log = content, 0, []

    def snapshot(self):
        return self.content

    def set_text(self, text):
        self.content, self.count = text, self.count + 1
        self.log.append(("set", text))

    def change_count(self):
        return self.count

    def restore(self, snapshot):
        self.content = snapshot
        self.log.append(("restore", snapshot))


class FakeSender:
    def __init__(self, clipboard, on_paste=None):
        self.pasted, self._clipboard, self._on_paste = [], clipboard, on_paste

    def send_paste(self):
        self.pasted.append(self._clipboard.content)
        if self._on_paste:
            self._on_paste()


def service(clipboard, sender, trusted=True):
    return PasteService(clipboard, sender, lambda: trusted, restore_delay=0, sleep=lambda s: None)


def test_pastes_text_then_restores_previous_clipboard():
    cb = FakeClipboard("old")
    sender = FakeSender(cb)
    service(cb, sender).paste("hello")
    assert sender.pasted == ["hello"]  # the target app saw our text
    assert cb.content == "old"  # and the user's clipboard came back


def test_does_not_clobber_clipboard_changed_during_paste():
    cb = FakeClipboard("old")
    sender = FakeSender(cb, on_paste=lambda: cb.set_text("user copied something"))
    service(cb, sender).paste("hello")
    assert cb.content == "user copied something"


def test_without_accessibility_leaves_text_on_clipboard_and_raises():
    cb = FakeClipboard("old")
    sender = FakeSender(cb)
    with pytest.raises(PasteBlockedError):
        service(cb, sender, trusted=False).paste("hello")
    assert cb.content == "hello"
    assert sender.pasted == []
