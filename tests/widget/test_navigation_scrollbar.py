"""The sidebar scrollbar is slim by default and themed separately from other scrollbars."""
import pytest
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QScrollArea, QWidget

from vgforma_ui import NavigationView, ThemeManager


def _widths(qtbot):
    nav = NavigationView()
    qtbot.addWidget(nav)
    for n in range(30):
        nav.add_page(f"page-{n}", f"Page {n}", QWidget(), icon="file")
    nav.resize(700, 260)
    nav.show()
    area = nav.findChild(QScrollArea)
    qtbot.waitUntil(lambda: area.verticalScrollBar().isVisible())
    qtbot.wait(30)
    return area.verticalScrollBar().width()


@pytest.mark.parametrize("components,expected", (
    ({}, 6),
    ({"navigation_view": {"scrollbar_thickness": 4}}, 4),
    ({"scrollbar": {"thickness": 16}}, 6),
))
def test_sidebar_scrollbar_width(qapp, qtbot, components, expected):
    ThemeManager.install(qapp, theme={"schema_version": 2, "id": "slim", "extends": "mist", "components": components})
    assert _widths(qtbot) == expected


def test_other_scrollbars_keep_the_global_thickness(qapp, qtbot):
    ThemeManager.install(qapp, theme={"schema_version": 2, "id": "slim", "extends": "mist",
                                      "components": {"navigation_view": {"scrollbar_thickness": 4}}})
    from vgforma_ui.components._base import mark_scrollbars
    area = QScrollArea()
    qtbot.addWidget(area)
    area.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOn)
    mark_scrollbars(area)
    area.show()
    qtbot.wait(30)
    assert area.verticalScrollBar().width() == 12
