"""SettingsSection, icon tiles, live descriptions, switch state text and equal-width segments."""
import pytest
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QWidget

from vgforma_ui import Button, SegmentedControl, SettingsRow, SettingsSection, Switch, ThemeManager


def _install(qapp, **components):
    return ThemeManager.install(qapp, theme={"schema_version": 2, "id": "sections", "extends": "mist",
                                             "components": components})


def _section(qtbot, count=3):
    rows = [SettingsRow(f"Setting {n}", Button("Change"), icon="folder", icon_style="tile") for n in range(count)]
    section = SettingsSection(*rows, title="Data")
    qtbot.addWidget(section)
    section.resize(600, section.sizeHint().height())
    section.show()
    qtbot.wait(30)
    return section, rows


def test_one_hairline_between_each_pair_of_rows(qapp, qtbot):
    _install(qapp)
    section, _ = _section(qtbot)
    assert len(section._body.hairlines()) == 2


def test_a_hidden_row_takes_its_hairline_with_it(qapp, qtbot):
    _install(qapp)
    section, rows = _section(qtbot)
    rows[0].hide()
    qtbot.wait(30)
    assert len(section._body.hairlines()) == 1


def test_hairlines_start_under_the_text(qapp, qtbot):
    _install(qapp)
    section, rows = _section(qtbot)
    assert section._body.hairlines()[0].left() == rows[1].x() + rows[1]._labels.x() > 50


def test_hairlines_mirror_in_right_to_left(qapp, qtbot):
    _install(qapp)
    section, _ = _section(qtbot)
    section.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
    qtbot.wait(30)
    assert section._body.hairlines()[0].right() < section._body.width() - 50


def test_row_padding_survives_a_theme_change(qapp, qtbot):
    manager = _install(qapp, settings_section={"row_padding": 27})
    _, rows = _section(qtbot)
    assert rows[0].layout().contentsMargins().left() == 27
    manager.load_theme({"schema_version": 2, "id": "other", "extends": "mist",
                        "components": {"settings_section": {"row_padding": 31}}})
    assert rows[0].layout().contentsMargins().left() == 31


def test_a_row_outside_a_section_has_no_padding(qapp, qtbot):
    _install(qapp)
    row = SettingsRow("Theme", Button("Change"))
    qtbot.addWidget(row)
    assert row.layout().contentsMargins().left() == 0


def test_only_rows_can_be_added(qapp, qtbot):
    _install(qapp)
    with pytest.raises(TypeError):
        SettingsSection(QWidget())


def test_title_can_change_and_be_empty(qapp, qtbot):
    _install(qapp)
    section, _ = _section(qtbot)
    section.set_title("Storage")
    assert section.title() == "Storage" and section._heading.isVisible()
    section.set_title("")
    assert not section._heading.isVisible()


def test_card_is_painted_from_tokens(qapp, qtbot):
    _install(qapp, settings_section={"background": "#D01234"})
    section, _ = _section(qtbot)
    image = section._body.grab().toImage()
    ratio = image.devicePixelRatio()
    assert image.pixelColor(int(8 * ratio), int(40 * ratio)).name().upper() == "#D01234"


def test_tile_is_painted_from_tokens(qapp, qtbot):
    _install(qapp, settings_section={"tile_background": "#12D034", "tile_opacity": 100, "tile_size": 40})
    _, rows = _section(qtbot)
    tile = rows[0].box().itemAt(0).widget()
    image = tile.grab().toImage()
    ratio = image.devicePixelRatio()
    assert tile.width() == 40
    assert image.pixelColor(int(20 * ratio), int(3 * ratio)).name().upper() == "#12D034"


@pytest.mark.parametrize("kwargs", ({"icon_style": "tile"}, {"icon_style": "round", "icon": "folder"}))
def test_invalid_icon_style(qapp, kwargs):
    _install(qapp)
    with pytest.raises(ValueError):
        SettingsRow("Theme", Button("Change"), **kwargs)


def test_description_can_change_and_takes_no_space_when_empty(qapp, qtbot):
    _install(qapp)
    row = SettingsRow("Preset", Button("Change"))
    qtbot.addWidget(row)
    row.show()
    assert row.description() == "" and not row._description.isVisible()
    row.set_description("New images are read in the background.")
    assert row._description.isVisible()
    row.set_description("")
    assert not row._description.isVisible()


def test_state_text_switch_is_named_by_its_text(qapp, qtbot):
    _install(qapp)
    switch = Switch("Watch folders", state_text=True)
    qtbot.addWidget(switch)
    assert switch.accessibleName() == "Watch folders"
    assert switch._labels()[0] == "Off"
    switch.setChecked(True)
    assert switch._labels()[0] == "On"


def test_state_text_switch_keeps_its_width(qapp, qtbot):
    _install(qapp)
    switch = Switch("A setting with a long name", state_text=True)
    qtbot.addWidget(switch)
    off = switch.sizeHint()
    switch.setChecked(True)
    assert switch.sizeHint() == off
    assert off.width() < Switch("A setting with a long name").sizeHint().width()


def test_equal_width_segments(qapp, qtbot):
    _install(qapp)
    control = SegmentedControl("Section", equal_widths=True)
    for key, text in (("a", "AI"), ("b", "Search and indexing"), ("c", "Backup")):
        control.add_item(key, text)
    qtbot.addWidget(control)
    control.resize(control.sizeHint())
    control.show()
    qtbot.wait(30)
    assert len({control.tabRect(i).width() for i in range(3)}) == 1
    control.set_equal_widths(False)
    qtbot.waitUntil(lambda: control.tabRect(0).width() < control.tabRect(1).width())


def _icon_ink(button):
    image = button.icon().pixmap(48, 48).toImage()
    pixels = [image.pixelColor(x, y) for x in range(image.width()) for y in range(image.height())]
    return max(pixels, key=lambda c: c.alpha()).name().upper()


def test_named_button_icon_takes_the_label_colour(qapp, qtbot):
    manager = _install(qapp)
    button = Button("Restart", icon="stop", variant="outline")
    qtbot.addWidget(button)
    expected = manager.snapshot.control("button.outline").color("foreground")[:7].upper()
    assert _icon_ink(button) == expected
    button.set_variant("primary")
    assert _icon_ink(button) == manager.snapshot.control("button.primary").color("foreground")[:7].upper()


def test_unknown_button_icon_name(qapp):
    _install(qapp)
    with pytest.raises(ValueError):
        Button("Restart", icon="no-such-icon")


def test_example_screen_tabs_and_dependent_controls(qapp, qtbot):
    from PySide6.QtWidgets import QStackedWidget

    from vgforma_ui import ComboBox
    from vgforma_ui.gallery.settings_example import settings_example_page

    _install(qapp)
    page = settings_example_page()
    qtbot.addWidget(page)
    tabs = page.findChild(SegmentedControl)
    tabs.set_current_key("indexing")
    assert page.findChild(QStackedWidget).currentIndex() == 2

    def named(kind, name):
        return next(w for w in page.findChildren(kind) if w.accessibleName() == name)

    watch = named(Switch, "Watch folders for changes")
    named(Switch, "Index in the background").setChecked(False)
    assert not watch.isEnabled() and not named(ComboBox, "Background indexing speed").isEnabled()
    named(Switch, "Index in the background").setChecked(True)
    assert watch.isEnabled()

    preset = named(ComboBox, "Indexing preset")
    preset.setCurrentIndex(2)
    assert not named(ComboBox, "Text-reading engine").isEnabled()
    row = next(r for r in page.findChildren(SettingsRow) if r.control is preset)
    assert "not read" in row.description()
