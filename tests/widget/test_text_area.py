"""TextArea."""
import pytest
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QWidget

from vgforma_ui import FormField, TextArea, TextInput, ThemeManager


@pytest.fixture
def host(qapp, qtbot):
    ThemeManager.install(qapp, preset="mist", mode="light").set_reduced_motion(True)
    widget = QWidget()
    qtbot.addWidget(widget)
    widget.resize(700, 600)
    widget.show()
    return widget


def make(host, *args, **kwargs):
    area = TextArea(*args, parent=host, **kwargs)
    area.setGeometry(20, 20, 420, 200)
    area.show()
    QApplication.processEvents()
    return area


@pytest.mark.parametrize(("kwargs", "error"), [
    ({"rows": 0}, ValueError), ({"rows": "4"}, TypeError), ({"max_length": 0}, ValueError),
    ({"max_length": 2.5}, TypeError),
])
def test_bad_options(host, kwargs, error):
    with pytest.raises(error):
        TextArea(**kwargs)


def test_more_rows_is_taller(host):
    assert make(host, rows=8).sizeHint().height() > make(host, rows=2).sizeHint().height()


def test_no_counter_without_a_limit(host):
    assert not make(host, "hello")._counter.isVisible()


def test_counter(host):
    area = make(host, "hello", max_length=10)
    assert area._counter.isVisible() and area._counter.text() == "5 / 10"


def test_exactly_at_the_limit_is_fine(host):
    assert not make(host, "x" * 10, max_length=10).is_over_limit()


def test_crossing_the_limit_both_ways(host):
    area = make(host, max_length=5)
    seen = []
    area.over_limit_changed.connect(seen.append)
    area.setPlainText("1234567")
    assert area.is_over_limit() and area._counter.text() == "2 over the limit"
    assert area.property("invalid") == "true"
    area.setPlainText("12345678")
    area.setPlainText("123")
    assert seen == [True, False] and area.property("invalid") == "false"


def test_text_is_never_cut_off(host):
    area = make(host, max_length=5)
    QApplication.clipboard().setText("a long pasted sentence")
    area.paste()
    assert area.toPlainText() == "a long pasted sentence"
    QApplication.clipboard().clear()


def test_initial_text_over_the_limit(host):
    assert make(host, "x" * 9, max_length=5).is_over_limit()


def test_removing_the_limit(host):
    area = make(host, "x" * 9, max_length=5)
    area.set_max_length(None)
    assert not area.is_over_limit() and not area._counter.isVisible()


def test_the_counter_has_its_own_strip(host):
    area = make(host, max_length=5)
    assert not area.viewport().geometry().intersects(area._counter.geometry())


def test_crossing_the_limit_does_not_resize_the_text(host):
    area = make(host, max_length=5)
    before = area.viewport().geometry()
    area.setPlainText("1234567")
    QApplication.processEvents()
    assert area.viewport().geometry() == before


def test_an_error_outlasts_the_limit_clearing(host):
    area = make(host, "x" * 9, max_length=5)
    area.set_error("Mention the metal.")
    area.setPlainText("ok")
    assert area.property("invalid") == "true"
    area.set_error(None)
    assert area.property("invalid") == "false"


def test_error_is_the_description(host):
    area = make(host)
    area.setAccessibleDescription("Notes for the workshop")
    area.set_error("Required.")
    assert area.accessibleDescription() == "Required."
    area.set_error(None)
    assert area.accessibleDescription() == "Notes for the workshop"


def test_form_field(host):
    area = TextArea()
    field = FormField("Notes", area)
    field.set_error("Required.")
    assert area.accessibleName() == "Notes" and area.error() == "Required."


def test_tab_moves_focus(host):
    assert make(host).tabChangesFocus()


def test_enter_adds_a_line(host, qtbot):
    area = make(host)
    qtbot.keyClicks(area, "a")
    qtbot.keyClick(area, Qt.Key.Key_Return)
    qtbot.keyClicks(area, "b")
    assert area.toPlainText() == "a\nb"


def test_same_background_as_a_text_input(host):
    make(host)
    field = TextInput(parent=host)
    field.setGeometry(20, 300, 420, 40)
    field.show()
    image = host.grab().toImage()
    assert image.pixelColor(300, 120).name() == image.pixelColor(300, 320).name()


def test_style_reaches_this_area_only(host):
    styled = make(host, style={"background": "#101020"})
    plain = TextArea(parent=host)
    plain.setGeometry(20, 300, 420, 200)
    plain.show()
    image = host.grab().toImage()
    assert image.pixelColor(300, 120).name() == "#101020"
    assert image.pixelColor(300, 400).name() != "#101020"
    styled.set_style_overrides(None)
    assert host.grab().toImage().pixelColor(300, 120).name() != "#101020"
