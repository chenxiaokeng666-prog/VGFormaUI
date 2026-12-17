from pathlib import Path

import pytest
from PySide6.QtCore import Qt
from PySide6.QtGui import QAction, QIcon, QPixmap
from PySide6.QtWidgets import QRadioButton, QWidget

from vgforma_ui import (
    PRESETS,
    AccentPicker,
    IconButton,
    ListItem,
    SequenceProvider,
    SettingsExpander,
    ThemeError,
    ThemeManager,
    VirtualList,
)
from vgforma_ui.theme.accents import accent_colors
from vgforma_ui.theme.schema import parse_document

_SAMPLE = Path(__file__).parents[2] / "docs" / "examples" / "settings-list.json"


@pytest.mark.parametrize("mode", ("light", "dark"))
@pytest.mark.parametrize("preset", PRESETS)
def test_settings_and_list_defaults_follow_the_preset(qapp, preset, mode):
    manager = ThemeManager.install(qapp, preset=preset, mode=mode)
    theme = manager.snapshot
    assert theme.control("icon_button").metric("size") == theme.control_height()
    assert theme.control("settings_expander").metric("header_height") == theme.control_height("lg") + theme.space(2)
    assert theme.control("accent_picker").metric("size") == theme.control_height("lg")
    assert theme.control("virtual_list").color("selected_background") == theme.color("selection")
    assert theme.control("virtual_list").metric("row_inset") == theme.space(1)


def test_new_token_groups_update_without_replacing_app_state(qapp, qtbot):
    theme = ThemeManager.install(qapp, preset="mist", mode="light")
    named = IconButton("add", "Add")
    pixmap = QPixmap(12, 12)
    pixmap.fill(Qt.GlobalColor.magenta)
    action = QAction(QIcon(pixmap), "App action")
    custom = IconButton(action, "App action")
    expander = SettingsExpander("Options", QWidget(), expanded=True)
    picker = AccentPicker(accent="blue")
    data = SequenceProvider([ListItem(i, str(i)) for i in range(24)])
    view = VirtualList(data, page_size=8)
    for widget in (named, custom, expander, picker, view):
        qtbot.addWidget(widget)
    view.list_model().fetchMore()
    index = view.model().index(1, 0)
    view.setCurrentIndex(index)
    key = custom.icon().cacheKey()
    with qtbot.assertNotEmitted(picker.accent_changed), qtbot.assertNotEmitted(expander.expanded_changed):
        theme.load_theme(parse_document(_SAMPLE.read_bytes()))
    assert named.width() == custom.width() == 38
    assert custom.defaultAction() is action and custom.icon().cacheKey() == key
    assert expander.is_expanded() and picker.accent() == "blue"
    assert picker.layout().spacing() == 3
    selected = next(button for button in picker.findChildren(QRadioButton) if button.isChecked())
    assert selected.width() == 38
    assert selected.grab().toImage().pixelColor(12, 12).name() == accent_colors("blue", "light")["accent"].lower()
    assert view.model().rowCount() == 8 and view.current_item().id == 1
    assert view.sizeHintForIndex(index).height() == 52


def test_accent_hairline_still_marks_the_selection(qapp, qtbot):
    ThemeManager.install(qapp, theme={
        "schema_version": 2, "id": "hairline", "extends": "mist",
        "components": {"accent_picker": {"check_width": 0}},
    })
    picker = AccentPicker(accent="blue")
    qtbot.addWidget(picker)
    button = next(swatch for swatch in picker.findChildren(QRadioButton) if swatch.isChecked())
    marked = button.grab().toImage()
    picker.set_accent(None)
    assert button.grab().toImage() != marked


@pytest.mark.parametrize("expanded", (True, False))
def test_expander_outline_stays_above_header_fill(qapp, qtbot, expanded):
    ThemeManager.install(qapp, theme={
        "schema_version": 2, "id": "outline", "extends": "mist",
        "components": {"settings_expander": {
            "panel_border": "#134BC7", "panel_border_width": 3, "panel_radius": 24,
        }},
    })
    content = QWidget()
    content.setMinimumHeight(32)
    expander = SettingsExpander("Options", content, expanded=expanded)
    qtbot.addWidget(expander)
    expander.setFixedWidth(260)
    expander.show()
    baseline = expander.grab().toImage()
    # Sample the opaque part of the rounded stroke inside the header's rectangle.
    points = [(x, y) for x in range(4, 22) for y in range(4, 22)
              if baseline.pixelColor(x, y).name() == "#134bc7"]
    assert points

    expander.header.setStyleSheet("background-color: #ff0000; border: none; border-radius: 0px;")
    updated = expander.grab().toImage()
    assert all(updated.pixelColor(x, y).name() == "#134bc7" for x, y in points)
    assert expander.childAt(expander.header.geometry().center()) is expander.header
    assert updated.size() == baseline.size()


def test_expander_motion_token_yields_to_reduced_motion(qapp):
    theme = ThemeManager.install(qapp, theme=parse_document(_SAMPLE.read_bytes()))
    assert theme.snapshot.control("settings_expander").metric("motion") == 140
    theme.set_reduced_motion(True)
    assert theme.snapshot.control("settings_expander").metric("motion") == 0


@pytest.mark.parametrize(("kind", "field", "value"), [
    ("icon_button", "icon_size", 0),
    ("settings_expander", "panel_radius", True),
    ("accent_picker", "disabled_opacity", 101),
    ("virtual_list", "selected_background", "@extra.missing"),
])
def test_invalid_token_does_not_publish_partial_theme(qapp, kind, field, value):
    manager = ThemeManager.install(qapp)
    previous = manager.snapshot
    with pytest.raises(ThemeError) as error:
        manager.load_theme({
            "schema_version": 2, "id": "bad-controls", "extends": "mist",
            "components": {kind: {field: value}},
        })
    assert error.value.path == f"$.components.{kind}.{field}"
    assert manager.snapshot is previous
