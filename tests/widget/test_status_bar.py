"""StatusBar and StatusItem: sides, tones, shrinking text and painted tokens."""
import pytest
from PySide6.QtCore import QEvent, QPoint, Qt
from PySide6.QtGui import QHelpEvent
from PySide6.QtWidgets import QApplication, QMainWindow, QToolTip

from vgforma_ui import StatusBar, StatusItem, ThemeManager


def _install(qapp, **fields):
    return ThemeManager.install(qapp, theme={"schema_version": 2, "id": "status", "extends": "mist",
                                             "components": {"status_bar": fields}})


def _bar(qtbot, width=700):
    bar = StatusBar()
    qtbot.addWidget(bar)
    bar.resize(width, 40)
    bar.show()
    qtbot.wait(20)
    return bar


def test_items_sit_on_their_side(qapp, qtbot):
    _install(qapp)
    bar = _bar(qtbot)
    start = bar.add_item("12,480 images")
    end = bar.add_item("Version 1.4", side="end")
    qtbot.waitUntil(lambda: start.isVisible() and end.isVisible())
    qtbot.waitUntil(lambda: end.geometry().right() > bar.width() - 40)
    assert start.geometry().left() < 40


def test_a_message_hides_leading_items_only(qapp, qtbot):
    _install(qapp)
    bar = _bar(qtbot)
    start, end = bar.add_item("12,480 images"), bar.add_item("Version 1.4", side="end")
    qtbot.wait(20)
    bar.showMessage("Folder added")
    assert not start.isVisible() and end.isVisible()
    assert bar._message_rect().right() < end.geometry().left()
    bar.clearMessage()
    assert start.isVisible()


@pytest.mark.parametrize("tone,description", (("neutral", ""), ("info", "Information"), ("success", "Success"),
                                              ("warning", "Warning"), ("danger", "Error"), ("busy", "In progress")))
def test_tone_is_described(qapp, qtbot, tone, description):
    _install(qapp)
    item = StatusItem("AI ready", tone=tone)
    qtbot.addWidget(item)
    assert item.accessibleDescription() == description
    assert item._icon.isNull() is (tone == "neutral")


def test_tone_and_icon_can_change(qapp, qtbot):
    _install(qapp)
    item = StatusItem("Library")
    qtbot.addWidget(item)
    narrow = item.sizeHint().width()
    item.set_icon_name("database")
    assert not item._icon.isNull() and item.sizeHint().width() > narrow
    item.set_icon_name(None)
    assert item._icon.isNull()
    item.set_tone("warning")
    assert not item._icon.isNull()


@pytest.mark.parametrize("kwargs", ({"tone": "purple"}, {"icon": "no-such-icon"}, {"side": "middle"}))
def test_invalid_items_add_nothing(qapp, qtbot, kwargs):
    _install(qapp)
    bar = _bar(qtbot)
    with pytest.raises(ValueError):
        bar.add_item("Broken", **kwargs)
    assert bar.findChildren(StatusItem) == []


def test_invalid_setters_keep_the_old_value(qapp, qtbot):
    _install(qapp)
    item = StatusItem("Library", tone="info")
    qtbot.addWidget(item)
    with pytest.raises(ValueError):
        item.set_tone("purple")
    with pytest.raises(ValueError):
        item.set_icon_name("no-such-icon")
    assert item.tone() == "info" and item.icon_name() is None


def test_reserved_text_holds_the_width(qapp, qtbot):
    _install(qapp)
    item = StatusItem("7 files", reserve="88,888 files")
    qtbot.addWidget(item)
    width = item.sizeHint().width()
    item.setText("1,204 files")
    assert item.sizeHint().width() == width


def test_text_elides_and_only_then_offers_a_tooltip(qapp, qtbot, monkeypatch):
    _install(qapp)
    shown = []
    monkeypatch.setattr(QToolTip, "showText", lambda *args: shown.append(args[1]))
    item = StatusItem("A rather long description of what the library is doing")
    qtbot.addWidget(item)
    item.show()
    item.resize(item.sizeHint())
    QApplication.sendEvent(item, QHelpEvent(QEvent.Type.ToolTip, QPoint(5, 5), QPoint(5, 5)))
    assert not item.is_elided() and shown == []
    item.resize(90, item.height())
    QApplication.sendEvent(item, QHelpEvent(QEvent.Type.ToolTip, QPoint(5, 5), QPoint(5, 5)))
    assert item.is_elided() and shown == [item.text()]


def test_long_text_does_not_force_the_window_wide(qapp, qtbot):
    _install(qapp)
    item = StatusItem("A rather long description of what the library is doing " * 4)
    qtbot.addWidget(item)
    assert item.minimumSizeHint().width() < 120


def test_height_comes_from_tokens_and_follows_the_theme(qapp, qtbot):
    manager = _install(qapp, height=44)
    bar = _bar(qtbot)
    assert bar.minimumHeight() == 44
    manager.load_theme({"schema_version": 2, "id": "taller", "extends": "mist",
                        "components": {"status_bar": {"height": 52}}})
    assert bar.minimumHeight() == 52


def test_background_and_top_border_are_painted_from_tokens(qapp, qtbot):
    _install(qapp, background="#D01234", border="#1234D0", border_width=3)
    bar = _bar(qtbot)
    image = bar.grab().toImage()
    ratio = image.devicePixelRatio()
    assert image.pixelColor(int(300 * ratio), int(1 * ratio)).name().upper() == "#1234D0"
    assert image.pixelColor(int(300 * ratio), int(20 * ratio)).name().upper() == "#D01234"


def test_right_to_left_mirrors_the_sides(qapp, qtbot):
    _install(qapp)
    bar = _bar(qtbot)
    bar.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
    start, end = bar.add_item("12,480 images"), bar.add_item("Version 1.4", side="end")
    qtbot.waitUntil(lambda: start.isVisible() and end.isVisible() and start.x() > end.x())


def test_removed_trailing_widgets_free_the_message_space(qapp, qtbot):
    _install(qapp)
    bar = _bar(qtbot)
    end = bar.add_item("Version 1.4", side="end")
    qtbot.wait(20)
    bar.showMessage("Folder added")
    narrow = bar._message_rect().width()
    bar.removeWidget(end)
    assert bar._message_rect().width() > narrow


def test_works_as_a_main_window_status_bar(qapp, qtbot):
    _install(qapp)
    window = QMainWindow()
    qtbot.addWidget(window)
    bar = StatusBar()
    window.setStatusBar(bar)
    assert window.statusBar() is bar
