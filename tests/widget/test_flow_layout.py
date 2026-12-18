"""Wrapping, sizing and ownership of the native Qt FlowLayout."""
import pytest
from PySide6.QtCore import QSize, Qt
from PySide6.QtWidgets import QLabel, QPushButton, QWidget

from vgforma_ui import FlowLayout, ThemeManager


def make_flow(qtbot, sizes, **options):
    host = QWidget()
    qtbot.addWidget(host)
    flow = FlowLayout(host, **options)
    children = []
    for width, height in sizes:
        button = QPushButton("Action")
        button.setFixedSize(width, height)
        flow.addWidget(button)
        children.append(button)
    return host, flow, children


def test_wraps_only_when_the_next_item_cannot_fit(qtbot):
    host, flow, (first, second, third) = make_flow(qtbot, [(60, 28), (60, 40), (50, 28)])
    gap = flow.spacing()
    host.resize(120 + gap, 150)
    host.show()
    assert first.y() == second.y() == 0
    assert third.y() == 40 + gap
    assert flow.heightForWidth(host.width()) == third.y() + third.height()

    host.resize(119 + gap, 150)
    assert first.y() < second.y()
    assert second.y() == third.y()
    assert flow.minimumSize() == QSize(60, 40)


def test_rtl_mirrors_positions_and_preserves_order(qtbot):
    host, flow, (first, second) = make_flow(qtbot, [(60, 28), (50, 28)], padding=2)
    host.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
    host.resize(200, 100)
    host.show()
    assert first.geometry().right() == host.width() - flow.contentsMargins().right() - 1
    assert first.x() - second.geometry().right() - 1 == flow.spacing()
    first.setFocus()
    assert host.focusWidget() is first
    assert host.focusNextChild()
    assert host.focusWidget() is second


def test_hidden_widget_stays_hidden_and_can_keep_its_space(qtbot):
    host, flow, (first, second, third) = make_flow(qtbot, [(60, 30)] * 3)
    host.resize(120 + flow.spacing(), 100)
    second.hide()
    host.show()
    assert first.y() == third.y()
    assert second.isHidden()

    policy = second.sizePolicy()
    policy.setRetainSizeWhenHidden(True)
    second.setSizePolicy(policy)
    flow.invalidate()  # Qt defers updateGeometry() for explicitly hidden widgets.
    flow.activate()
    assert third.y() > first.y()
    assert second.isHidden()


def test_child_layout_wraps_and_can_move_to_another_layout(qtbot):
    host = QWidget()
    qtbot.addWidget(host)
    outer = FlowLayout(host)
    inner = FlowLayout()
    label = QLabel("A long description that wraps at narrower widths.")
    label.setWordWrap(True)
    inner.addWidget(label)
    outer.addLayout(inner)
    assert outer.heightForWidth(100) > outer.heightForWidth(400)
    assert inner.parent() is outer
    assert outer.itemAt(-1) is None
    assert outer.takeAt(1) is None
    assert outer.takeAt(0) is inner
    assert inner.parent() is None
    assert outer.minimumSize() == QSize(0, 0)


def test_taller_child_uses_its_height_for_width(qtbot):
    host = QWidget()
    qtbot.addWidget(host)
    flow = FlowLayout(host)
    label = QLabel("A long description that wraps at narrower widths.")
    label.setWordWrap(True)
    flow.addWidget(label)
    host.resize(120, 200)
    host.show()
    assert label.height() == label.heightForWidth(label.width())
    assert flow.heightForWidth(host.width()) == label.height()


def test_spacing_tracks_the_theme(qapp, qtbot):
    manager = ThemeManager.install(qapp)
    host, flow, _ = make_flow(qtbot, [(60, 28)], gap=4, padding=2)
    before = flow.spacing()
    manager.set_overrides({"spacing.2": 10, "spacing.4": 25})
    assert flow.spacing() == 25 and flow.spacing() != before
    assert host.layout().contentsMargins().left() == 10


def test_rejects_an_invalid_spacing_step(qapp):
    with pytest.raises(ValueError, match="padding"):
        FlowLayout(padding=-1)
