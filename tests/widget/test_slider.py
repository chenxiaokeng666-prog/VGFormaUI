import pytest
from PySide6.QtCore import QPoint, Qt
from PySide6.QtWidgets import QStyleOptionSlider, QWidget

from vgforma_ui import Slider, ThemeManager


@pytest.mark.parametrize("tracking", [True, False])
def test_drag_commits_once(qapp, qtbot, tracking):
    ThemeManager.install(qapp)
    slider = Slider("Zoom", value=25, show_tooltip=False)
    qtbot.addWidget(slider)
    slider.resize(400, 50)
    slider.setTracking(tracking)
    slider.show()
    opt = QStyleOptionSlider()
    slider.initStyleOption(opt)
    start = slider._handle(opt).center()
    end = start + QPoint(130, 0)
    seen = []
    slider.value_committed.connect(seen.append)
    qtbot.mousePress(slider, Qt.MouseButton.LeftButton, pos=start)
    qtbot.mouseMove(slider, end)
    assert slider.sliderPosition() > 25 and not seen
    qtbot.mouseRelease(slider, Qt.MouseButton.LeftButton, pos=end)
    assert seen == [slider.value()] and slider.value() > 25


@pytest.mark.parametrize("mode", ["light", "dark"])
@pytest.mark.parametrize("orientation", [Qt.Orientation.Horizontal, Qt.Orientation.Vertical])
def test_keyboard_and_render(qapp, qtbot, mode, orientation):
    ThemeManager.install(qapp, mode=mode)
    slider = Slider("Match threshold", orientation=orientation, suffix="%", show_tooltip=False)
    qtbot.addWidget(slider)
    slider.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
    slider.setTickPosition(Slider.TickPosition.TicksBothSides)
    slider.show()
    assert slider.accessibleName() == "Match threshold"
    seen = []
    slider.value_committed.connect(seen.append)
    slider.setValue(45)
    assert not seen
    qtbot.keyClick(slider, Qt.Key.Key_End)
    qtbot.keyClick(slider, Qt.Key.Key_End)
    qtbot.keyClick(slider, Qt.Key.Key_Home)
    assert seen == [100, 0]
    slider.setRange(-1_000_000_000, 1_000_000_000)
    slider.grab()
    slider.setRange(1, 1)
    slider.setEnabled(False)
    slider.grab()
    assert seen == [100, 0]


def test_invalid_slider(qapp):
    with pytest.raises(ValueError):
        Slider("")
    with pytest.raises(ValueError):
        Slider("Zoom", minimum=5, maximum=0)


# ---- the handle sits in the middle of the widget, for painting and for the mouse (4.46) ----

_TICKS = ["NoTicks", "TicksAbove", "TicksBelow", "TicksBothSides"]
_H, _V = Qt.Orientation.Horizontal, Qt.Orientation.Vertical


@pytest.fixture
def placed(qapp, qtbot):
    ThemeManager.install(qapp, preset="mist", mode="light")

    hosts = []  # qtbot holds widgets weakly

    def make(orientation=_H, across=48, ticks="NoTicks"):
        host = QWidget()
        qtbot.addWidget(host)
        hosts.append(host)
        host.resize(400, 400)
        slider = Slider("Zoom", host, value=50, orientation=orientation, show_tooltip=False)
        slider.setTickPosition(getattr(Slider.TickPosition, ticks))
        slider.setGeometry(20, 20, *((240, across) if orientation == _H else (across, 240)))
        host.show()
        return slider

    return make


def _handle_rect(slider):
    opt = QStyleOptionSlider()
    slider.initStyleOption(opt)
    return slider._handle(opt)


@pytest.mark.parametrize("ticks", _TICKS)
@pytest.mark.parametrize("across", [32, 48, 64])
@pytest.mark.parametrize("orientation", [_H, _V], ids=["horizontal", "vertical"])
def test_handle_is_centred(placed, orientation, across, ticks):
    handle = _handle_rect(placed(orientation, across, ticks))
    centre = handle.center().y() if orientation == _H else handle.center().x()
    assert abs(centre - (across - 1) / 2) <= 1.5


@pytest.mark.parametrize("ticks", _TICKS)
def test_the_tick_setting_is_still_the_callers(placed, ticks):
    slider = placed(ticks=ticks)
    _handle_rect(slider)
    assert slider.tickPosition() == getattr(Slider.TickPosition, ticks)


@pytest.mark.parametrize("orientation", [_H, _V], ids=["horizontal", "vertical"])
def test_the_thumb_is_grabbed_where_it_is_drawn(placed, qtbot, orientation):
    slider = placed(orientation, across=64)
    middle = slider.rect().center()
    qtbot.mousePress(slider, Qt.MouseButton.LeftButton, pos=middle)
    assert slider.isSliderDown()
    qtbot.mouseRelease(slider, Qt.MouseButton.LeftButton, pos=middle)


@pytest.mark.parametrize("orientation", [_H, _V], ids=["horizontal", "vertical"])
def test_nothing_is_grabbed_where_the_thumb_used_to_be(placed, qtbot, orientation):
    slider = placed(orientation, across=64)
    old = QPoint(slider.width() // 2, 3) if orientation == _H else QPoint(3, slider.height() // 2)
    qtbot.mousePress(slider, Qt.MouseButton.LeftButton, pos=old)
    assert not slider.isSliderDown()
    qtbot.mouseRelease(slider, Qt.MouseButton.LeftButton, pos=old)


@pytest.mark.parametrize("ticks", _TICKS)
def test_the_style_is_always_asked_for_a_centred_groove(placed, ticks):
    # Styles disagree about where an unticked groove goes: Windows 11 pins it to the top, the offscreen style centres
    # it. Both centre it for TicksBothSides, so this holds on any platform where the geometry tests above might not.
    opt = QStyleOptionSlider()
    placed(ticks=ticks).initStyleOption(opt)
    assert opt.tickPosition == Slider.TickPosition.TicksBothSides


def test_mouse_click_does_not_draw_focus_border_while_tab_focus_does(placed, qtbot, qapp):
    from vgforma_ui.components._base import has_focus_visible

    slider = placed()
    bg = slider.grab().toImage().pixelColor(slider.width() // 2, 2)
    qtbot.mouseClick(slider, Qt.MouseButton.LeftButton, pos=slider.rect().center())
    qapp.processEvents()
    assert slider.hasFocus()
    assert not has_focus_visible(slider)
    assert slider.grab().toImage().pixelColor(slider.width() // 2, 2) == bg

    slider.clearFocus()
    slider.setFocus(Qt.FocusReason.TabFocusReason)
    qapp.processEvents()
    assert has_focus_visible(slider)
    assert slider.grab().toImage().pixelColor(slider.width() // 2, 2) != bg
