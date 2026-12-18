"""Windows integration tests: live accent sync (7.2), taskbar progress (7.4), window state (7.6)."""
from __future__ import annotations

import pytest
from PySide6.QtCore import QSettings, Qt
from PySide6.QtWidgets import QLabel, QSplitter, QWidget

from vgforma_ui import (
    ProgressBar,
    TaskbarProgress,
    ThemeManager,
    apply_window_state,
    bind_window_state,
    capture_window_state,
)
from vgforma_ui.theme import system_contrast


def test_live_system_accent_sync_and_explicit_override(qapp, monkeypatch):
    colors = ["#2A6F97"]
    monkeypatch.setattr(system_contrast, "read_system_accent", lambda _app: colors[0])

    manager = ThemeManager.install(qapp, preset="mist", mode="light", follow_system_accent=True)
    assert manager.follows_system_accent is True
    assert manager.snapshot.color("accent").lower() == "#2a6f97"

    # Simulated Windows accent change via paletteChanged
    colors[0] = "#8E3A59"
    qapp.paletteChanged.emit(qapp.palette())
    assert manager.snapshot.color("accent").lower() == "#8e3a59"

    # Explicit library accent wins over system accent until cleared
    manager.set_accent("blue")
    assert manager.snapshot.color("accent").lower() != "#8e3a59"
    manager.set_accent(None)
    assert manager.snapshot.color("accent").lower() == "#8e3a59"

    manager.set_follow_system_accent(False)
    assert manager.follows_system_accent is False


def test_taskbar_progress_states_and_progress_bar_binding(qapp, qtbot):
    ThemeManager.install(qapp)
    window = QWidget()
    qtbot.addWidget(window)
    window.resize(240, 120)
    window.show()

    taskbar = TaskbarProgress(window)
    assert taskbar.state() == "none"

    taskbar.set_progress(150, 100)
    assert taskbar.value() == 100 and taskbar.maximum() == 100 and taskbar.state() == "normal"

    taskbar.set_state("paused")
    assert taskbar.state() == "paused"

    with pytest.raises(ValueError, match="state"):
        taskbar.set_state("spinning")

    bar = ProgressBar()
    bar.setRange(0, 0)
    taskbar.bind(bar)
    assert taskbar.state() == "indeterminate"
    bar.setRange(0, 100)
    bar.setValue(42)
    assert taskbar.state() == "normal" and taskbar.value() == 42

    taskbar.clear()
    assert taskbar.state() == "none"


def test_window_state_saves_restores_and_clamps(qapp, qtbot, tmp_path):
    window = QWidget()
    qtbot.addWidget(window)
    splitter = QSplitter(Qt.Orientation.Horizontal, window)
    splitter.addWidget(QLabel("Left"))
    splitter.addWidget(QLabel("Right"))
    splitter.setSizes([180, 320])
    window.setGeometry(120, 140, 500, 360)
    window.show()

    captured = capture_window_state(window, splitter)
    assert captured["width"] == 500 and captured["height"] == 360
    assert len(captured["splitters"]) == 1

    # Off-screen positions clamp back onto an available screen.
    assert apply_window_state(window, {**captured, "x": 999_999, "y": 999_999}, splitter)
    assert window.x() < 50_000 and window.y() < 50_000

    store_file = tmp_path / "window.json"
    state = bind_window_state(window, store_file, splitter)
    window.resize(620, 410)
    splitter.setSizes([240, 380])
    window.close()
    assert store_file.is_file()

    reopened = QWidget()
    qtbot.addWidget(reopened)
    reopened_split = QSplitter(Qt.Orientation.Horizontal, reopened)
    reopened_split.addWidget(QLabel("Left"))
    reopened_split.addWidget(QLabel("Right"))
    assert bind_window_state(reopened, store_file, reopened_split).restore()
    assert reopened.width() == 620 and reopened.height() == 410
    assert state.restore()

    settings = QSettings(str(tmp_path / "app.ini"), QSettings.Format.IniFormat)
    ini_state = bind_window_state(window, settings, splitter, key="main_window")
    ini_state.save()
    assert settings.value("main_window")
