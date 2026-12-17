from pathlib import Path

import pytest
from PySide6.QtCore import Qt

from vgforma_ui import PRESETS, Checkbox, ComboBox, RadioGroup, Switch, TextInput, ThemeError, ThemeManager
from vgforma_ui.theme.schema import parse_document

_SAMPLE = Path(__file__).parents[2] / "docs" / "examples" / "choice-controls.json"


@pytest.mark.parametrize("mode", ("light", "dark"))
@pytest.mark.parametrize("preset", PRESETS)
def test_defaults_follow_presets_and_density(qapp, preset, mode):
    manager = ThemeManager.install(qapp, preset=preset, mode=mode)
    for density in ("compact", "normal", "comfortable"):
        manager.set_density(density)
        theme = manager.snapshot
        combo, check, radio, switch = (theme.control(kind)
                                      for kind in ("combo_box", "checkbox", "radio_group", "switch"))
        assert combo.metric("radius") == theme.radius("md")
        assert combo.color("border") == theme.color("control_border")
        assert combo.color("option_selected") == theme.color("selection")
        assert check.metric("indicator_size") == radio.metric("indicator_size") == theme.control_height("sm") * 2 // 3
        assert switch.metric("width") == theme.control_height("md")
        assert switch.color("checked_hover") == theme.color("accent_hover")


def test_input_fallback_and_component_override_precedence(qapp):
    document = {
        "schema_version": 2,
        "id": "choice",
        "extends": "mist",
        "extra": {"brand": "#6551A4"},
        "components": {
            "input": {"radius": 13, "background": "#DDEEFF", "border": "#214365"},
            "combo_box": {"radius": 4, "border": "@extra.brand", "option_marker": "@accent"},
        },
    }
    manager = ThemeManager.install(qapp, theme=document)
    theme = manager.snapshot
    combo = theme.control("combo_box")
    assert combo.metric("radius") == 4
    assert combo.color("background") == "#DDEEFF"
    assert combo.color("hover") != combo.color("background")
    assert combo.color("border") == "#6551A4"
    assert theme.components["input"]["border"] == "#214365"
    manager.set_overrides({"color.accent": "#123456"})
    assert manager.snapshot.control("combo_box").color("option_marker") == "#123456"
    with pytest.raises(TypeError):
        combo.colors["background"] = "#000000"


def test_live_theme_change_changes_only_target_controls(qapp, qtbot):
    manager = ThemeManager.install(qapp, preset="mist", mode="light")
    combo = ComboBox("Library", ["Recent", "All"])
    checkbox = Checkbox("Include folders", state=Qt.CheckState.Checked)
    radio = RadioGroup("Sort by", [("name", "Name"), ("date", "Date")])
    switch = Switch("Previews", checked=True)
    field = TextInput("Keep")
    for widget in (combo, checkbox, radio, switch, field):
        qtbot.addWidget(widget)
    combo.setCurrentIndex(1)
    radio.set_selected("date")
    old_width = switch.sizeHint().width()
    old_field_image = field.grab().toImage()
    old_checkbox = checkbox.grab().toImage()
    old_radio = radio.grab().toImage()
    manager.load_theme(parse_document(_SAMPLE.read_bytes()))
    theme = manager.snapshot
    assert switch.sizeHint().width() > old_width
    assert combo.currentIndex() == 1 and checkbox.isChecked() and switch.isChecked()
    assert radio.selected() == "date" and field.text() == "Keep"
    assert field.grab().toImage() == old_field_image
    assert checkbox.grab().toImage() != old_checkbox
    assert radio.grab().toImage() != old_radio
    assert theme.control("checkbox").color("checked_background") == "#5C4BA4"
    assert theme.control("radio_group").color("checked_background") == "#805019"
    assert theme.control("switch").color("checked_background") == "#147B62"


@pytest.mark.parametrize("field,value", (("width", 0), ("focus_width", True), ("checked_hover", "@extra.missing"),
                                         ("unknown", "#000000")))
def test_invalid_control_theme_is_rejected_atomically(qapp, field, value):
    manager = ThemeManager.install(qapp)
    previous = manager.snapshot
    with pytest.raises(ThemeError) as error:
        manager.load_theme({
            "schema_version": 2, "id": "invalid", "extends": "mist",
            "components": {"switch": {field: value}},
        })
    assert error.value.path == f"$.components.switch.{field}"
    assert manager.snapshot is previous


def test_switch_motion_override_yields_to_reduced_motion(qapp):
    manager = ThemeManager.install(qapp, theme={
        "schema_version": 2, "id": "motion", "extends": "mist", "components": {"switch": {"motion": 200}},
    })
    assert manager.snapshot.control("switch").metric("motion") == 200
    manager.set_reduced_motion(True)
    assert manager.snapshot.control("switch").metric("motion") == 0
