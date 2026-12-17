"""Avatar, UserCard and NavigationRail."""
import pytest
from PySide6.QtCore import QPoint, Qt
from PySide6.QtGui import QIcon, QImage
from PySide6.QtWidgets import QApplication, QVBoxLayout, QWidget

from vgforma_ui import Avatar, Button, Menu, NavigationRail, ThemeManager, UserCard


@pytest.fixture
def host(qapp, qtbot):
    ThemeManager.install(qapp, preset="mist", mode="light").set_reduced_motion(True)
    widget = QWidget()
    qtbot.addWidget(widget)
    widget.resize(500, 600)
    widget.show()
    widget.activateWindow()
    return widget


def settle():
    for _ in range(3):
        QApplication.processEvents()


def solid(color, width=40, height=20):
    image = QImage(width, height, QImage.Format.Format_RGB32)
    image.fill(color)
    return image


# ---- Avatar ----

@pytest.mark.parametrize(("name", "initials"), [
    ("Alex Morgan", "AM"), ("Grove", "G"), ("maria del carmen", "MC"), ("  Sam  ", "S"), ("Ana & Co", "AC"),
    ("#1", "#"),
])
def test_initials(host, name, initials):
    assert Avatar(name).initials() == initials


def test_avatar_is_square(host):
    for size in ("sm", "md", "lg"):
        avatar = Avatar("A", host, size=size)
        assert avatar.width() == avatar.height() > 0


@pytest.mark.parametrize("kwargs", [{"size": "xl"}, {"shape": "star"}])
def test_bad_avatar_options(host, kwargs):
    with pytest.raises(ValueError):
        Avatar("A", **kwargs)


def test_empty_avatar_name(host):
    with pytest.raises(ValueError):
        Avatar("  ")


def test_avatar_accessible_name(host):
    avatar = Avatar("Alex Morgan", host)
    avatar.set_name("Sam Lee")
    assert avatar.accessibleName() == "Sam Lee"


def test_image_is_drawn(host):
    avatar = Avatar("A", host, image=solid(Qt.GlobalColor.red))
    avatar.show()
    settle()
    image = avatar.grab().toImage()
    assert image.pixelColor(avatar.width() // 2, avatar.height() // 2).name() == "#ff0000"


def test_a_null_image_falls_back_to_initials(host):
    assert Avatar("A", image=QImage()).image() is None


# ---- UserCard ----

def make_card(host, **kwargs):
    kwargs.setdefault("detail", "Platform admin")
    card = UserCard("Alex Morgan", host, **kwargs)
    card.setGeometry(20, 300, 240, card.sizeHint().height())
    card.show()
    settle()
    return card


def test_name_and_detail_are_read(host):
    card = make_card(host)
    assert card.accessibleName() == "Alex Morgan" and card.accessibleDescription() == "Platform admin"
    card.set_detail("alex@example.com")
    assert card.accessibleDescription() == "alex@example.com"


@pytest.mark.parametrize("key", [Qt.Key.Key_Space, Qt.Key.Key_Return])
def test_keyboard_activates(host, qtbot, key):
    card = make_card(host)
    seen = []
    card.clicked.connect(lambda: seen.append(1))
    qtbot.keyClick(card, key)
    assert seen == [1]


def test_click_opens_the_menu_above(host, qtbot, monkeypatch):
    menu = Menu(parent=host)
    menu.add_item("Sign out")
    opened = []
    monkeypatch.setattr(menu, "popup", opened.append)
    card = make_card(host, menu=menu)
    qtbot.mouseClick(card, Qt.MouseButton.LeftButton)
    assert len(opened) == 1 and opened[0].y() < card.mapToGlobal(QPoint()).y()


def test_without_a_menu_nothing_opens(host, qtbot):
    card = make_card(host)
    qtbot.mouseClick(card, Qt.MouseButton.LeftButton)
    assert card.menu() is None


def test_one_tab_stop(host):
    card = make_card(host)
    assert card.focusPolicy() == Qt.FocusPolicy.StrongFocus
    assert card._avatar.focusPolicy() == Qt.FocusPolicy.NoFocus


def test_long_text_does_not_widen_the_minimum(host):
    card = make_card(host, detail="a-very-long-email-address-that-goes-on@example.com")
    assert card.minimumSizeHint().width() < 120


# ---- NavigationRail ----

@pytest.fixture
def rail(host):
    widget = NavigationRail(label="Apps")
    widget.add_item("projects", "Projects", icon="folder")
    widget.add_item("mail", "Mail", icon="mail")
    widget.add_item("help", "Help", icon="help", footer=True)
    after = Button("After the rail")
    layout = QVBoxLayout(host)
    layout.addWidget(widget, 1)
    layout.addWidget(after)
    settle()
    return widget


def test_first_item_is_current(rail):
    assert rail.current_key() == "projects"


def test_click_selects_and_activates(rail, qtbot):
    changed, activated = [], []
    rail.selection_changed.connect(changed.append)
    rail.item_activated.connect(activated.append)
    qtbot.mouseClick(rail._buttons["mail"], Qt.MouseButton.LeftButton)
    assert changed == ["mail"] and activated == ["mail"]


def test_setting_the_key_is_not_an_activation(rail):
    activated = []
    rail.item_activated.connect(activated.append)
    rail.set_current_key("help")
    assert activated == []


def test_one_tab_stop_in_the_rail(rail):
    stops = [k for k, b in rail._buttons.items() if b.focusPolicy() & Qt.FocusPolicy.TabFocus]
    assert stops == ["projects"]


@pytest.mark.parametrize(("key", "lands"), [
    (Qt.Key.Key_Down, "mail"), (Qt.Key.Key_Up, "help"), (Qt.Key.Key_End, "help"), (Qt.Key.Key_Home, "projects"),
])
def test_arrows_move_focus_without_selecting(rail, qtbot, key, lands):
    start = rail._buttons["projects"]
    start.setFocus()
    settle()
    qtbot.keyClick(start, key)
    settle()
    assert rail._buttons[lands].hasFocus() and rail.current_key() == "projects"


def test_enter_activates_the_focused_item(rail, qtbot):
    rail._buttons["projects"].setFocus()
    qtbot.keyClick(rail._buttons["projects"], Qt.Key.Key_Down)
    qtbot.keyClick(rail._buttons["mail"], Qt.Key.Key_Return)
    assert rail.current_key() == "mail"


def test_left_and_right_do_not_select(rail, qtbot):
    qtbot.keyClick(rail._buttons["projects"], Qt.Key.Key_Right)
    assert rail.current_key() == "projects"


def test_footer_items_are_at_the_bottom(rail):
    assert rail._buttons["help"].y() > rail._buttons["mail"].y() + 100


def test_status_dot_has_a_label(rail):
    rail.set_status("mail", "3 unread messages")
    assert rail._buttons["mail"].accessibleDescription() == "3 unread messages"
    with pytest.raises(ValueError):
        rail.set_status("mail", " ")


def test_labels_are_names_and_tooltips(rail):
    button = rail._buttons["mail"]
    assert button.accessibleName() == "Mail" and button.toolTip() == "Mail"


@pytest.mark.parametrize(("key", "label", "icon"), [
    ("mail", "Again", "mail"), ("x", " ", "mail"), ("x", "X", "not-an-icon"), ("x", "X", QIcon()),
])
def test_bad_items(rail, key, label, icon):
    with pytest.raises(ValueError):
        rail.add_item(key, label, icon=icon)


def test_a_rail_needs_a_name(host):
    with pytest.raises(ValueError):
        NavigationRail(label=" ")
