"""Tests for shared control state APIs: loading, error, read-only, selected (2.4)."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QWidget

from vgforma_ui import (
    Button,
    Checkbox,
    ComboBox,
    LoadingOverlay,
    NumberBox,
    PathInput,
    Switch,
    TextArea,
    TextInput,
    ThemeManager,
)


def test_shared_error_and_read_only_states(qapp, qtbot, tmp_path):
    ThemeManager.install(qapp)
    sample = tmp_path / "a.txt"
    sample.write_text("hi", encoding="utf-8")

    ti = TextInput()
    ta = TextArea()
    nb = NumberBox(value=5)
    pi = PathInput(str(sample))
    cb = ComboBox("Mode", ["Fast", "Exact"])
    for w in (ti, ta, nb, pi, cb):
        qtbot.addWidget(w)

    for w in (ti, ta, nb, pi, cb):
        w.set_error("Required")
        assert w.error() == "Required"
        w.set_error(None)
        assert w.error() == ""

        w.set_read_only(True)
        assert w.is_read_only()
        w.set_read_only(False)
        assert not w.is_read_only()

    assert cb.property("invalid") == "false"
    cb.set_error("Invalid choice")
    assert cb.property("invalid") == "true"


def test_shared_selected_and_loading_states(qapp, qtbot):
    ThemeManager.install(qapp)

    btn = Button("Pin")
    chk = Checkbox("Agree")
    sw = Switch("Auto")
    for w in (btn, chk, sw):
        qtbot.addWidget(w)
        w.show()

    btn.set_selected(True)
    assert btn.is_selected() and btn.isCheckable()

    chk.set_selected(True)
    assert chk.is_selected()
    chk.set_read_only(True)
    qtbot.mouseClick(chk, Qt.MouseButton.LeftButton)
    assert chk.is_selected()

    sw.set_selected(True)
    assert sw.is_selected()
    sw.set_read_only(True)
    qtbot.mouseClick(sw, Qt.MouseButton.LeftButton)
    assert sw.is_selected()

    host = QWidget()
    qtbot.addWidget(host)
    overlay = LoadingOverlay(host, show_delay_ms=0, minimum_visible_ms=0)
    assert not overlay.is_loading()
    overlay.set_loading(True, message="Working")
    assert overlay.is_loading()
    overlay.set_loading(False)
    assert not overlay.is_loading()
