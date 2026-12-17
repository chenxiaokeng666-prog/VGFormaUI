"""InfoBar, Toast and Toaster."""
import pytest
from PySide6.QtCore import QEvent, QPointF, Qt
from PySide6.QtGui import QAccessible, QEnterEvent
from PySide6.QtWidgets import QApplication, QVBoxLayout, QWidget

from vgforma_ui import PRESETS, Button, InfoBar, ThemeManager, Toaster
from vgforma_ui.theme.colors import to_qcolor
from vgforma_ui.theme.manager import current_theme

TONES = ("info", "success", "warning", "danger")


@pytest.fixture
def theme(qapp):
    manager = ThemeManager.install(qapp, preset="mist", mode="light")
    manager.set_reduced_motion(True)
    return manager


@pytest.fixture
def bar(theme, qtbot):
    widget = InfoBar("Folder is offline", message="Reconnect the drive to keep indexing.", tone="warning",
                     action="Try again")
    qtbot.addWidget(widget)
    widget.show()
    return widget


@pytest.fixture
def host(theme, qtbot):
    widget = QWidget()
    qtbot.addWidget(widget)
    widget.resize(900, 600)
    widget.show()
    return widget


# ---- InfoBar ----

def test_infobar_dismiss_hides_and_emits_once(bar):
    seen = []
    bar.dismissed.connect(lambda: seen.append(1))
    bar.dismiss()
    bar.dismiss()
    assert not bar.isVisible() and seen == [1]


def test_infobar_can_return_after_dismissal(bar):
    bar.dismiss()
    bar.show()
    assert bar.isVisible()


def test_infobar_close_button_dismisses(bar):
    bar._close.click()
    assert not bar.isVisible()


def test_infobar_action_emits_and_stays(bar):
    seen = []
    bar.action_triggered.connect(lambda: seen.append(1))
    bar._action.click()
    assert seen == [1] and bar.isVisible()


def test_infobar_escape_only_when_closable(bar, qtbot):
    bar.set_closable(False)
    qtbot.keyClick(bar._action, Qt.Key.Key_Escape)
    assert bar.isVisible()
    bar.set_closable(True)
    qtbot.keyClick(bar._action, Qt.Key.Key_Escape)
    assert not bar.isVisible()


def test_infobar_optional_parts(bar):
    bar.set_message("")
    bar.set_action("")
    assert not bar._message.isVisible() and not bar._action.isVisible()
    bar.set_message("Back soon.")
    bar.set_action("Retry")
    assert bar._message.isVisible() and bar._action.isVisible() and bar.action() == "Retry"


@pytest.mark.parametrize(("tone", "icon"), [("info", "info"), ("success", "success"), ("warning", "warning"),
                                            ("danger", "error")])
def test_each_tone_has_its_own_icon(bar, tone, icon):
    bar.set_tone(tone)
    assert bar._icon.name == icon


def test_invalid_arguments(theme):
    with pytest.raises(ValueError):
        InfoBar("  ")
    with pytest.raises(ValueError):
        InfoBar("Saved", tone="purple")


def test_spoken_text_carries_tone_title_and_message(bar):
    assert bar.accessibleName() == "Warning. Folder is offline. Reconnect the drive to keep indexing"
    bar.set_tone("danger")
    bar.set_message("")
    assert bar.accessibleName() == "Error. Folder is offline"


@pytest.mark.parametrize(("tone", "politeness"), [
    ("danger", QAccessible.AnnouncementPoliteness.Assertive),
    ("warning", QAccessible.AnnouncementPoliteness.Polite),
    ("success", QAccessible.AnnouncementPoliteness.Polite),
])
def test_only_errors_interrupt_a_screen_reader(bar, tone, politeness):
    bar.set_tone(tone)
    assert bar._announcement().politeness() == politeness


def test_focus_returns_when_a_focused_infobar_is_dismissed(theme, qtbot):
    window = QWidget()
    qtbot.addWidget(window)
    layout = QVBoxLayout(window)
    outside = Button("Outside")
    bar = InfoBar("Trial ends in 3 days")
    layout.addWidget(outside)
    layout.addWidget(bar)
    window.show()
    window.activateWindow()
    qtbot.waitUntil(window.isActiveWindow)
    outside.setFocus()
    bar._close.setFocus()
    assert QApplication.focusWidget() is bar._close
    bar.dismiss()
    assert QApplication.focusWidget() is outside


@pytest.mark.parametrize("mode", ["light", "dark"])
@pytest.mark.parametrize("preset", PRESETS)
def test_contrast_in_every_preset(qapp, preset, mode):
    ThemeManager.install(qapp, preset=preset, mode=mode)

    def over(top, bottom, percent=100):
        a, b = to_qcolor(top), bottom
        k = a.alphaF() * percent / 100
        return tuple(k * x + (1 - k) * y for x, y in zip((a.redF(), a.greenF(), a.blueF()), b, strict=True))

    def luminance(rgb):
        lin = [c / 12.92 if c <= .03928 else ((c + .055) / 1.055) ** 2.4 for c in rgb]
        return .2126 * lin[0] + .7152 * lin[1] + .0722 * lin[2]

    def contrast(a, b):
        high, low = sorted((luminance(a), luminance(b)), reverse=True)
        return (high + .05) / (low + .05)

    snapshot = current_theme()
    canvas = over(snapshot.color("canvas"), (1, 1, 1))
    for kind in ("info_bar", "toast"):
        t = snapshot.control(kind)
        base = over(t.color("background"), canvas)
        for tone in TONES:
            fill = over(t.color(tone), base, t.metric("tint_opacity")) if kind == "info_bar" else base
            for role in ("text", "muted_text"):
                ratio = contrast(over(snapshot.color(role), fill), fill)
                assert ratio >= 4.5, f"{kind} {tone} {role}: {ratio:.2f}"
            ratio = contrast(over(t.color(tone), fill), fill)
            assert ratio >= 3, f"{kind} {tone} icon: {ratio:.2f}"


# ---- Toasts ----

def test_toast_appears_inside_its_host(host):
    toast = Toaster(host).show_toast("Backup finished", tone="success")
    assert toast.isVisible() and toast.parent() is host and not toast.isWindow()


def test_toast_does_not_take_focus(host, qtbot):
    field = Button("Working here", host)
    field.show()
    host.activateWindow()
    qtbot.waitUntil(host.isActiveWindow)
    field.setFocus()
    Toaster(host).show_toast("Backup failed", tone="danger", action="Retry")
    assert QApplication.focusWidget() is field


@pytest.mark.parametrize(("kwargs", "expected"), [
    ({}, 5000), ({"tone": "warning"}, 5000), ({"tone": "danger"}, 0), ({"action": "Undo"}, 0),
    ({"action": "Undo", "duration_ms": 8000}, 8000), ({"tone": "danger", "duration_ms": 1200}, 1200),
])
def test_which_toasts_dismiss_themselves(host, kwargs, expected):
    assert Toaster(host).show_toast("Done", **kwargs).duration_ms() == expected


def test_toast_dismisses_itself(host, qtbot):
    toaster = Toaster(host, duration_ms=60)
    toast = toaster.show_toast("Saved")
    with qtbot.waitSignal(toast.dismissed, timeout=2000):
        pass
    assert toaster.visible_toasts() == ()


def test_hover_pauses_the_countdown(host, qtbot):
    toast = Toaster(host, duration_ms=120).show_toast("Saved")
    point = QPointF(5, 5)
    QApplication.sendEvent(toast, QEnterEvent(point, point, point))
    assert not toast.is_counting_down()
    qtbot.wait(300)
    assert toast.isVisible()
    QApplication.sendEvent(toast, QEvent(QEvent.Type.Leave))
    assert toast.is_counting_down()
    qtbot.waitUntil(lambda: not toast.isVisible(), timeout=2000)


def test_focus_inside_pauses_the_countdown(host, qtbot):
    host.activateWindow()
    qtbot.waitUntil(host.isActiveWindow)
    toast = Toaster(host, duration_ms=5000).show_toast("Saved")
    toast._close.setFocus()
    assert not toast.is_counting_down()
    toast._close.clearFocus()
    assert toast.is_counting_down()


def test_hiding_the_host_pauses_the_countdown(host):
    toast = Toaster(host).show_toast("Saved")
    host.hide()
    assert not toast.is_counting_down()
    host.show()
    assert toast.is_counting_down()


def test_extra_toasts_wait_and_are_promoted_in_order(host):
    toaster = Toaster(host, max_visible=2)
    first, second, third, fourth = (toaster.show_toast(f"Toast {n}") for n in range(4))
    assert toaster.visible_toasts() == (first, second) and toaster.waiting_count() == 2
    assert not third.isVisible() and not third.is_counting_down()
    first.dismiss()
    assert toaster.visible_toasts() == (second, third) and toaster.waiting_count() == 1
    fourth.dismiss()
    assert toaster.waiting_count() == 0


def test_clear_removes_shown_and_waiting(host):
    toaster = Toaster(host, max_visible=1)
    for n in range(4):
        toaster.show_toast(f"Toast {n}")
    toaster.clear()
    assert toaster.visible_toasts() == () and toaster.waiting_count() == 0


def test_action_emits_then_dismisses(host):
    toast = Toaster(host).show_toast("3 files moved", action="Undo")
    events = []
    toast.action_triggered.connect(lambda: events.append("action"))
    toast.dismissed.connect(lambda: events.append("dismissed"))
    toast._action.click()
    assert events == ["action", "dismissed"]


def test_dismiss_is_safe_long_after_the_toast_has_gone(host, qtbot):
    toast = Toaster(host).show_toast("Uploading", duration_ms=0)
    toast.dismiss()
    qtbot.wait(50)
    assert toast.parent() is None
    toast.dismiss()


def test_escape_dismisses(host, qtbot):
    toast = Toaster(host).show_toast("3 files moved", action="Undo")
    qtbot.keyClick(toast._action, Qt.Key.Key_Escape)
    assert not toast.isVisible()


@pytest.mark.parametrize(("position", "left", "top"), [
    ("top-start", True, True), ("top-end", False, True), ("bottom-start", True, False), ("bottom-end", False, False),
])
def test_corners(host, position, left, top):
    toast = Toaster(host, position=position).show_toast("Saved")
    margin = current_theme().control("toast").metric("margin")
    box = toast.geometry()
    assert (box.left() == margin) is left
    assert (box.top() == margin) is top
    assert host.rect().contains(box)


@pytest.mark.parametrize("position", ["top", "bottom"])
def test_centred(host, position):
    box = Toaster(host, position=position).show_toast("Saved").geometry()
    assert abs(box.center().x() - host.rect().center().x()) <= 1


def test_start_is_on_the_right_in_right_to_left(host):
    host.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
    box = Toaster(host, position="bottom-start").show_toast("Saved").geometry()
    assert box.center().x() > host.width() / 2


def test_newest_is_nearest_the_edge(host):
    toaster = Toaster(host)
    old, new = toaster.show_toast("First"), toaster.show_toast("Second")
    assert new.y() > old.geometry().bottom()
    toaster.set_position("top-end")
    assert new.geometry().bottom() < old.y()


def test_stack_follows_the_host(host, qtbot):
    toast = Toaster(host).show_toast("Saved")
    host.resize(600, 400)
    margin = current_theme().control("toast").metric("margin")
    qtbot.waitUntil(lambda: toast.geometry().right() + 1 == 600 - margin)
    assert toast.geometry().bottom() + 1 == 400 - margin


def test_toast_fits_a_narrow_host(host, qtbot):
    host.resize(260, 500)
    toast = Toaster(host).show_toast("Backup finished", message="All 12,480 images were copied to the backup drive.")
    qtbot.waitUntil(lambda: host.rect().contains(toast.geometry()))


def test_long_message_makes_a_taller_toast(host):
    toaster = Toaster(host)
    short = toaster.show_toast("Saved")
    long = toaster.show_toast("Saved", message="word " * 80)
    assert long.height() > short.height() + 40


def test_a_waiting_toast_is_not_announced_until_it_shows(host):
    toaster = Toaster(host, max_visible=1)
    first, second = toaster.show_toast("First"), toaster.show_toast("Second")
    assert first._announced and not second._announced
    first.dismiss()
    assert second._announced


@pytest.mark.parametrize(("kwargs", "error"), [
    ({"position": "middle"}, ValueError), ({"max_visible": 0}, ValueError), ({"max_visible": 2.5}, TypeError),
    ({"duration_ms": -1}, ValueError),
])
def test_invalid_toaster_options(host, kwargs, error):
    with pytest.raises(error):
        Toaster(host, **kwargs)


def test_an_invalid_toast_leaves_nothing_behind(host):
    toaster = Toaster(host)
    with pytest.raises(ValueError):
        toaster.show_toast("")
    assert toaster.visible_toasts() == () and toaster.waiting_count() == 0


def test_fade_in_removes_its_effect_when_done(qapp, qtbot):
    ThemeManager.install(qapp, preset="mist", mode="light")
    widget = QWidget()
    qtbot.addWidget(widget)
    widget.resize(900, 600)
    widget.show()
    toast = Toaster(widget).show_toast("Saved")
    assert toast.graphicsEffect() is not None
    qtbot.waitUntil(lambda: toast.graphicsEffect() is None, timeout=2000)


def test_reduced_motion_shows_a_toast_at_once(host):
    assert Toaster(host).show_toast("Saved").graphicsEffect() is None


@pytest.mark.parametrize("mode", ["light", "dark"])
def test_high_contrast_borders_are_full_strength(qapp, mode):
    ThemeManager.install(qapp, preset="high-contrast", mode=mode)
    assert current_theme().control("info_bar").metric("border_opacity") == 100
