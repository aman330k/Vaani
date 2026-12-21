"""Floating status pill shown while dictating. Must be used from the main (UI) thread."""

from collections.abc import Iterable

BARS = "▁▂▃▄▅▆▇█"
WIDTH, HEIGHT = 240, 44


def render_bars(levels: Iterable[float], width: int = 12) -> str:
    """Rolling waveform text: one block character per recent loudness sample (0..1)."""
    recent = list(levels)[-width:]
    recent = [0.0] * (width - len(recent)) + recent
    top = len(BARS) - 1
    return "".join(BARS[max(0, min(top, int(level * len(BARS))))] for level in recent)


class Pill:
    def __init__(self) -> None:
        from AppKit import (
            NSBackingStoreBuffered,
            NSColor,
            NSFont,
            NSFontWeightMedium,
            NSPanel,
            NSScreen,
            NSStatusWindowLevel,
            NSTextAlignmentCenter,
            NSTextField,
            NSWindowCollectionBehaviorCanJoinAllSpaces,
            NSWindowCollectionBehaviorFullScreenAuxiliary,
            NSWindowCollectionBehaviorStationary,
            NSWindowStyleMaskBorderless,
            NSWindowStyleMaskNonactivatingPanel,
        )
        from Foundation import NSMakeRect

        screen = NSScreen.mainScreen().frame()
        x = screen.origin.x + (screen.size.width - WIDTH) / 2
        y = screen.origin.y + 90
        panel = NSPanel.alloc().initWithContentRect_styleMask_backing_defer_(
            NSMakeRect(x, y, WIDTH, HEIGHT),
            NSWindowStyleMaskBorderless | NSWindowStyleMaskNonactivatingPanel,
            NSBackingStoreBuffered,
            False,
        )
        panel.setLevel_(NSStatusWindowLevel)
        panel.setOpaque_(False)
        panel.setBackgroundColor_(NSColor.clearColor())
        panel.setIgnoresMouseEvents_(True)  # never steals clicks or focus
        panel.setReleasedWhenClosed_(False)
        panel.setCollectionBehavior_(
            NSWindowCollectionBehaviorCanJoinAllSpaces
            | NSWindowCollectionBehaviorStationary
            | NSWindowCollectionBehaviorFullScreenAuxiliary
        )
        content = panel.contentView()
        content.setWantsLayer_(True)
        layer = content.layer()
        layer.setCornerRadius_(HEIGHT / 2)
        layer.setBackgroundColor_(NSColor.colorWithCalibratedWhite_alpha_(0.08, 0.92).CGColor())

        label = NSTextField.labelWithString_("")
        label.setFrame_(NSMakeRect(0, (HEIGHT - 20) / 2, WIDTH, 20))
        label.setTextColor_(NSColor.whiteColor())
        label.setFont_(NSFont.monospacedSystemFontOfSize_weight_(14, NSFontWeightMedium))
        label.setAlignment_(NSTextAlignmentCenter)
        content.addSubview_(label)

        self._panel, self._label = panel, label

    def show(self, text: str) -> None:
        self._label.setStringValue_(text)
        self._panel.orderFrontRegardless()

    def hide(self) -> None:
        self._panel.orderOut_(None)
