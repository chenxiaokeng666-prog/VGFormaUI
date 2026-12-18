"""Responsive settings preserve control ownership and manual navigation choices."""
import pytest
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QLineEdit, QPushButton, QWidget

from vgforma_ui import Column, NavigationView, ScrollArea, SettingsRow, SettingsSection


def settle():
    for _ in range(4):
        QApplication.processEvents()


def test_row_stacks_without_reparenting_or_losing_focus(qtbot):
    edit = QLineEdit("A saved setting")
    edit.setAccessibleName("Rendering preferences")
    edit.setMinimumWidth(180)
    row = SettingsRow(
        "Rendering preferences", edit, icon="settings", responsive=True,
        description="Choose the detail level. Longer descriptions wrap within the available space.",
    )
    next_action = QPushButton("Apply")
    host = ScrollArea(Column(SettingsSection(row), next_action))
    qtbot.addWidget(host)
    host.resize(760, 350)
    host.show()
    edit.setFocus()
    settle()
    parent = edit.parentWidget()
    wide_y = edit.y()
    assert wide_y < row._labels.height()
    assert edit.geometry().right() == parent.rect().right()

    host.resize(265, 350)
    settle()
    labels_y = row._labels.mapTo(parent, row._labels.rect().topLeft()).y()
    assert edit.y() >= labels_y + row._labels.height()
    assert edit.parentWidget() is parent
    assert edit.text() == "A saved setting"
    assert QApplication.focusWidget() is edit
    assert next_action.y() >= row.height()
    qtbot.keyClick(edit, Qt.Key.Key_Tab)
    assert QApplication.focusWidget() is next_action

    host.resize(760, 350)
    settle()
    assert edit.y() == wide_y


def test_stacked_row_mirrors_and_never_shows_a_hidden_control(qtbot):
    button = QPushButton("Use defaults")
    button.setFixedWidth(140)
    row = SettingsRow("Appearance preferences for this account", button, responsive=True)
    qtbot.addWidget(row)
    row.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
    row.resize(185, 180)
    row.show()
    settle()
    assert button.geometry().right() == button.parentWidget().rect().right()
    assert button.y() >= row._labels.height()

    button.hide()
    row.resize(480, 180)
    settle()
    assert button.isHidden()


def make_navigation(qtbot, **options):
    nav = NavigationView(**options)
    qtbot.addWidget(nav)
    page = QWidget()
    page.setMinimumWidth(300)
    nav.add_page("settings", "Settings", page, icon="settings")
    host = Column(nav)
    qtbot.addWidget(host)
    host.resize(800, 450)
    host.show()
    settle()
    return host, nav, page


def test_auto_compact_uses_local_width_and_emits_once_per_crossing(qtbot):
    host, nav, page = make_navigation(qtbot, auto_compact_width=600)
    changes = []
    nav.compact_changed.connect(changes.append)
    host.resize(600, 450)
    settle()
    assert not nav.is_compact()
    host.resize(500, 450)
    settle()
    assert nav.width() < 600 and nav.is_compact()
    assert nav.stack.currentWidget() is page
    host.resize(520, 450)
    settle()
    assert changes == [True]
    host.resize(620, 450)
    settle()
    assert not nav.is_compact() and changes == [True, False]


def test_hidden_pages_do_not_set_the_minimum_width(qtbot):
    host, nav, _ = make_navigation(qtbot, auto_compact_width=650)
    wide = QWidget()
    wide.setMinimumWidth(1000)
    nav.add_page("wide", "Wide page", wide, icon="grid")
    host.resize(550, 450)
    settle()
    assert nav.width() < 650 and nav.is_compact()
    nav.navigate("wide")
    settle()
    assert nav.minimumSizeHint().width() >= 1000
    nav.navigate("settings")
    settle()
    assert 300 < nav.minimumSizeHint().width() < 500


def test_manual_toggle_wins_until_reset(qtbot):
    host, nav, _ = make_navigation(qtbot, auto_compact_width=650)
    host.resize(580, 450)
    settle()
    assert nav.is_compact()
    nav.toggle.click()
    assert not nav.is_compact()
    host.resize(820, 450)
    host.resize(580, 450)
    settle()
    assert not nav.is_compact()
    nav.reset_compact_preference()
    assert nav.is_compact()

    nav.set_compact(True)
    host.resize(820, 450)
    settle()
    assert nav.is_compact()
    nav.reset_compact_preference()
    assert not nav.is_compact()


def test_default_navigation_keeps_manual_behavior(qtbot):
    host, nav, _ = make_navigation(qtbot)
    host.resize(580, 450)
    settle()
    assert not nav.is_compact()
    nav.set_compact(True)
    assert nav.is_compact()
    nav.reset_compact_preference()
    assert nav.is_compact()


@pytest.mark.parametrize("width", [False, 0, -1, 320.5])
def test_rejects_invalid_auto_compact_width(qapp, width):
    with pytest.raises(ValueError, match="auto_compact_width"):
        NavigationView(auto_compact_width=width)
