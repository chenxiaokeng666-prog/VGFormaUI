import pytest
from PySide6.QtCore import QAbstractAnimation, Qt
from PySide6.QtGui import QAccessible
from PySide6.QtWidgets import QRadioButton

from vgforma_ui import ACCENTS, PRESETS, AccentPicker, Column, SettingsExpander, Switch, TextInput, ThemeManager
from vgforma_ui.theme.accents import accent_colors
from vgforma_ui.theme.colors import contrast_failures
from vgforma_ui.theme.schema import load_preset, resolve


@pytest.mark.parametrize("preset", PRESETS)
@pytest.mark.parametrize("mode", ["light", "dark"])
def test_accent_contrast(preset, mode):
    for name in ACCENTS:
        overrides = {f"color.{k}": v for k, v in accent_colors(name, mode).items()}
        colors, _ = resolve(load_preset(preset), mode, overrides=overrides)
        assert not contrast_failures(colors), name


def test_accent_keeps_host_overrides_and_rejects_unknown(qapp):
    manager = ThemeManager.install(qapp, preset="mist", mode="light")
    manager.set_overrides({"color.accent": "#236451", "radius.md": 7})
    events = []
    manager.theme_changed.connect(events.append)
    manager.set_accent("jade")
    manager.set_accent("jade")
    with pytest.raises(ValueError):
        manager.set_accent("missing")
    assert len(events) == 1
    light = manager.snapshot.color("accent")
    manager.set_mode("dark")
    assert manager.snapshot.color("accent") != light
    manager.set_preset("enterprise")
    assert manager.accent == "jade"
    manager.set_accent(None)
    assert manager.snapshot.color("accent") == "#236451"
    assert manager.snapshot.radius() == 7


def test_picker_mouse_keyboard_and_reset(qapp, qtbot):
    manager = ThemeManager.install(qapp, preset="mist")
    picker = AccentPicker()
    qtbot.addWidget(picker)
    picker.show()
    buttons = picker.findChildren(QRadioButton)
    events = []
    picker.accent_changed.connect(events.append)
    picker.accent_changed.connect(manager.set_accent)
    qtbot.mouseClick(buttons[0], Qt.MouseButton.LeftButton)
    assert QAccessible.queryAccessibleInterface(buttons[0]).state().checked
    qtbot.keyClick(buttons[0], Qt.Key.Key_Right)
    assert events == list(ACCENTS[:2])
    assert picker.accent() == manager.accent == ACCENTS[1]
    picker.set_accent(None)
    assert picker.accent() is None
    picker.set_accent("violet")
    assert picker.accent() == "violet" and len(events) == 2
    picker.setEnabled(False)
    picker.grab()


def test_expander_reversal_focus_and_motion(qapp, qtbot):
    manager = ThemeManager.install(qapp)
    field = TextInput()
    card = SettingsExpander("Appearance", field)
    page = Column(card)
    qtbot.addWidget(page)
    page.show()
    qapp.processEvents()
    assert not field.isVisible()
    events = []
    card.expanded_changed.connect(events.append)
    qtbot.keyClick(card.header, Qt.Key.Key_Space)
    card._animation.setCurrentTime(manager.snapshot.motion() // 2)
    before = card.header.progress
    assert 0 < before < 1
    card.set_expanded(False)
    assert card.header.progress == before
    manager.set_reduced_motion(True)
    assert card._animation.state() == QAbstractAnimation.State.Stopped
    assert not field.isVisible()
    card.set_expanded(True)
    field.setFocus()
    assert field.hasFocus()
    card.set_expanded(False)
    assert card.header.hasFocus() and not field.isVisible()
    manager.set_reduced_motion(False)
    card.set_expanded(True)
    qtbot.waitUntil(lambda: card.header.progress == 1)
    assert field.isVisible()
    card.set_expanded(False)
    page.hide()
    assert card._animation.state() == QAbstractAnimation.State.Stopped
    assert events == [True, False, True, False, True, False]


def test_gallery_reset_and_mode_change(qapp, qtbot):
    from vgforma_ui.gallery.app import GalleryWindow

    manager = ThemeManager.install(qapp, preset="mist", mode="light")
    window = GalleryWindow(manager)
    qtbot.addWidget(window)
    window.show()
    picker = window._accent_picker
    picker.findChildren(QRadioButton)[3].click()
    assert manager.accent == picker.accent() == "plum"
    window._mode.setCurrentText("Dark")
    assert manager.snapshot.is_dark and picker.accent() == "plum"
    window._restore_accent.click()
    assert manager.accent is None and picker.accent() is None
    assert not window._restore_accent.isEnabled()
    for section in window.findChildren(SettingsExpander):
        section.set_expanded(False)
    manager.set_reduced_motion(True)
    window.grab()


def test_picker_navigation_rtl_and_home(qtbot):
    picker = AccentPicker(columns=4, accent="blue")
    qtbot.addWidget(picker)
    picker.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
    picker.show()
    buttons = picker.findChildren(QRadioButton)
    qtbot.keyClick(buttons[0], Qt.Key.Key_Left)
    assert picker.accent() == ACCENTS[1]
    qtbot.keyClick(buttons[1], Qt.Key.Key_Down)
    assert picker.accent() == ACCENTS[5]
    qtbot.keyClick(buttons[5], Qt.Key.Key_End)
    assert picker.accent() == ACCENTS[-1]
    qtbot.keyClick(buttons[-1], Qt.Key.Key_Home)
    assert picker.accent() == ACCENTS[0]


def test_plain_settings_expander_has_no_card_chrome(qapp, qtbot):
    ThemeManager.install(qapp)
    body = Switch("Verbose logging")
    plain = SettingsExpander("Advanced", body, card=False)
    qtbot.addWidget(plain)
    plain.show()
    assert plain.property("vgf") == "settings-expander-plain"
    assert not plain._outline.isVisible()
    assert not plain._separator.isVisible()
    assert not plain.is_expanded()
    plain.set_expanded(True)
    assert plain.is_expanded()
