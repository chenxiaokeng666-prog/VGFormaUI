import pytest
from PySide6.QtCore import QAbstractAnimation, QPoint, Qt
from PySide6.QtGui import QAccessible

from vgforma_ui import Switch, ThemeManager


def test_label_required(qapp):
    with pytest.raises(ValueError):
        Switch("  ")


@pytest.mark.parametrize("mode", ["light", "dark"])
@pytest.mark.parametrize("preset", ["minimal", "enterprise"])
def test_native_switch(qapp, qtbot, mode, preset):
    theme = ThemeManager.install(qapp, mode=mode, preset=preset)
    theme.set_reduced_motion(True)
    widget = Switch("Enable previews")
    qtbot.addWidget(widget)
    widget.show()
    label = QAccessible.queryAccessibleInterface(widget)
    assert label.text(QAccessible.Text.Name) == widget.text()
    size = widget.sizeHint()
    seen = []
    widget.toggled.connect(seen.append)
    before = widget.grab().toImage()
    qtbot.mouseClick(widget, Qt.MouseButton.LeftButton, pos=QPoint(widget.width() - 5, widget.height() // 2))
    assert widget.isChecked() and label.state().checked
    assert widget.grab().toImage() != before
    widget.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
    widget.grab()
    qtbot.keyClick(widget, Qt.Key.Key_Space)
    widget.setEnabled(False)
    widget.click()
    assert seen == [True, False]
    assert widget.sizeHint() == size
    assert widget._slide.state() == QAbstractAnimation.State.Stopped


def test_reverse_reduce_and_hide(qapp, qtbot):
    theme = ThemeManager.install(qapp, mode="light")
    widget = Switch("Sync")
    qtbot.addWidget(widget)
    widget.show()
    widget.click()
    widget._slide.setCurrentTime(theme.snapshot.motion() // 2)
    position = widget._position
    assert 0 < position < 1
    widget.click()
    assert widget._position == position
    theme.set_reduced_motion(True)
    assert widget._position == 0 and widget._slide.state() == QAbstractAnimation.State.Stopped
    theme.set_reduced_motion(False)
    widget.click()
    widget.hide()
    assert widget._position == 1 and widget._slide.state() == QAbstractAnimation.State.Stopped
