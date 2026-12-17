"""TitleBar behaviour that does not need a real Windows frame. See tools/titlebar_check.py for the rest."""
import pytest
from PySide6.QtCore import QPoint, Qt
from PySide6.QtGui import QIcon, QPixmap
from PySide6.QtWidgets import QMainWindow, QMenuBar, QPushButton, QWidget

from vgforma_ui import ThemeManager, TitleBar
from vgforma_ui.components import _window_frame


@pytest.fixture
def custom(monkeypatch):
    """Lay the bar out as on Windows, without touching a native window."""
    monkeypatch.setattr(_window_frame, "supported", lambda: True)
    monkeypatch.setattr(_window_frame, "attach", lambda hwnd, caption: (lambda: None))


def _install(qapp, **fields):
    return ThemeManager.install(qapp, theme={"schema_version": 2, "id": "titles", "extends": "mist",
                                             "components": {"title_bar": fields}})


def _window(qtbot, *, icon=False):
    window = QMainWindow()
    qtbot.addWidget(window)
    window.setWindowTitle("Designs")
    if icon:
        pixmap = QPixmap(16, 16)
        pixmap.fill(Qt.GlobalColor.red)
        window.setWindowIcon(QIcon(pixmap))
    window.resize(760, 400)
    return window


def _show(window, qtbot):
    window.show()
    qtbot.wait(40)


def test_requires_a_main_window(qapp, qtbot):
    _install(qapp)
    widget = QWidget()
    qtbot.addWidget(widget)
    with pytest.raises(TypeError):
        TitleBar(widget)


def test_refuses_to_replace_a_menu_bar(qapp, qtbot):
    _install(qapp)
    window = _window(qtbot)
    menu = QMenuBar()
    window.setMenuBar(menu)
    with pytest.raises(RuntimeError):
        TitleBar(window)
    assert window.menuBar() is menu


def test_installs_as_the_menu_widget(qapp, qtbot, custom):
    _install(qapp)
    window = _window(qtbot)
    bar = TitleBar(window)
    assert window.menuWidget() is bar and bar.is_custom_frame()


@pytest.mark.parametrize("custom_option", (False, True))
def test_fallback_without_controls_takes_no_space(qapp, qtbot, custom_option):
    _install(qapp)
    window = _window(qtbot)
    bar = TitleBar(window, custom=custom_option)  # offscreen is never supported
    _show(window, qtbot)
    assert not bar.is_custom_frame() and not bar.isVisible()


def test_fallback_shows_app_controls_and_no_caption_buttons(qapp, qtbot):
    _install(qapp)
    window = _window(qtbot)
    bar = TitleBar(window, custom=False)
    search = QPushButton("Search")
    bar.add_widget(search)
    _show(window, qtbot)
    assert search.isVisible() and not bar._close.isVisible() and not bar._title_slot.isVisible()


def test_custom_false_wins_over_support(qapp, qtbot, custom):
    _install(qapp)
    assert not TitleBar(_window(qtbot), custom=False).is_custom_frame()


def test_unknown_side(qapp, qtbot):
    _install(qapp)
    bar = TitleBar(_window(qtbot))
    with pytest.raises(ValueError):
        bar.add_widget(QPushButton(), side="middle")


def test_title_follows_the_window(qapp, qtbot, custom):
    _install(qapp)
    window = _window(qtbot)
    bar = TitleBar(window)
    _show(window, qtbot)
    narrow = bar._title_slot.sizeHint().width()
    window.setWindowTitle("Designs and collections")
    assert bar._title_slot.sizeHint().width() > narrow
    window.setWindowTitle("")
    assert not bar._title_slot.isVisible()


def test_icon_slot_follows_the_window_icon(qapp, qtbot, custom):
    _install(qapp)
    plain = TitleBar(_window(qtbot))
    window = _window(qtbot, icon=True)
    bar = TitleBar(window)
    _show(window, qtbot)
    assert bar._icon_slot.isVisible() and plain._icon_slot.isHidden()


def test_close_button_closes_the_window(qapp, qtbot, custom):
    _install(qapp)
    window = _window(qtbot)
    bar = TitleBar(window)
    _show(window, qtbot)
    qtbot.mouseClick(bar._close, Qt.MouseButton.LeftButton)
    assert not window.isVisible()


def test_maximize_button_toggles_and_renames(qapp, qtbot, custom):
    _install(qapp)
    window = _window(qtbot)
    bar = TitleBar(window)
    _show(window, qtbot)
    assert bar._maximize.accessibleName() == "Maximise"
    bar._maximize.click()
    qtbot.waitUntil(lambda: window.isMaximized() and bar._maximize.accessibleName() == "Restore")
    bar._maximize.click()
    qtbot.waitUntil(lambda: not window.isMaximized() and bar._maximize.accessibleName() == "Maximise")


def test_fixed_size_window_has_no_maximize_button(qapp, qtbot, custom):
    _install(qapp)
    window = _window(qtbot)
    window.setFixedSize(500, 300)
    bar = TitleBar(window)
    _show(window, qtbot)
    assert not bar._maximize.isVisible() and bar._close.isVisible()


def test_window_hints_choose_the_buttons(qapp, qtbot, custom):
    _install(qapp)
    window = _window(qtbot)
    hints = Qt.WindowType.CustomizeWindowHint | Qt.WindowType.WindowCloseButtonHint
    window.setWindowFlags(Qt.WindowType.Window | hints)
    bar = TitleBar(window)
    _show(window, qtbot)
    assert bar._close.isVisible() and not bar._minimize.isVisible() and not bar._maximize.isVisible()


def test_hidden_in_full_screen(qapp, qtbot, custom):
    _install(qapp)
    window = _window(qtbot)
    bar = TitleBar(window)
    _show(window, qtbot)
    window.showFullScreen()
    qtbot.waitUntil(lambda: not bar.isVisible())
    window.showNormal()
    qtbot.waitUntil(bar.isVisible)


def test_caption_buttons_do_not_take_focus(qapp, qtbot, custom):
    _install(qapp)
    bar = TitleBar(_window(qtbot))
    for button in (bar._minimize, bar._maximize, bar._close):
        assert button.focusPolicy() == Qt.FocusPolicy.NoFocus


def test_hit_regions(qapp, qtbot, custom):
    _install(qapp)
    window = _window(qtbot, icon=True)
    bar = TitleBar(window)
    search = QPushButton("Search")
    bar.add_widget(search, side="end")
    _show(window, qtbot)

    def at(widget):
        return bar.hit_region(widget.mapTo(window, widget.rect().center()))

    assert at(bar._icon_slot) == "icon"
    assert at(bar._title_slot) == "caption"
    assert at(search) == "client"
    assert at(bar._minimize) == "client"
    assert at(bar._maximize) == "maximize"
    assert at(bar._close) == "client"
    assert bar.hit_region(QPoint(380, 300)) == "client"
    empty = QPoint((bar._title_slot.geometry().right() + search.mapTo(bar, QPoint()).x()) // 2, 10)
    assert bar.hit_region(empty) == "caption"


def test_narrow_window_shrinks_the_title_before_the_buttons(qapp, qtbot, custom):
    _install(qapp)
    window = _window(qtbot)
    window.setWindowTitle("A very long window title that cannot possibly fit in a narrow window")
    bar = TitleBar(window)
    _show(window, qtbot)
    window.resize(300, 300)
    qtbot.wait(40)
    assert bar._close.geometry().right() < bar.width()
    assert bar._title_slot.width() < bar._title_slot.sizeHint().width()


def test_tokens_and_theme_changes(qapp, qtbot, custom):
    manager = _install(qapp, height=52, background="#D01234", border_width=0)
    window = _window(qtbot)
    window.setWindowTitle("")
    bar = TitleBar(window)
    _show(window, qtbot)
    assert bar.height() == 52
    image = bar.grab().toImage()
    ratio = image.devicePixelRatio()
    assert image.pixelColor(int(300 * ratio), int(26 * ratio)).name().upper() == "#D01234"
    manager.load_theme({"schema_version": 2, "id": "slim", "extends": "mist",
                        "components": {"title_bar": {"height": 40}}})
    assert bar.height() == 40


def test_maximize_hover_from_the_frame(qapp, qtbot, custom):
    _install(qapp, hover="#12D034")
    window = _window(qtbot)
    bar = TitleBar(window)
    _show(window, qtbot)
    bar.set_maximize_state(hovered=True, pressed=False)
    image = bar._maximize.grab().toImage()
    ratio = image.devicePixelRatio()
    assert image.pixelColor(int(3 * ratio), int(3 * ratio)).name().upper() == "#12D034"
