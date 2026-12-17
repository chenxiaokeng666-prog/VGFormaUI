"""The Grove, Fintrack and Tessera sidebars: public API only, keyboard use, and accessible labels."""
import ast
from pathlib import Path

import pytest
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication

from vgforma_ui import NavigationRail, NavigationView, ThemeManager, UserCard
from vgforma_ui.gallery import sidebar_examples as examples


@pytest.fixture
def show(qapp, qtbot):
    ThemeManager.install(qapp, preset="mist", mode="light").set_reduced_motion(True)

    def make(factory):
        widget = factory()
        qtbot.addWidget(widget)
        widget.resize(900, 1100)
        widget.show()
        widget.activateWindow()
        settle()
        return widget

    return make


def settle():
    for _ in range(3):
        QApplication.processEvents()


def route(nav, key):
    return nav._routes[key].button


def test_only_the_public_api_is_used():
    tree = ast.parse(Path(examples.__file__).read_text(encoding="utf-8"))
    modules = {node.module for node in ast.walk(tree) if isinstance(node, ast.ImportFrom) and node.module}
    modules |= {name.name for node in ast.walk(tree) if isinstance(node, ast.Import) for name in node.names}
    assert {m for m in modules if m.startswith("vgforma_ui")} == {"vgforma_ui"}


# ---- Grove ----

def test_grove_counts_and_badges_are_read(show):
    nav = show(examples.grove_example)
    assert route(nav, "models").accessibleDescription() == "12"
    assert route(nav, "agents").accessibleDescription() == "AI"
    assert route(nav, "production").accessibleDescription() == "/LIVE"


def test_grove_home_and_ask_share_a_row(show):
    nav = show(examples.grove_example)
    assert route(nav, "home").parentWidget() is route(nav, "ask").parentWidget()


@pytest.mark.parametrize("key", ["ask", "models", "sandbox", "settings"])
def test_grove_routes_open_from_the_keyboard(show, qtbot, key):
    nav = show(examples.grove_example)
    button = route(nav, key)
    assert button.focusPolicy() & Qt.FocusPolicy.TabFocus
    qtbot.keyClick(button, Qt.Key.Key_Space)
    assert nav.current_route() == key


def test_grove_collapse_button(show):
    nav = show(examples.grove_example)
    button = next(b for b in nav._custom_header.findChildren(type(nav.toggle))
                  if b.accessibleName() == "Collapse sidebar")
    button.click()
    settle()
    assert nav.is_compact() and nav.toggle.isVisible()


# ---- Fintrack ----

def test_fintrack_folding_keeps_the_page(show, qtbot):
    nav = show(examples.fintrack_example)
    nav.navigate("expenses")
    chevron = nav._routes["all"].disclosure
    qtbot.keyClick(chevron, Qt.Key.Key_Space)
    settle()
    assert not route(nav, "expenses").isVisible() and nav.current_route() == "expenses"


def test_fintrack_opening_the_parent_does_not_fold_it(show, qtbot):
    nav = show(examples.fintrack_example)
    qtbot.keyClick(route(nav, "all"), Qt.Key.Key_Space)
    assert nav.current_route() == "all" and nav.is_expanded("all")


def test_fintrack_sections_fold_from_the_keyboard(show, qtbot):
    nav = show(examples.fintrack_example)
    qtbot.keyClick(nav._sections["Accounts"].header, Qt.Key.Key_Space)
    settle()
    assert not route(nav, "savings").isVisible() and route(nav, "goals").isVisible()


def test_fintrack_status_dot_is_read(show):
    nav = show(examples.fintrack_example)
    assert route(nav, "cards").accessibleDescription() == "Action needed"


@pytest.mark.parametrize(("factory", "detail"), [
    (examples.grove_example, "Platform admin"), (examples.fintrack_example, "alex@example.com"),
])
def test_both_use_the_same_user_card(show, factory, detail):
    card = show(factory).findChild(UserCard)
    assert card.name() == "Alex Morgan" and card.detail() == detail and card.menu() is not None


# ---- Tessera ----

def test_tessera_rail_and_sidebar_select_independently(show, qtbot):
    example = show(examples.tessera_example)
    rail, nav = example.findChild(NavigationRail), example.findChild(NavigationView)
    qtbot.mouseClick(rail._buttons["mail"], Qt.MouseButton.LeftButton)
    assert nav.current_route() == "work"
    nav.navigate("cycles")
    assert rail.current_key() == "mail"


def test_tessera_rail_is_one_tab_stop(show):
    rail = show(examples.tessera_example).findChild(NavigationRail)
    assert sum(bool(b.focusPolicy() & Qt.FocusPolicy.TabFocus) for b in rail._buttons.values()) == 1


def test_tessera_alert_is_read(show):
    rail = show(examples.tessera_example).findChild(NavigationRail)
    assert rail._buttons["alerts"].accessibleDescription() == "New notifications"


def test_tessera_nested_counts(show):
    nav = show(examples.tessera_example).findChild(NavigationView)
    assert route(nav, "items").accessibleDescription() == "15"
    assert nav.branch_lines()


# ---- keyboard, all three ----

@pytest.mark.parametrize("factory", [examples.grove_example, examples.fintrack_example, examples.tessera_example])
def test_the_scrolling_container_is_not_a_tab_stop(show, factory):
    from PySide6.QtWidgets import QScrollArea
    for area in show(factory).findChildren(QScrollArea):
        assert not area.focusPolicy() & Qt.FocusPolicy.TabFocus


def test_grove_ask_is_reached_sideways(show, qtbot):
    nav = show(examples.grove_example)
    home = route(nav, "home")
    home.setFocus()
    settle()
    qtbot.keyClick(home, Qt.Key.Key_Right)
    settle()
    assert QApplication.focusWidget() is route(nav, "ask")


def test_arrowing_to_a_clipped_row_scrolls_it_into_view(show, qtbot):
    nav = show(examples.grove_example)
    nav.resize(900, 520)
    settle()
    route(nav, "home").setFocus()
    for _ in range(11):
        qtbot.keyClick(QApplication.focusWidget(), Qt.Key.Key_Down)
        settle()
        focused = QApplication.focusWidget()
        assert focused.visibleRegion().boundingRect().height() >= focused.height() - 2, focused.accessibleName()
