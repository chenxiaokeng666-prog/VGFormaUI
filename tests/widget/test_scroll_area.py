"""ScrollArea."""
import pytest
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QWidget

from vgforma_ui import Button, Column, Row, ScrollArea, Text, ThemeManager


@pytest.fixture
def host(qapp, qtbot):
    ThemeManager.install(qapp, preset="mist", mode="light").set_reduced_motion(True)
    widget = QWidget()
    qtbot.addWidget(widget)
    widget.resize(700, 600)
    widget.show()
    return widget


def block(width=200, height=1000):
    widget = QWidget()
    widget.setMinimumSize(width, height)
    return widget


def settle():
    for _ in range(3):
        QApplication.processEvents()


def make(host, content=None, **kwargs):
    area = ScrollArea(content, host, **kwargs)
    area.setGeometry(20, 20, 400, 300)
    area.show()
    settle()
    return area


def test_bad_axis(host):
    with pytest.raises(ValueError):
        ScrollArea(axis="diagonal")


@pytest.mark.parametrize(("axis", "vertical", "horizontal"), [
    ("vertical", True, False), ("horizontal", False, True), ("both", True, True),
])
def test_axes(host, axis, vertical, horizontal):
    area = make(host, block(), axis=axis)
    off = Qt.ScrollBarPolicy.ScrollBarAlwaysOff
    assert (area.verticalScrollBarPolicy() != off) is vertical
    assert (area.horizontalScrollBarPolicy() != off) is horizontal


def test_scrollbars_are_themed(host):
    area = make(host, block())
    assert area.verticalScrollBar().property("vgf") == "scrollbar"
    assert area.horizontalScrollBar().property("vgf") == "scrollbar"


def test_content_is_transparent(host):
    area = make(host, block())
    assert not area.viewport().autoFillBackground() and not area.widget().autoFillBackground()


def test_a_scrollbar_only_when_needed(host):
    assert not make(host, block(height=100)).verticalScrollBar().isVisible()
    assert make(host, block()).verticalScrollBar().isVisible()


def test_scroll_to_end_and_start(host):
    area = make(host, block())
    area.scroll_to_end()
    bar = area.verticalScrollBar()
    assert bar.value() == bar.maximum() > 0
    area.scroll_to_start()
    assert bar.value() == 0


def test_scroll_to_end_is_sideways_on_a_horizontal_area(host):
    area = make(host, block(2000, 100), axis="horizontal")
    area.scroll_to_end()
    assert area.horizontalScrollBar().value() == area.horizontalScrollBar().maximum() > 0


def test_a_non_scrolling_axis_is_not_clipped(host):
    assert make(host, block(width=640)).minimumSizeHint().width() >= 640
    assert make(host, block(2000, 240), axis="horizontal").minimumSizeHint().height() >= 240


def test_an_explicit_minimum_width_beats_the_contents_hint(host):
    content = Row(*(Button(f"A fairly long button {i}") for i in range(8)))
    assert content.minimumSizeHint().width() > 600
    content.setMinimumWidth(180)
    assert make(host, content).minimumSizeHint().width() < 300


# ---- keyboard ----

def test_not_a_tab_stop_when_the_content_fits(host):
    assert make(host, block(height=100)).focusPolicy() == Qt.FocusPolicy.NoFocus


def test_a_tab_stop_when_text_overflows(host):
    assert make(host, block()).focusPolicy() == Qt.FocusPolicy.TabFocus


def test_not_a_tab_stop_when_there_are_controls_inside(host):
    content = Column(*(Button(f"Item {i}") for i in range(30)))
    area = make(host, content)
    assert area.verticalScrollBar().maximum() > 0
    assert area.focusPolicy() == Qt.FocusPolicy.NoFocus


def test_becomes_a_tab_stop_when_content_grows(host):
    content = Column(Text("Short"))
    area = make(host, content)
    assert area.focusPolicy() == Qt.FocusPolicy.NoFocus
    content.setMinimumHeight(1500)
    settle()
    assert area.focusPolicy() == Qt.FocusPolicy.TabFocus


@pytest.mark.parametrize(("key", "at_end"), [(Qt.Key.Key_End, True), (Qt.Key.Key_Home, False)])
def test_home_and_end(host, qtbot, key, at_end):
    area = make(host, block())
    bar = area.verticalScrollBar()
    bar.setValue(bar.maximum() // 2)
    qtbot.keyClick(area, key)
    assert bar.value() == (bar.maximum() if at_end else 0)


def test_page_down(host, qtbot):
    area = make(host, block())
    qtbot.keyClick(area, Qt.Key.Key_PageDown)
    assert area.verticalScrollBar().value() > 0


def test_focus_ring(host):
    area = make(host, block())
    host.activateWindow()
    QApplication.processEvents()
    area.setFocus(Qt.FocusReason.TabFocusReason)
    QApplication.processEvents()
    assert area.hasFocus() and area._ring.isVisible()
    assert area._ring.geometry() == area.viewport().geometry()
    assert not area._ring.geometry().intersects(area.verticalScrollBar().parentWidget().geometry())
    area.clearFocus()
    QApplication.processEvents()
    assert not area._ring.isVisible()


# ---- gutter ----

def test_without_a_gutter_the_content_narrows_when_the_bar_appears(host):
    area = make(host, block(100, 100))
    before = area.viewport().width()
    area.widget().setMinimumHeight(1000)
    settle()
    assert area.viewport().width() < before


def test_with_a_gutter_it_does_not(host):
    area = make(host, block(100, 100), stable_gutter=True)
    before = area.viewport().geometry()
    area.widget().setMinimumHeight(1000)
    settle()
    assert area.verticalScrollBar().isVisible() and area.viewport().width() == before.width()


def test_gutter_is_on_the_left_in_rtl(host):
    area = make(host, block(100, 100), stable_gutter=True)
    area.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
    settle()
    assert area.viewport().x() > 0


# ---- styling ----

def test_thickness(host):
    area = make(host, block(), style={"thickness": 22})
    settle()
    assert area.verticalScrollBar().width() == 22


def test_clearing_the_style(host):
    area = make(host, block(), style={"thickness": 22})
    area.set_style_overrides(None)
    settle()
    assert area.verticalScrollBar().width() != 22


def test_a_style_set_later(host):
    area = make(host, block())
    area.set_style_overrides({"thickness": 22})
    settle()
    assert area.verticalScrollBar().width() == 22


def test_a_style_does_not_reach_a_scroll_area_inside(host):
    inner = ScrollArea(block(100, 2000))
    inner.setFixedHeight(200)
    content = Column(inner, block(100, 1000))
    outer = make(host, content, style={"thickness": 22})
    settle()
    assert outer.verticalScrollBar().width() == 22
    assert inner.verticalScrollBar().isVisible() and inner.verticalScrollBar().width() != 22


def test_row_in_a_horizontal_area(host):
    area = make(host, Row(*(Button(f"Filter number {i}") for i in range(20))), axis="horizontal")
    assert area.horizontalScrollBar().isVisible()
