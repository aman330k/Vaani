"""Thin macOS adapters (PyObjC). Kept tiny and logic-free; verified manually, not unit-tested."""

import subprocess

# Fixed URLs only; never built from user input.
PRIVACY_PANES = {
    "accessibility": "x-apple.systempreferences:com.apple.preference.security?Privacy_Accessibility",
    "input_monitoring": "x-apple.systempreferences:com.apple.preference.security?Privacy_ListenEvent",
    "microphone": "x-apple.systempreferences:com.apple.preference.security?Privacy_Microphone",
}

_KEYCODE_V = 9


def accessibility_trusted() -> bool:
    from ApplicationServices import AXIsProcessTrusted

    return bool(AXIsProcessTrusted())


def input_monitoring_granted() -> bool:
    """Preflight only: never triggers the permission prompt."""
    import Quartz

    check = getattr(Quartz, "CGPreflightListenEventAccess", None)
    return bool(check()) if check else True


def open_privacy_pane(name: str) -> None:
    subprocess.run(["open", PRIVACY_PANES[name]], check=False)


class MacClipboard:
    """General pasteboard. Snapshots every item and type so images/files survive a paste."""

    def __init__(self) -> None:
        from AppKit import NSPasteboard

        self._pb = NSPasteboard.generalPasteboard()

    def snapshot(self) -> list[dict]:
        items = []
        for item in self._pb.pasteboardItems() or []:
            data = {t: item.dataForType_(t) for t in item.types()}
            items.append({t: d for t, d in data.items() if d is not None})
        return items

    def set_text(self, text: str) -> None:
        from AppKit import NSPasteboardTypeString

        self._pb.clearContents()
        self._pb.setString_forType_(text, NSPasteboardTypeString)

    def change_count(self) -> int:
        return int(self._pb.changeCount())

    def restore(self, snapshot: list[dict]) -> None:
        from AppKit import NSPasteboardItem

        self._pb.clearContents()
        items = []
        for data_by_type in snapshot:
            item = NSPasteboardItem.alloc().init()
            for type_, data in data_by_type.items():
                item.setData_forType_(data, type_)
            items.append(item)
        if items:
            self._pb.writeObjects_(items)


class MacKeySender:
    def send_paste(self) -> None:
        import Quartz

        for key_down in (True, False):
            event = Quartz.CGEventCreateKeyboardEvent(None, _KEYCODE_V, key_down)
            Quartz.CGEventSetFlags(event, Quartz.kCGEventFlagMaskCommand)
            Quartz.CGEventPost(Quartz.kCGHIDEventTap, event)
