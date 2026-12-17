from pathlib import Path

import pytest

from vgforma_ui import PRESETS, Card, LoadingOverlay, ProgressBar, Slider, ThemeError, ThemeManager
from vgforma_ui.theme.schema import parse_document

_SAMPLE = Path(__file__).parents[2] / "docs" / "examples" / "feedback-controls.json"


@pytest.mark.parametrize("preset", PRESETS)
@pytest.mark.parametrize("mode", ("light", "dark"))
def test_feedback_defaults_follow_preset(qapp, preset, mode):
    manager = ThemeManager.install(qapp, preset=preset, mode=mode)
    theme = manager.snapshot
    assert theme.control("slider").color("hover") == theme.color("accent_hover")
    assert theme.control("slider").metric("track_width") == theme.border("emphasis") * 2
    progress = theme.control("progress_bar")
    assert progress.metric("busy_cycle_duration") == theme.motion("slow") * 6
    assert progress.metric("thickness_sm") == theme.space(1)
    assert theme.control("loading_overlay").metric("minimum_visible") == 300


def test_feedback_styles_are_isolated_and_states_survive(qapp, qtbot):
    manager = ThemeManager.install(qapp, preset="mist", mode="light")
    manager.set_reduced_motion(True)
    slider = Slider("Zoom", value=60)
    progress = ProgressBar()
    progress.setValue(60)
    card = Card(elevation="raised")
    overlay = LoadingOverlay(Card(), icon="download", show_delay_ms=0)
    for widget in (slider, progress, card, overlay):
        qtbot.addWidget(widget)
        widget.resize(300, 190 if widget is overlay else 40)
    overlay.show()
    overlay.begin("Exporting")
    before = card.grab().toImage()
    manager.load_theme(parse_document(_SAMPLE.read_bytes()))
    assert slider.value() == 60 and progress.value() == 60 and overlay.is_busy()
    assert card.grab().toImage() == before
    assert progress._rail.name() == manager.snapshot.color("border").lower()
    assert slider.grab().toImage().pixelColor(60, slider.height() // 2).name() == "#8755bc"
    assert progress.grab().toImage().pixelColor(60, progress.height() // 2).name() == (
        manager.snapshot.color("success").lower()
    )
    assert overlay._badge.grab().toImage().pixelColor(5, 8).name() == "#5c4ba4"


def test_overlay_constructor_wins_and_theme_change_does_not_retime_active_operation(qapp, qtbot):
    manager = ThemeManager.install(qapp, theme=parse_document(_SAMPLE.read_bytes()))
    overlay = LoadingOverlay(Card(), show_delay_ms=0)
    qtbot.addWidget(overlay)
    overlay.show()
    overlay.begin("Exporting")
    assert overlay._cover.isVisible()
    assert overlay._visible_timer.interval() == 360
    manager.set_preset("minimal")
    assert overlay._visible_timer.interval() == 360
    overlay.finish()
    qtbot.waitUntil(lambda: not overlay.is_busy())
    overlay.begin("Another export")
    assert overlay._visible_timer.interval() == 300


def test_progress_custom_motion_obeys_reduced_motion(qapp, qtbot):
    manager = ThemeManager.install(qapp, theme=parse_document(_SAMPLE.read_bytes()))
    bar = ProgressBar()
    qtbot.addWidget(bar)
    bar.show()
    assert bar._fill.duration() == 140
    manager.set_reduced_motion(True)
    assert bar._fill.duration() == bar._motion.duration() == 0


@pytest.mark.parametrize(("kind", "field", "value"), [
    ("slider", "track_width", 17),
    ("progress_bar", "busy_cycle_duration", True),
    ("loading_overlay", "panel_width", 10),
    ("loading_overlay", "badge_background", "@extra.missing"),
])
def test_invalid_feedback_tokens_are_rejected_atomically(qapp, kind, field, value):
    manager = ThemeManager.install(qapp)
    previous = manager.snapshot
    with pytest.raises(ThemeError) as error:
        manager.load_theme({
            "schema_version": 2, "id": "bad-feedback", "extends": "mist",
            "components": {kind: {field: value}},
        })
    assert error.value.path == f"$.components.{kind}.{field}"
    assert manager.snapshot is previous
