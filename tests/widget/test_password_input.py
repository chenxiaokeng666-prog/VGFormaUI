"""PasswordInput."""
import pytest
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QLineEdit, QWidget

from vgforma_ui import FormField, PasswordInput, ThemeManager

Echo = QLineEdit.EchoMode


@pytest.fixture
def host(qapp, qtbot):
    ThemeManager.install(qapp, preset="mist", mode="light").set_reduced_motion(True)
    widget = QWidget()
    qtbot.addWidget(widget)
    widget.resize(700, 600)
    widget.show()
    return widget


def make(host, **kwargs):
    field = PasswordInput("s3cret", host, **kwargs)
    field.move(20, 20)
    field.resize(320, field.minimumHeight())
    field.show()
    QApplication.processEvents()
    return field


@pytest.fixture
def field(host):
    return make(host)


def test_starts_hidden(field):
    assert field.echoMode() == Echo.Password and not field.is_revealed()
    assert field.displayText() != "s3cret" and field.text() == "s3cret"


def test_click_shows_and_hides(field, qtbot):
    seen = []
    field.revealed_changed.connect(seen.append)
    qtbot.mouseClick(field.reveal_button, Qt.MouseButton.LeftButton)
    assert field.echoMode() == Echo.Normal
    qtbot.mouseClick(field.reveal_button, Qt.MouseButton.LeftButton)
    assert field.echoMode() == Echo.Password and seen == [True, False]


def test_space_toggles(field, qtbot):
    qtbot.keyClick(field.reveal_button, Qt.Key.Key_Space)
    assert field.is_revealed()


def test_tab_reaches_the_button(field):
    assert field.reveal_button.focusPolicy() == Qt.FocusPolicy.TabFocus


def test_the_button_says_what_it_will_do(field):
    assert field.reveal_button.accessibleName() == "Show password"
    field.set_revealed(True)
    assert field.reveal_button.accessibleName() == "Hide password"
    assert field.reveal_button._name == "eye-off"


def test_disabling_hides_it_again(field):
    field.set_revealed(True)
    field.setEnabled(False)
    assert field.echoMode() == Echo.Password


def test_it_cannot_be_shown_while_disabled(field):
    field.setEnabled(False)
    field.set_revealed(True)
    assert not field.is_revealed()


def test_going_off_screen_hides_it_again(field, host):
    field.set_revealed(True)
    host.hide()
    QApplication.processEvents()
    assert field.echoMode() == Echo.Password


def test_not_revealable(host):
    field = make(host, revealable=False)
    assert not field.reveal_button.isVisible()
    field.set_revealed(True)
    assert field.echoMode() == Echo.Password
    assert field.textMargins().right() == 0


def test_making_it_not_revealable_hides_it(field):
    field.set_revealed(True)
    field.set_revealable(False)
    assert field.echoMode() == Echo.Password


@pytest.mark.parametrize("size", ["sm", "md", "lg"])
def test_the_button_fits_inside(host, size):
    field = make(host, size=size)
    assert field.rect().contains(field.reveal_button.geometry())
    assert field.textMargins().right() >= field.reveal_button.width()


def test_right_to_left(field):
    field.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
    QApplication.processEvents()
    assert field.reveal_button.x() < field.width() // 2
    assert field.textMargins().left() > 0 and field.textMargins().right() == 0


def test_form_field_error(host):
    field = PasswordInput()
    form = FormField("Secret key", field)
    form.set_error("Wrong key.")
    assert field.error() == "Wrong key." and field.property("invalid") == "true"


def test_style_and_eye_colour(host):
    field = make(host, style={"background": "#101020", "foreground": "#f0e000"})
    assert field.reveal_button.style_overrides() == {"foreground": "#f0e000"}
    field.set_style_overrides(None)
    assert field.reveal_button.style_overrides() == {}
