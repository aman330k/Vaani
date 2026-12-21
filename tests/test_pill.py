from vaani.pill import BARS, render_bars


def test_pads_short_history_with_lowest_bar():
    assert render_bars([1.0], width=3) == BARS[0] * 2 + BARS[-1]


def test_keeps_only_latest_samples():
    assert len(render_bars([0.5] * 50, width=12)) == 12


def test_out_of_range_levels_are_clamped():
    assert render_bars([-1, 2], width=2) == BARS[0] + BARS[-1]
