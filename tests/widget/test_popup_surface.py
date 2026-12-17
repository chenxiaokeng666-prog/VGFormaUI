"""The shared popup surface: placement, dismissal, focus return and tokens."""
import pytest
from PySide6.QtCore import QPoint, QRect, QSize, Qt
from PySide6.QtWidgets import QLabel, QLineEdit, QPushButton, QVBoxLayout, QWidget

from vgforma_ui import ThemeManager
from vgforma_ui.components._popup import PopupSurface, place_popup

WORK = QRect(0, 0, 1000, 800)


@pytest.mark.parametrize("anchor,rtl,expected", (
    (QRect(100, 100, 120, 30), False, QPoint(100, 134)),   # below, left edges aligned
    (QRect(400, 100, 120, 30), True, QPoint(320, 134)),    # right-to-left: right edges aligned
    (QRect(100, 700, 120, 30), False, QPoint(100, 546)),   # no room below: above
    (QRect(950, 100, 40, 30), False, QPoint(800, 134)),    # clamped to the right edge
    (QRect(10, 100, 40, 30), True, QPoint(0, 134)),        # clamped to the left edge
))
def test_placement(anchor, rtl, expected):
    assert place_popup(anchor, QSize(200, 150), WORK, 4, rtl) == expected


def test_placement_respects_a_work_area_that_does_not_start_at_zero():
    work = QRect(-1920, 40, 1920, 1000)
    point = place_popup(QRect(-1915, 45, 30, 20), QSize(300, 1000), work, 4, True)
    assert point == QPoint(-1920, 40)


@pytest.fixture
def scene(qapp, qtbot):
    ThemeManager.install(qapp, preset="mist", mode="light")
    window = QWidget()
    layout = QVBoxLayout(window)
    field, anchor = QLineEdit(), QPushButton("Open")
    layout.addWidget(field)
    layout.addWidget(anchor)
    qtbot.addWidget(window)
    window.show()
    window.activateWindow()
    qtbot.waitUntil(window.isActiveWindow)
    popup = PopupSurface(window)
    popup.content_layout().addWidget(QLabel("Content"))
    return window, field, anchor, popup


def test_escape_closes_and_returns_focus(scene, qtbot):
    _, field, anchor, popup = scene
    field.setFocus()
    qtbot.waitUntil(field.hasFocus)
    popup.open_for(anchor)
    assert popup.isVisible()
    with qtbot.waitSignal(popup.closed):
        qtbot.keyClick(popup, Qt.Key.Key_Escape)
    assert not popup.isVisible()
    qtbot.waitUntil(field.hasFocus)


def test_closing_is_safe_when_the_focused_widget_was_deleted(scene, qtbot, qapp):
    window, _, anchor, popup = scene
    temporary = QLineEdit(window)
    window.layout().addWidget(temporary)
    temporary.show()
    temporary.setFocus()
    qtbot.waitUntil(temporary.hasFocus)
    popup.open_for(anchor)
    temporary.deleteLater()
    qtbot.wait(20)
    with qtbot.waitSignal(popup.closed):
        popup.close()


def test_open_at_a_point(scene):
    window, _, _, popup = scene
    point = window.mapToGlobal(QPoint(40, 50))
    popup.open_at(point, window)
    margin = ThemeManager.instance().snapshot.control("popup").metric("shadow_size")
    assert popup.isVisible()
    assert popup.width() > 2 * margin and popup.height() > 2 * margin
    popup.close()


def test_tokens_drive_the_surface(scene):
    _, _, anchor, popup = scene
    manager = ThemeManager.instance()
    popup.open_for(anchor)
    manager.load_theme({"schema_version": 2, "id": "popups", "extends": "mist", "components": {
        "popup": {"background": "#D01234", "shadow_size": 20, "padding": 9, "border_width": 0},
    }})
    assert popup.content_layout().contentsMargins().left() == 29
    assert popup.size() == popup.sizeHint()
    popup.resize(260, 200)
    image = popup.grab().toImage()
    ratio = image.devicePixelRatio()
    assert image.pixelColor(int(130 * ratio), int(30 * ratio)).name().upper() == "#D01234"
    popup.close()


@pytest.mark.parametrize("mode,alpha", (("light", 0x24), ("dark", 0x50)))
def test_shadow_default_depends_on_mode(qapp, mode, alpha):
    theme = ThemeManager.install(qapp, mode=mode).snapshot
    assert theme.control("popup").color("shadow") == f"#000000{alpha:02x}"
