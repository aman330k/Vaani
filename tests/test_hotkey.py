from vaani.hotkey import HoldDetector


def make():
    events = []
    detector = HoldDetector("alt_r", lambda: events.append("start"), lambda: events.append("end"))
    return detector, events


def test_hold_fires_start_then_end():
    detector, events = make()
    detector.press("alt_r")
    detector.release("alt_r")
    assert events == ["start", "end"]


def test_key_repeat_presses_fire_start_once():
    detector, events = make()
    for _ in range(5):
        detector.press("alt_r")
    detector.release("alt_r")
    assert events == ["start", "end"]


def test_other_keys_ignored():
    detector, events = make()
    detector.press("alt_l")
    detector.release("alt_l")
    assert events == []


def test_release_without_press_ignored():
    detector, events = make()
    detector.release("alt_r")
    assert events == []


def test_can_hold_again_after_release():
    detector, events = make()
    for _ in range(2):
        detector.press("alt_r")
        detector.release("alt_r")
    assert events == ["start", "end", "start", "end"]
