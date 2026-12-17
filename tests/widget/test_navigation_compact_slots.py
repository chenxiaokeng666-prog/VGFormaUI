"""Slot widgets in a compact NavigationView, and the compact UserCard (4.56)."""
import pytest
from PySide6.QtCore import QPoint, Qt
from PySide6.QtWidgets import QApplication, QLabel

from vgforma_ui import Button, Menu, NavigationView, ThemeManager, UserCard


def settle():
    for _ in range(3):
        QApplication.processEvents()


@pytest.fixture
def nav(qapp, qtbot):
    ThemeManager.install(qapp, preset="mist", mode="light").set_reduced_motion(True)
    widget = NavigationView()
    qtbot.addWidget(widget)
    widget.add_page("home", "Home", QLabel("Home"), icon="home")
    widget.resize(800, 600)
    widget.show()
    widget.activateWindow()
    settle()
    return widget


@pytest.fixture
def card(nav):
    widget = UserCard("Alex Morgan", detail="Platform admin")
    nav.add_footer(widget)
    settle()
    return widget


def compact(nav, on=True):
    nav.set_compact(on)
    settle()


def test_user_card_stays_visible(nav, card):
    compact(nav)
    assert card.isVisible() and card.is_compact()


def test_user_card_fits_the_compact_sidebar(nav, card):
    compact(nav)
    sidebar = card.parentWidget().parentWidget()
    left = card.mapTo(sidebar, QPoint()).x()
    assert left >= 0 and left + card.width() <= sidebar.width()
    assert card.minimumSizeHint().width() <= sidebar.width()


def test_expanding_restores_it(nav, card):
    full = card.sizeHint()
    compact(nav)
    compact(nav, False)
    assert not card.is_compact() and card.sizeHint() == full


def test_added_while_already_compact(nav):
    compact(nav)
    widget = UserCard("Alex Morgan")
    nav.add_footer(widget)
    settle()
    assert widget.isVisible() and widget.is_compact()


def test_works_in_the_scrolling_list_too(nav):
    widget = UserCard("Alex Morgan")
    nav.add_widget(widget)
    compact(nav)
    assert widget.isVisible() and widget.is_compact()


def test_an_ordinary_slot_widget_still_hides(nav):
    button = Button("Upgrade")
    nav.add_footer(button)
    compact(nav)
    assert not button.isVisible()


def test_any_widget_with_set_compact_is_told(nav):
    class Meter(QLabel):
        calls: list[bool] = []

        def set_compact(self, value):
            self.calls.append(value)

    meter = Meter("42%")
    nav.add_footer(meter)
    compact(nav)
    compact(nav, False)
    assert meter.calls == [False, True, False]


def test_a_deleted_slot_widget_does_not_break_collapsing(nav, card):
    import shiboken6
    shiboken6.delete(card)
    compact(nav)
    assert nav.is_compact()


def test_name_and_description_are_unchanged(nav, card):
    compact(nav)
    assert card.accessibleName() == "Alex Morgan" and card.accessibleDescription() == "Platform admin"
    assert card.toolTip() == "Alex Morgan\nPlatform admin"


@pytest.mark.parametrize("key", [Qt.Key.Key_Space, Qt.Key.Key_Return])
def test_menu_opens_from_the_keyboard(nav, card, qtbot, monkeypatch, key):
    menu = Menu(parent=card)
    menu.add_item("Sign out")
    opened = []
    monkeypatch.setattr(menu, "popup", opened.append)
    card.set_menu(menu)
    compact(nav)
    qtbot.keyClick(card, key)
    assert len(opened) == 1


@pytest.mark.parametrize("direction", [Qt.LayoutDirection.LeftToRight, Qt.LayoutDirection.RightToLeft])
def test_menu_opens_beside_the_card(nav, card, monkeypatch, direction):
    card.setLayoutDirection(direction)
    menu = Menu(parent=card)
    menu.add_item("Sign out")
    opened = []
    monkeypatch.setattr(menu, "popup", opened.append)
    card.set_menu(menu)
    compact(nav)
    card.click()
    left = card.mapToGlobal(QPoint()).x()
    if direction == Qt.LayoutDirection.LeftToRight:
        assert opened[0].x() >= left + card.width()
    else:
        assert opened[0].x() + menu.sizeHint().width() <= left
    assert opened[0].y() + menu.sizeHint().height() == card.mapToGlobal(QPoint(0, card.height())).y()


def test_focus_in_a_hidden_header_moves_to_the_toggle(nav, qtbot):
    button = Button("Collapse")
    button.clicked.connect(lambda: nav.set_compact(True))
    nav.set_header(button)
    settle()
    button.setFocus()
    settle()
    qtbot.keyClick(button, Qt.Key.Key_Space)
    settle()
    assert QApplication.focusWidget() is nav.toggle


def test_focus_in_a_hidden_footer_widget_moves_to_the_toggle(nav):
    button = Button("Upgrade")
    nav.add_footer(button)
    settle()
    button.setFocus()
    settle()
    compact(nav)
    assert QApplication.focusWidget() is nav.toggle


def test_focus_stays_on_the_user_card(nav, card):
    card.setFocus()
    settle()
    compact(nav)
    assert QApplication.focusWidget() is card
