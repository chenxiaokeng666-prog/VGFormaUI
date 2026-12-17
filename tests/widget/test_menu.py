"""Menu: a themed QMenu."""
import pytest
from PySide6.QtCore import QEvent, QPoint, Qt
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication, QListWidget, QMenu, QPushButton, QWidget

from vgforma_ui import Menu, ThemeManager, Tooltip


def _install(qapp, **fields):
    return ThemeManager.install(qapp, theme={"schema_version": 2, "id": "menus", "extends": "mist",
                                             "components": {"menu": fields}})


@pytest.fixture(autouse=True)
def _drain_popup_events(qapp):
    """Closing a popup posts window-deactivate events. Deliver them here, not in the next test."""
    yield
    for widget in qapp.topLevelWidgets():
        if widget.isVisible():
            widget.close()
    qapp.processEvents()
    qapp.processEvents()


@pytest.fixture
def menu(qapp, qtbot):
    _install(qapp, hover="#D01234", check="#12D034", icon="#1234D0")
    widget = Menu()
    qtbot.addWidget(widget)
    yield widget
    widget.close()


def _show(menu, qtbot):
    menu.popup(QPoint(100, 100))
    qtbot.waitUntil(menu.isVisible)


def _colors(menu, rect):
    image = menu.grab(rect).toImage()
    return {image.pixelColor(x, y).name().upper() for x in range(image.width()) for y in range(image.height())}


def test_is_a_qmenu(menu):
    assert isinstance(menu, QMenu)


def test_add_item_returns_a_configured_action(menu):
    action = menu.add_item("Open", icon="folder-open", shortcut="Ctrl+O", enabled=False)
    assert action in menu.actions()
    assert action.shortcut().toString() == "Ctrl+O"
    assert not action.icon().isNull() and not action.isEnabled()


@pytest.mark.parametrize("call", (
    lambda m: m.add_item("Open", icon="no-such-icon"),
    lambda m: m.add_item("  "),
    lambda m: m.add_item("Open", checked=True),
    lambda m: m.add_submenu("More", icon="no-such-icon"),
    lambda m: m.add_submenu(""),
))
def test_invalid_arguments_add_nothing(menu, call):
    with pytest.raises(ValueError):
        call(menu)
    assert menu.actions() == []


def test_keyboard_triggers_the_current_item(menu, qtbot):
    fired = []
    menu.add_item("First").triggered.connect(lambda: fired.append("first"))
    menu.add_item("Second").triggered.connect(lambda: fired.append("second"))
    _show(menu, qtbot)
    qtbot.keyClick(menu, Qt.Key.Key_Down)
    qtbot.keyClick(menu, Qt.Key.Key_Down)
    qtbot.keyClick(menu, Qt.Key.Key_Return)
    assert fired == ["second"]


def test_disabled_item_does_not_trigger(menu, qtbot):
    fired = []
    action = menu.add_item("Delete", enabled=False)
    action.triggered.connect(lambda: fired.append(True))
    _show(menu, qtbot)
    menu.setActiveAction(action)
    qtbot.keyClick(menu, Qt.Key.Key_Return)
    assert fired == []


def test_escape_closes(menu, qtbot):
    menu.add_item("Open")
    _show(menu, qtbot)
    qtbot.keyClick(menu, Qt.Key.Key_Escape)
    qtbot.waitUntil(lambda: not menu.isVisible())


def test_checkable_item_toggles(menu):
    action = menu.add_item("Show hidden", checkable=True)
    action.trigger()
    assert action.isChecked()


def test_submenu_is_a_themed_menu(menu):
    child = menu.add_submenu("Sort by", icon="sort")
    assert isinstance(child, Menu) and child.menuAction() in menu.actions()


def test_current_row_is_painted_with_the_hover_token(menu, qtbot):
    action = menu.add_item("Open")
    menu.add_item("Rename")
    _show(menu, qtbot)
    assert "#D01234" not in _colors(menu, menu.actionGeometry(action))
    menu.setActiveAction(action)
    assert "#D01234" in _colors(menu, menu.actionGeometry(action))


def test_check_mark_is_drawn_only_when_checked(menu, qtbot):
    action = menu.add_item("Show hidden", checkable=True)
    _show(menu, qtbot)
    assert "#12D034" not in _colors(menu, menu.actionGeometry(action))
    action.setChecked(True)
    assert "#12D034" in _colors(menu, menu.actionGeometry(action))


@pytest.mark.parametrize("direction,leading", (
    (Qt.LayoutDirection.LeftToRight, True), (Qt.LayoutDirection.RightToLeft, False),
))
def test_icon_gutter_follows_the_reading_direction(menu, qtbot, direction, leading):
    menu.setLayoutDirection(direction)
    action = menu.add_item("Open the folder", icon="stop")
    _show(menu, qtbot)
    row = menu.actionGeometry(action)
    left, right = row.adjusted(0, 0, -row.width() // 2, 0), row.adjusted(row.width() // 2, 0, 0, 0)
    pixels = menu.grab(left if leading else right).toImage()
    near_icon = [pixels.pixelColor(x, y) for x in range(pixels.width()) for y in range(pixels.height())]
    assert any(c.blue() > 150 and c.red() < 90 and c.green() < 110 for c in near_icon)


def test_row_height_follows_the_token(qapp, qtbot):
    _install(qapp, item_height=57)
    menu = Menu()
    qtbot.addWidget(menu)
    action = menu.add_item("Open")
    _show(menu, qtbot)
    assert menu.actionGeometry(action).height() >= 57
    menu.close()


def test_host_menus_are_not_styled(qapp):
    _install(qapp)
    assert 'QMenu[vgf="menu"]' in qapp.styleSheet()
    assert "\nQMenu {" not in qapp.styleSheet()


@pytest.mark.parametrize("factory", (QWidget, QListWidget))
def test_attach_to_opens_as_the_context_menu(menu, qtbot, factory):
    widget = factory()
    qtbot.addWidget(widget)
    widget.show()
    menu.add_item("Open")
    menu.attach_to(widget)
    assert widget.contextMenuPolicy() == Qt.ContextMenuPolicy.CustomContextMenu
    widget.customContextMenuRequested.emit(QPoint(5, 5))
    qtbot.waitUntil(menu.isVisible)


def test_theme_change_while_open(menu, qtbot):
    action = menu.add_item("Open")
    _show(menu, qtbot)
    menu.setActiveAction(action)
    ThemeManager.instance().load_theme({"schema_version": 2, "id": "other", "extends": "mist",
                                        "components": {"menu": {"hover": "#34D012"}}})
    menu.setActiveAction(action)
    assert "#34D012" in _colors(menu, menu.actionGeometry(action))


def test_qicon_is_accepted(menu):
    assert menu.add_item("Plain", icon=QIcon()).icon().isNull()


def test_another_window_deactivating_leaves_a_tooltip_open(qapp, qtbot):
    ThemeManager.install(qapp)
    owner, other = QPushButton("Open"), QWidget()
    for widget in (owner, other):
        qtbot.addWidget(widget)
        widget.show()
    qtbot.wait(50)  # let the activation changes from showing two windows finish
    tooltip = Tooltip(owner, "Open the folder", delay=0)
    QApplication.sendEvent(owner, QEvent(QEvent.Type.Enter))
    qtbot.waitUntil(tooltip.is_visible)
    QApplication.sendEvent(other, QEvent(QEvent.Type.WindowDeactivate))
    assert tooltip.is_visible()
    QApplication.sendEvent(owner, QEvent(QEvent.Type.WindowDeactivate))
    assert not tooltip.is_visible()
