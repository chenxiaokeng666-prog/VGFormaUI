"""Tests for ColorPicker (4.7), TagInput (4.10), TeachingTip (4.18), Drawer (4.23),
CommandPalette (4.31), Pagination/Stepper (4.32), PropertyGrid (5.9), StatCard/Sparkline (5.11).
"""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QColorDialog, QLabel, QWidget

from vgforma_ui import (
    Button,
    ColorPicker,
    CommandEntry,
    CommandPalette,
    Drawer,
    Pagination,
    PropertyGrid,
    PropertyItem,
    Sparkline,
    StatCard,
    Stepper,
    TagInput,
    TeachingTip,
    ThemeManager,
)


def test_color_picker_dialog_and_hex_validation(qapp, qtbot, monkeypatch):
    ThemeManager.install(qapp)
    picker = ColorPicker("#2563EB")
    qtbot.addWidget(picker)
    seen = []
    picker.color_changed.connect(seen.append)

    picker.set_color("#10B981")
    assert picker.hex() == "#10B981" and seen == []

    picker._input.setText("not-a-color")
    picker._commit_text()
    assert picker._input.error()

    monkeypatch.setattr(QColorDialog, "getColor", lambda *a: QColor("#EF4444"))
    assert picker.open_dialog() == "#EF4444"
    assert seen == ["#EF4444"]


def test_tag_input_enter_comma_backspace_and_dedup(qapp, qtbot):
    ThemeManager.install(qapp)
    ti = TagInput(["ring"])
    qtbot.addWidget(ti)
    ti.show()
    seen = []
    ti.tags_changed.connect(seen.append)

    ti._input.setText("gold")
    qtbot.keyClick(ti._input, Qt.Key.Key_Return)
    assert ti.tags() == ["ring", "gold"]
    assert not ti.add_tag("gold")  # deduplicated

    ti._on_edited("halo,")
    assert ti.tags() == ["ring", "gold", "halo"]

    qtbot.keyClick(ti._input, Qt.Key.Key_Backspace)
    assert ti.tags() == ["ring", "gold"] and seen[-1] == ["ring", "gold"]


def test_teaching_tip_and_drawer(qapp, qtbot):
    ThemeManager.install(qapp)
    host = QWidget()
    host.resize(600, 400)
    qtbot.addWidget(host)
    btn = Button("Filters", parent=host)
    host.show()

    tip = TeachingTip("Tip", "Try filters", action_text="Got it")
    qtbot.addWidget(tip)
    acted = []
    tip.action_clicked.connect(lambda: acted.append(True))
    tip.show_near(btn)
    assert tip.isVisible()
    tip._action.click()
    assert acted == [True] and not tip.isVisible()

    drawer = Drawer(host, title="Inspector", edge="right", width=280)
    drawer.set_content(QLabel("Details"))
    closed = []
    drawer.closed.connect(lambda: closed.append(True))
    drawer.open()
    assert drawer.isVisible()
    drawer.close()
    assert not drawer.isVisible() and closed == [True]


def test_command_palette_pagination_and_stepper(qapp, qtbot):
    ThemeManager.install(qapp)
    host = QWidget()
    qtbot.addWidget(host)
    host.show()

    palette = CommandPalette(host)
    ran = []
    palette.set_commands([
        CommandEntry("open", "Open folder", category="File", shortcut="Ctrl+O"),
        CommandEntry("reindex", "Reindex library", category="Catalog", callback=lambda: ran.append("cb")),
    ])
    palette.open_palette()
    palette._search.setText("reindex")
    qtbot.keyClick(palette._search, Qt.Key.Key_Return)
    assert ran == ["cb"] and not palette.isVisible()

    pager = Pagination(total_pages=5, current_page=1)
    qtbot.addWidget(pager)
    pages = []
    pager.page_changed.connect(pages.append)
    pager.set_page(3)
    assert pager.current_page() == 3 and pages == []
    pager._next.click()
    assert pager.current_page() == 4 and pages == [4]

    stepper = Stepper(["Connect", "Index", "Done"])
    qtbot.addWidget(stepper)
    steps = []
    stepper.step_changed.connect(steps.append)
    stepper.next_step()
    assert stepper.current_step() == 1 and steps == [1]


def test_property_grid_and_stat_card(qapp, qtbot):
    ThemeManager.install(qapp)
    pg = PropertyGrid([
        PropertyItem("name", "Name", "Halo"),
        PropertyItem("enabled", "Enabled", True, kind="bool"),
        PropertyItem("count", "Count", 12, kind="int"),
        PropertyItem("mode", "Mode", "Exact", kind="choice", choices=("Exact", "Fast")),
    ])
    qtbot.addWidget(pg)
    assert pg.value("name") == "Halo"
    assert pg.value("enabled") is True
    assert pg.value("count") == 12
    assert pg.value("mode") == "Exact"

    changes = []
    pg.value_changed.connect(lambda k, v: changes.append((k, v)))
    pg.set_value("count", 25)
    assert pg.value("count") == 25 and changes == []

    card = StatCard("Indexed", "35,573", delta="+12%", tone="success", trend=[10, 14, 18, 25])
    qtbot.addWidget(card)
    card.resize(260, 160)
    card.show()
    assert not card.grab().isNull()
    assert isinstance(card._sparkline, Sparkline)
