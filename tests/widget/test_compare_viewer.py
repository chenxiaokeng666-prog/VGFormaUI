import threading

import pytest
from PySide6.QtCore import QPoint, QPointF, Qt
from PySide6.QtGui import QColor, QImage, QWheelEvent
from PySide6.QtWidgets import QApplication

from vgforma_ui import CompareViewer, ViewerItem


def picture(source, _side, _cancel):
    width, height = source
    image = QImage(width, height, QImage.Format.Format_RGB32)
    image.fill(QColor("#4588A8"))
    return image


def make_view(qtbot, decoder=picture, **options):
    view = CompareViewer(decoder=decoder, **options)
    qtbot.addWidget(view)
    view.resize(1000, 640)
    view.show()
    view.activateWindow()
    return view


def load_pair(view, qtbot):
    view.set_items(ViewerItem("Ring", (1600, 1000)), ViewerItem("Ring", (1200, 1800)))
    left, right = view.first_view(), view.second_view()
    qtbot.waitUntil(lambda: left.status() == right.status() == "ready")
    return left, right


def centre(view):
    canvas = view._canvas
    point = canvas.picture_point(QPointF(canvas.width() / 2, canvas.height() / 2))
    return point.x() / view.picture_size().width(), point.y() / view.picture_size().height()


def test_linked_zoom_matches_and_fit_uses_each_pane(qtbot):
    view = make_view(qtbot)
    left, right = load_pair(view, qtbot)
    assert left.zoom() != right.zoom()
    assert left.is_fitted() and right.is_fitted()
    assert left._canvas.accessibleName() == "Reference: Ring"
    assert right._canvas.accessibleName() == "Candidate: Ring"

    view.actual_size()
    assert left.zoom() == right.zoom() == 1.0
    right.set_zoom(2.0)
    qtbot.waitUntil(lambda: left.zoom() == right.zoom() == 2.0)
    view.fit()
    assert left.is_fitted() and right.is_fitted()
    assert left.zoom() != right.zoom()


def test_narrow_metadata_keeps_dimensions_and_full_accessible_description(qtbot):
    view = make_view(qtbot)
    view.resize(650, 450)
    caption = "A long comparison caption with details that may not fit on screen"
    view.set_items(ViewerItem("Reference", (1600, 1000), caption=caption), None)
    pane = view.first_view()
    qtbot.waitUntil(lambda: pane.status() == "ready")
    assert pane._info.text().startswith("1,600 × 1,000 px")
    assert pane._info.text() != pane._info.toolTip()
    assert caption in pane._canvas.accessibleDescription()


def test_mouse_wheel_and_drag_match_normalized_centre(qtbot):
    view = make_view(qtbot)
    left, right = load_pair(view, qtbot)
    left.set_zoom(2.0)
    qtbot.waitUntil(lambda: right.zoom() == 2.0)
    canvas = left._canvas
    point = canvas.rect().center() + QPoint(30, 40)
    wheel = QWheelEvent(QPointF(point), QPointF(canvas.mapToGlobal(point)), QPoint(), QPoint(0, 120),
                        Qt.MouseButton.NoButton, Qt.KeyboardModifier.NoModifier,
                        Qt.ScrollPhase.NoScrollPhase, False)
    QApplication.sendEvent(canvas, wheel)
    qtbot.waitUntil(lambda: right.zoom() == left.zoom() == 2.5)

    before = centre(left)
    qtbot.mousePress(canvas, Qt.MouseButton.LeftButton, pos=point)
    qtbot.mouseMove(canvas, pos=point + QPoint(70, -45))
    qtbot.mouseRelease(canvas, Qt.MouseButton.LeftButton, pos=point + QPoint(70, -45))
    qtbot.waitUntil(lambda: centre(right) == pytest.approx(centre(left)))
    assert centre(left) != pytest.approx(before)


def test_unlink_keyboard_pan_and_link_from_active_pane(qtbot):
    view = make_view(qtbot)
    left, right = load_pair(view, qtbot)
    view.actual_size()
    with qtbot.waitSignal(view.linked_changed, check_params_cb=lambda value: not value):
        view.set_linked(False)
    right.set_zoom(3.0)
    right.setFocus()
    qtbot.waitUntil(lambda: right._canvas.hasFocus())
    before = centre(right)
    qtbot.keyClick(right._canvas, Qt.Key.Key_Right, Qt.KeyboardModifier.ControlModifier)
    qtbot.waitUntil(lambda: centre(right)[0] > before[0])
    assert left.zoom() == 1.0
    assert centre(left) == pytest.approx((0.5, 0.5))

    view.set_linked(True)
    qtbot.waitUntil(lambda: left.zoom() == right.zoom() == 3.0)
    assert centre(left) == pytest.approx(centre(right))


def test_late_decode_inherits_zoom_and_replacement_resets(qtbot):
    release = threading.Event()

    def decode(source, side, cancel):
        if source == (1200, 1800):
            while not release.wait(0.01):
                if cancel.cancelled:
                    return None
        return picture(source, side, cancel)

    view = make_view(qtbot, decode)
    left, right = view.first_view(), view.second_view()
    view.set_items(ViewerItem("Fast", (1600, 1000)), ViewerItem("Slow", (1200, 1800)))
    qtbot.waitUntil(lambda: left.status() == "ready" and right.status() == "loading")
    left.set_zoom(2.0)
    release.set()
    qtbot.waitUntil(lambda: right.status() == "ready" and right.zoom() == 2.0)

    view.set_items(ViewerItem("New", (1800, 1800)), None)
    qtbot.waitUntil(lambda: left.status() == "ready")
    assert left.is_fitted()
    assert right.current_item() is None
    assert not view._actual.isEnabled()


def test_destroying_the_view_cancels_both_pending_decodes(qtbot):
    started = [threading.Event(), threading.Event()]
    stopped = [threading.Event(), threading.Event()]

    def decode(index, _side, cancel):
        started[index].set()
        if cancel.wait(3):
            stopped[index].set()
        return None

    view = make_view(qtbot, decode)
    view.set_items(ViewerItem("Reference", 0), ViewerItem("Candidate", 1))
    qtbot.waitUntil(lambda: all(event.is_set() for event in started))
    view.deleteLater()
    qtbot.waitUntil(lambda: all(event.is_set() for event in stopped))
