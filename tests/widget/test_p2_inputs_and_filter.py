"""Tests for NumberBox (4.4), PathInput / FilePicker / FolderPicker (4.8), and FilterBar (5.10)."""
from __future__ import annotations

import pytest
from PySide6.QtCore import QLocale, Qt
from PySide6.QtWidgets import QFileDialog

from vgforma_ui import FilePicker, FilterBar, FolderPicker, NumberBox, PathInput, ThemeManager


def test_number_box_stepping_clamping_locale_and_signals(qapp, qtbot):
    ThemeManager.install(qapp)
    box = NumberBox(value=10, minimum=0, maximum=25, step=5, decimals=1, suffix=" %", locale=QLocale.c())
    qtbot.addWidget(box)
    box.show()

    seen = []
    box.value_changed.connect(seen.append)

    # Programmatic set_value does not emit value_changed.
    box.set_value(12.34)
    assert box.value() == 12.3 and seen == []

    box.step_up()
    assert box.value() == 17.3 and seen == [17.3]

    qtbot.keyClick(box.text_input(), Qt.Key.Key_Down)
    assert box.value() == 12.3 and seen == [17.3, 12.3]

    box.text_input().setText("999")
    box._commit_text()
    assert box.value() == 25.0 and seen[-1] == 25.0

    with pytest.raises(ValueError, match="minimum"):
        NumberBox(minimum=10, maximum=5)


def test_path_input_and_pickers(qapp, qtbot, tmp_path, monkeypatch):
    ThemeManager.install(qapp)
    sample = tmp_path / "design.stl"
    sample.write_text("solid", encoding="utf-8")

    file_picker = FilePicker(must_exist=True)
    qtbot.addWidget(file_picker)
    seen = []
    file_picker.path_changed.connect(seen.append)

    monkeypatch.setattr(QFileDialog, "getOpenFileName", lambda *a: (str(sample), ""))
    assert file_picker.browse() == str(sample)
    assert file_picker.path() == str(sample)
    assert file_picker.error() == "" and seen == [str(sample)]

    file_picker.set_path(str(tmp_path / "missing.stl"))
    assert file_picker.error()

    folder_picker = FolderPicker()
    qtbot.addWidget(folder_picker)
    monkeypatch.setattr(QFileDialog, "getExistingDirectory", lambda *a: str(tmp_path))
    assert folder_picker.browse() == str(tmp_path)
    assert isinstance(folder_picker, PathInput)


def test_filter_bar_adds_updates_removes_and_clears(qapp, qtbot):
    from PySide6.QtWidgets import QWidget

    ThemeManager.install(qapp)
    host = QWidget()
    qtbot.addWidget(host)
    bar = FilterBar(host)
    host.show()
    assert not bar.isVisible()

    removed, cleared = [], []
    bar.filter_removed.connect(removed.append)
    bar.cleared.connect(lambda: cleared.append(True))

    bar.add_filter("type", "3D Models", category="Type")
    assert bar.isVisible()
    assert not bar._clear.isVisible()
    assert bar.filters() == {"type": "Type: 3D Models"}

    bar.add_filter("band", "Exact")
    assert bar._clear.isVisible()

    bar.add_filter("type", "Photos", category="Type")
    assert bar.filters()["type"] == "Type: Photos"

    bar.remove_filter("band")
    assert removed == ["band"]
    assert not bar._clear.isVisible()

    bar.add_filter("band", "Strong")
    bar.clear()
    assert cleared == [True]
    assert bar.filters() == {} and not bar.isVisible()
