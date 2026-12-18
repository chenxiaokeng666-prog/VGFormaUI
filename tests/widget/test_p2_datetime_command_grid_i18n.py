"""Tests for Calendar/DatePicker/TimePicker (4.6), CommandBar (4.27), Grid (4.35), signal audit (1.8), i18n."""
from __future__ import annotations

import sys
from pathlib import Path

from PySide6.QtCore import QDate, QEvent, QLocale, QTime, QTranslator
from PySide6.QtWidgets import QLabel, QWidget

from vgforma_ui import (
    AccentPicker,
    Calendar,
    CommandBar,
    DatePicker,
    Grid,
    Slider,
    ThemeManager,
    TimePicker,
    TranslationManager,
)

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
import extract_translations  # noqa: E402


def test_calendar_date_picker_and_time_picker(qapp, qtbot):
    ThemeManager.install(qapp)

    cal = Calendar(QDate(2026, 6, 15), locale=QLocale.c())
    qtbot.addWidget(cal)
    assert cal.selected_date() == QDate(2026, 6, 15)

    picker = DatePicker(QDate(2026, 6, 15), locale=QLocale.c())
    qtbot.addWidget(picker)
    picker.show()
    dates = []
    picker.date_changed.connect(dates.append)

    picker.set_date(QDate(2026, 7, 1))
    assert picker.date() == QDate(2026, 7, 1) and dates == []
    picker._picked(QDate(2026, 7, 4))
    assert picker.date() == QDate(2026, 7, 4) and dates == [QDate(2026, 7, 4)]

    tp = TimePicker(QTime(14, 30), minute_step=15, use_24h=False)
    qtbot.addWidget(tp)
    times = []
    tp.time_changed.connect(times.append)
    tp.set_time(QTime(15, 0))
    assert tp.time() == QTime(15, 0) and times == []
    tp._minute.setCurrentIndex(1)
    assert tp.time() == QTime(15, 15) and times == [QTime(15, 15)]


def test_command_bar_overflows_when_narrow(qapp, qtbot):
    ThemeManager.install(qapp)
    bar = CommandBar()
    qtbot.addWidget(bar)
    triggered = []
    bar.command_triggered.connect(triggered.append)
    for key in ("new", "open", "save", "export", "print", "settings"):
        bar.add_command(key, key.title(), icon="folder")
    bar.add_separator()

    bar.resize(900, 40)
    bar.show()
    assert bar.overflow_keys() == []
    assert not bar._more.isVisible()

    bar.resize(160, 40)
    qapp.processEvents()
    assert bar.overflow_keys()
    assert bar._more.isVisible()

    bar.command("new").click()
    assert triggered == ["new"]


def test_grid_auto_flow_and_explicit_placement(qapp, qtbot):
    ThemeManager.install(qapp)
    grid = Grid(columns=2, gap=3)
    qtbot.addWidget(grid)
    a, b, c = QLabel("A"), QLabel("B"), QLabel("C")
    grid.add(a)
    grid.add(b)
    grid.add(c, column_span=2)
    assert grid.grid_layout().getItemPosition(0)[:2] == (0, 0)
    assert grid.grid_layout().getItemPosition(1)[:2] == (0, 1)
    assert grid.grid_layout().getItemPosition(2) == (1, 0, 1, 2)


def test_signal_audit_accent_picker_and_slider(qapp, qtbot):
    ThemeManager.install(qapp)
    picker = AccentPicker()
    qtbot.addWidget(picker)
    picked = []
    picker.accent_changed.connect(picked.append)
    picker.set_accent("blue")
    assert picked == []

    slider = Slider("Zoom")
    qtbot.addWidget(slider)
    changed, committed = [], []
    slider.valueChanged.connect(changed.append)
    slider.value_committed.connect(committed.append)
    slider.setValue(40)
    assert changed == [40] and committed == []


def test_translation_extraction_and_live_language_switch(qapp, qtbot, tmp_path):
    contexts = extract_translations.collect_strings(Path(__file__).resolve().parents[2] / "src" / "vgforma_ui")
    assert contexts
    out_ts = tmp_path / "vgforma_ui_en.ts"
    out_ts.write_text(extract_translations.build_ts_xml(contexts), encoding="utf-8")
    content = out_ts.read_text(encoding="utf-8")
    assert "<!DOCTYPE TS>" in content and "<source>" in content

    class Watcher(QWidget):
        def __init__(self) -> None:
            super().__init__()
            self.saw_language_change = False

        def changeEvent(self, event) -> None:
            if event.type() == QEvent.Type.LanguageChange:
                self.saw_language_change = True
            super().changeEvent(event)

    w = Watcher()
    qtbot.addWidget(w)
    w.show()

    i18n = TranslationManager.install(qapp)
    seen = []
    i18n.language_changed.connect(seen.append)
    dummy = QTranslator()
    assert i18n.set_locale(QLocale("fr_FR"), translator=dummy)
    assert w.saw_language_change
    assert seen and seen[-1].name() == "fr_FR"
    i18n.clear()
