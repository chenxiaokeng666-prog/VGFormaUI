"""LinkButton: activation, safe URL handling, painted states and StatusBar.add_link."""
import pytest
from PySide6.QtCore import QEvent, Qt, QUrl
from PySide6.QtGui import QDesktopServices, QKeyEvent
from PySide6.QtWidgets import QApplication

from vgforma_ui import ACCENTS, PRESETS, LinkButton, StatusBar, ThemeManager
from vgforma_ui.theme.colors import contrast_ratio


def _install(qapp, **fields):
    return ThemeManager.install(qapp, theme={"schema_version": 2, "id": "links", "extends": "mist",
                                             "components": {"link_button": fields}})


def _link(qtbot, text="View skipped files", **kwargs):
    link = LinkButton(text, **kwargs)
    qtbot.addWidget(link)
    link.resize(link.sizeHint())
    link.show()
    qtbot.wait(20)
    return link


@pytest.fixture
def opened(monkeypatch):
    urls = []
    monkeypatch.setattr(QDesktopServices, "openUrl", lambda url: urls.append(url.toString()) or True)
    return urls


def test_mouse_space_and_enter_activate_once_each(qapp, qtbot):
    _install(qapp)
    link = _link(qtbot)
    clicks = []
    link.clicked.connect(lambda: clicks.append(1))
    qtbot.mouseClick(link, Qt.MouseButton.LeftButton)
    qtbot.keyClick(link, Qt.Key.Key_Space)
    qtbot.keyClick(link, Qt.Key.Key_Return)
    qtbot.keyClick(link, Qt.Key.Key_Enter)
    assert len(clicks) == 4


def test_auto_repeated_enter_does_not_activate(qapp, qtbot):
    _install(qapp)
    link = _link(qtbot)
    clicks = []
    link.clicked.connect(lambda: clicks.append(1))
    event = QKeyEvent(QEvent.Type.KeyPress, Qt.Key.Key_Return, Qt.KeyboardModifier.NoModifier, "\r", True)
    QApplication.sendEvent(link, event)
    assert clicks == []


def test_disabled_link_does_nothing(qapp, qtbot, opened):
    _install(qapp)
    link = _link(qtbot, url="https://example.com/help")
    link.setEnabled(False)
    qtbot.mouseClick(link, Qt.MouseButton.LeftButton)
    qtbot.keyClick(link, Qt.Key.Key_Return)
    assert opened == []


def test_hand_cursor_only_while_enabled(qapp, qtbot):
    _install(qapp)
    link = _link(qtbot)
    assert link.cursor().shape() == Qt.CursorShape.PointingHandCursor
    link.setEnabled(False)
    assert link.cursor().shape() == Qt.CursorShape.ArrowCursor


@pytest.mark.parametrize("url", ("https://example.com/help", "http://localhost:8080", "mailto:help@example.com"))
def test_opens_allowed_urls(qapp, qtbot, opened, url):
    _install(qapp)
    link = _link(qtbot, url=url)
    qtbot.mouseClick(link, Qt.MouseButton.LeftButton)
    assert opened == [url]
    assert link.accessibleDescription()


def test_without_a_url_nothing_is_opened(qapp, qtbot, opened):
    _install(qapp)
    link = _link(qtbot)
    qtbot.mouseClick(link, Qt.MouseButton.LeftButton)
    assert opened == [] and link.url() is None


@pytest.mark.parametrize("url", ("file:///C:/Windows/System32/calc.exe", "javascript:alert(1)", "ms-settings:display",
                                 "C:/Windows/System32/calc.exe", "example.com", "https://", "mailto:", ""))
def test_other_urls_are_rejected(qapp, qtbot, url):
    _install(qapp)
    with pytest.raises(ValueError):
        LinkButton("Unsafe", url=url)
    link = _link(qtbot, url="https://example.com")
    with pytest.raises(ValueError):
        link.set_url(url)
    assert link.url() == QUrl("https://example.com")


@pytest.mark.parametrize("kwargs", ({"size": "xl"}, {"underline": "never"}, {"icon": "no-such-icon"}))
def test_invalid_options_raise(qapp, kwargs):
    _install(qapp)
    with pytest.raises(ValueError):
        LinkButton("Link", **kwargs)


def test_text_is_required(qapp):
    _install(qapp)
    with pytest.raises(ValueError):
        LinkButton("  ")


def test_is_never_a_dialog_default(qapp, qtbot):
    _install(qapp)
    assert not _link(qtbot).autoDefault()


@pytest.mark.parametrize("size,height", (("sm", 24), ("md", 36), ("lg", 48)))
def test_heights_come_from_tokens(qapp, qtbot, size, height):
    _install(qapp, height_sm=24, height_md=36, height_lg=48)
    assert _link(qtbot, size=size).sizeHint().height() == height


def test_icon_adds_width(qapp, qtbot):
    _install(qapp)
    link = _link(qtbot)
    plain = link.sizeHint().width()
    link.set_icon_name("external-link")
    assert link.sizeHint().width() > plain


def test_narrow_link_elides(qapp, qtbot):
    _install(qapp)
    link = _link(qtbot, "Open the complete list of files that were skipped")
    assert not link.is_elided()
    link.resize(90, link.height())
    assert link.is_elided()


def test_always_underlined_link_paints_more_ink_at_the_same_size(qapp, qtbot):
    _install(qapp, foreground="#FF0000", focus_width=0)
    link = _link(qtbot)
    link.clearFocus()
    link.hasFocus = lambda: False
    link.underMouse = lambda: False

    def red_pixels():
        image = link.grab().toImage()
        return sum(
            1 for x in range(image.width()) for y in range(image.height())
            if image.pixelColor(x, y).red() > 200 and image.pixelColor(x, y).green() < 120
        )

    plain, size = red_pixels(), link.sizeHint()
    link.set_underline("always")
    assert red_pixels() > plain > 0
    assert link.sizeHint() == size


@pytest.mark.parametrize("preset", PRESETS)
@pytest.mark.parametrize("mode", ("light", "dark"))
def test_link_colours_are_readable(qapp, preset, mode):
    manager = ThemeManager.install(qapp, preset=preset, mode=mode)
    for accent in (None, *ACCENTS):
        manager.set_accent(accent)
        theme = manager.snapshot
        for state in ("foreground", "hover", "pressed"):
            for background in ("canvas", "surface"):
                ratio = contrast_ratio(theme.control("link_button").color(state), theme.color(background))
                assert ratio >= 4.5, (accent, state, background, ratio)


@pytest.mark.parametrize("side", ("start", "end"))
def test_status_bar_link(qapp, qtbot, side):
    _install(qapp)
    bar = StatusBar()
    qtbot.addWidget(bar)
    bar.resize(600, 40)
    bar.show()
    link = bar.add_link("3 files skipped", side=side, icon="warning")
    qtbot.waitUntil(link.isVisible)
    assert link.control_size() == "sm" and link.parent() is bar
    bar.showMessage("Folder added")
    assert link.isVisible() is (side == "end")


def test_status_bar_link_with_a_bad_side_adds_nothing(qapp, qtbot):
    _install(qapp)
    bar = StatusBar()
    qtbot.addWidget(bar)
    with pytest.raises(ValueError):
        bar.add_link("Broken", side="middle")
    assert bar.findChildren(LinkButton) == []
