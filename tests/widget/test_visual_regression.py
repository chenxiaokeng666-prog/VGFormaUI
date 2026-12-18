"""Visual regression and benchmark smoke tests (9.4, 9.5)."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))

import benchmarks  # noqa: E402
import visual_regression  # noqa: E402


def test_visual_regression_scenes_are_distinct_and_deterministic(qapp):
    light_1 = visual_regression.render_scene(qapp, "mist", "light")
    dark = visual_regression.render_scene(qapp, "mist", "dark")
    hc = visual_regression.render_scene(qapp, "high-contrast", "dark")
    light_2 = visual_regression.render_scene(qapp, "mist", "light")

    assert not light_1.isNull() and not dark.isNull() and not hc.isNull()
    assert visual_regression.diff_ratio(light_1, dark) > 0.1
    assert visual_regression.diff_ratio(dark, hc) > 0.05
    assert visual_regression.diff_ratio(light_1, light_2) <= 0.002


def test_benchmarks_run_cleanly(qapp):
    switch_ms = benchmarks.measure_theme_switch_ms(qapp, rounds=2)
    scroll_ms = benchmarks.measure_scroll_100k_ms(qapp)
    assert switch_ms >= 0 and scroll_ms >= 0
