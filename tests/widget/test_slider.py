import pytest
from PySide6.QtCore import QPoint, Qt
from PySide6.QtWidgets import QStyleOptionSlider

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
