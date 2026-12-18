"""Tests for SplitPane (4.34), BreadcrumbBar (4.29), and Skeleton (4.17)."""
from __future__ import annotations

import pytest
from PySide6.QtCore import QSettings, Qt
from PySide6.QtWidgets import QLabel

from vgforma_ui import BreadcrumbBar, Skeleton, SplitPane, ThemeManager


def test_split_pane_persists_and_restores_sizes(qapp, qtbot, tmp_path):
    ThemeManager.install(qapp)
    left, right = QLabel("Left"), QLabel("Right")
    split = SplitPane(left, right, orientation="horizontal", sizes=(150, 350))
    qtbot.addWidget(split)
    split.resize(500, 300)
    split.show()

    store_file = tmp_path / "split.json"
    saved = split.save_sizes(store_file, key="main")
    assert len(saved) == 2

    split.setSizes([250, 250])
    assert split.restore_sizes(store_file, key="main")
    assert split.sizes() == saved

    settings = QSettings(str(tmp_path / "split.ini"), QSettings.Format.IniFormat)
    assert not split.bind_state(settings, key="pane")
    split.setSizes([180, 320])
    expected = split.save_sizes(settings, key="pane")

    reopened = SplitPane(QLabel("A"), QLabel("B"))
    qtbot.addWidget(reopened)
    reopened.resize(500, 300)
    assert reopened.bind_state(settings, key="pane")
    assert reopened.sizes() == expected


def test_breadcrumb_bar_navigation_and_push_pop(qapp, qtbot):
    ThemeManager.install(qapp)
    bar = BreadcrumbBar([("root", "Library"), ("rings", "Rings"), ("gold", "Gold")])
    qtbot.addWidget(bar)
    bar.show()

    clicked = []
    bar.item_clicked.connect(clicked.append)

    buttons = bar.findChildren(type(bar._widgets[0]))
    qtbot.mouseClick(buttons[0], Qt.MouseButton.LeftButton)
    assert clicked == ["root"]

    bar.push("halo", "Halo")
    assert [k for k, _ in bar.items()] == ["root", "rings", "gold", "halo"]

    bar.pop_to("rings")
    assert [k for k, _ in bar.items()] == ["root", "rings"]

    with pytest.raises(KeyError):
        bar.pop_to("missing")


def test_skeleton_shapes_and_reduced_motion(qapp, qtbot):
    manager = ThemeManager.install(qapp)
    manager.set_reduced_motion(False)

    text_skel = Skeleton(shape="text", width=180)
    circle_skel = Skeleton(shape="circle", width=44)
    rect_skel = Skeleton(shape="rect", width=200, height=90)
    for w in (text_skel, circle_skel, rect_skel):
        qtbot.addWidget(w)
        w.show()
        assert not w.grab().isNull()

    assert text_skel._timer.isActive()
    manager.set_reduced_motion(True)
    assert not text_skel._timer.isActive()
