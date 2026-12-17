from PySide6.QtCore import QEvent, Qt
from PySide6.QtGui import QAccessible, QFocusEvent
from PySide6.QtWidgets import QApplication, QPushButton
from shiboken6 import isValid

from vgforma_ui import Checkbox, RadioGroup, ThemeManager, Tooltip
from vgforma_ui.gallery.app import GalleryWindow


def test_checkbox_keyboard_and_mixed_state(qapp, qtbot):
    theme = ThemeManager.install(qapp)
    checkbox = Checkbox("Include folders", tristate=True)
    qtbot.addWidget(checkbox)
    checkbox.show()
    checkbox.setFocus()
    for state in (Qt.CheckState.PartiallyChecked, Qt.CheckState.Checked, Qt.CheckState.Unchecked):
        with qtbot.waitSignal(checkbox.checkStateChanged) as signal:
            qtbot.keyClick(checkbox, Qt.Key.Key_Space)
        assert signal.args == [state]
    checkbox.setCheckState(Qt.CheckState.PartiallyChecked)
    theme.set_mode("dark")
    assert checkbox.checkState() == Qt.CheckState.PartiallyChecked
    accessible = QAccessible.queryAccessibleInterface(checkbox)
    assert accessible.role() == QAccessible.Role.CheckBox
    assert accessible.state().checkStateMixed
    assert not checkbox.grab().isNull()
    checkbox.setEnabled(False)
    qtbot.keyClick(checkbox, Qt.Key.Key_Space)
    assert checkbox.checkState() == Qt.CheckState.PartiallyChecked


def test_radio_arrows_and_programmatic_selection(qapp, qtbot):
    theme = ThemeManager.install(qapp)
    group = RadioGroup("View", [("grid", "Grid"), ("skip", "Details"), ("list", "List")])
    qtbot.addWidget(group)
    group.button("skip").setEnabled(False)
    group.show()
    group.activateWindow()
    qtbot.waitUntil(group.isActiveWindow)
    group.button("grid").setFocus()
    qtbot.waitUntil(group.button("grid").hasFocus)
    with qtbot.waitSignal(group.selection_changed) as signal:
        qtbot.keyClick(group.button("grid"), Qt.Key.Key_Down)
    assert signal.args == ["list"]
    assert group.selected() == "list"
    accessible = QAccessible.queryAccessibleInterface(group.button("list"))
    assert accessible.role() == QAccessible.Role.RadioButton
    assert accessible.state().checked
    with qtbot.waitSignal(group.selection_changed) as signal:
        group.set_selected("grid")
    assert signal.args == ["grid"]
    with qtbot.assertNotEmitted(group.selection_changed):
        group.set_selected("grid")
        theme.set_density("compact")
        theme.set_mode("dark")
        group.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        assert not group.grab().isNull()


def test_tooltip_delay_escape_leave_and_hide(qapp, qtbot):
    ThemeManager.install(qapp)
    owner = QPushButton("Save")
    qtbot.addWidget(owner)
    owner.move(200, 180)
    owner.show()
    qtbot.waitUntil(owner.isVisible)
    tip = Tooltip(owner, "Save the current settings", delay=30)
    QApplication.sendEvent(owner, QEvent(QEvent.Type.Enter))
    assert not tip.is_visible()
    qtbot.waitUntil(tip.is_visible)
    qtbot.keyClick(owner, Qt.Key.Key_Escape)
    assert not tip.is_visible()
    QApplication.sendEvent(owner, QEvent(QEvent.Type.Enter))
    QApplication.sendEvent(owner, QEvent(QEvent.Type.Leave))
    qtbot.wait(50)
    assert not tip.is_visible()
    QApplication.sendEvent(owner, QEvent(QEvent.Type.Enter))
    qtbot.waitUntil(tip.is_visible)
    owner.hide()
    assert not tip.is_visible()


def test_tooltip_focus_theme_and_owner_cleanup(qapp, qtbot):
    theme = ThemeManager.install(qapp)
    owner = QPushButton("Save")
    owner.setAccessibleName("Save command")
    owner.show()
    tip = Tooltip(owner, "<plain text>", delay=10)
    QApplication.sendEvent(owner, QFocusEvent(QEvent.Type.FocusIn, Qt.FocusReason.TabFocusReason))
    qtbot.waitUntil(tip.is_visible)
    theme.set_mode("dark")
    assert tip.is_visible()
    assert owner.accessibleName() == "Save command"
    assert owner.screen().availableGeometry().contains(tip._bubble.geometry())
    QApplication.sendEvent(owner, QFocusEvent(QEvent.Type.FocusOut))
    assert not tip.is_visible()
    QApplication.sendEvent(owner, QEvent(QEvent.Type.Enter))
    owner.deleteLater()
    qtbot.waitUntil(lambda: not isValid(tip))


def test_choices_gallery(qapp, qtbot):
    theme = ThemeManager.install(qapp)
    window = GalleryWindow(theme)
    qtbot.addWidget(window)
    window.navigation.navigate("choices")
    window.show()
    assert window.stack.currentWidget().findChild(RadioGroup).isVisible()
