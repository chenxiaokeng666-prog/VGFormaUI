"""ProgressRing and EmptyState."""
import pytest
from PySide6.QtCore import Qt, QVariantAnimation
from PySide6.QtGui import QAccessible
from PySide6.QtWidgets import QApplication, QWidget

from vgforma_ui import PRESETS, EmptyState, ProgressRing, ThemeManager
from vgforma_ui.theme.colors import contrast_ratio, rgba
from vgforma_ui.theme.manager import current_theme

FILL, RAIL = "#d01234", "#1234d0"


def _install(qapp, *, reduced=False):
    manager = ThemeManager.install(qapp, theme={"schema_version": 2, "id": "rings", "extends": "mist", "components": {
        "progress_ring": {"fill": FILL, "rail": RAIL, "diameter_lg": 80, "thickness_lg": 8},
    }})
    manager.set_reduced_motion(reduced)
    return manager


def _ring(qtbot, value=None, **kwargs):
    ring = ProgressRing(size="lg", **kwargs)
    qtbot.addWidget(ring)
    if value is None:
        ring.setRange(0, 0)
    else:
        ring.setValue(value)
    ring.resize(ring.sizeHint())
    ring.show()
    return ring


def _at(ring, x, y):
    image = ring.grab().toImage()
    ratio = image.devicePixelRatio()
    return image.pixelColor(int(x * ratio), int(y * ratio)).name()


RIGHT, LEFT = (76, 40), (4, 40)


# ---- ProgressRing ----

@pytest.mark.parametrize("size", ["sm", "md", "lg"])
def test_ring_is_square_at_its_token_size(qapp, size):
    ThemeManager.install(qapp, preset="mist")
    ring = ProgressRing(size=size)
    side = current_theme().control("progress_ring").metric(f"diameter_{size}")
    assert ring.sizeHint().width() == ring.sizeHint().height() == side


def test_ring_fills_clockwise(qapp, qtbot):
    _install(qapp, reduced=True)
    ring = _ring(qtbot, 40)
    assert _at(ring, *RIGHT) == FILL
    assert _at(ring, *LEFT) == RAIL


def test_ring_fills_anticlockwise_in_right_to_left(qapp, qtbot):
    _install(qapp, reduced=True)
    ring = _ring(qtbot, 40)
    ring.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
    assert _at(ring, *LEFT) == FILL
    assert _at(ring, *RIGHT) == RAIL


@pytest.mark.parametrize(("value", "expected"), [(0, RAIL), (100, FILL)])
def test_empty_and_full(qapp, qtbot, value, expected):
    _install(qapp, reduced=True)
    ring = _ring(qtbot, value)
    assert _at(ring, *RIGHT) == _at(ring, *LEFT) == expected


def test_busy_ring_turns_only_while_visible_and_enabled(qapp, qtbot):
    _install(qapp)
    ring = _ring(qtbot)
    running = QVariantAnimation.State.Running
    assert ring._motion.state() == running
    ring.hide()
    assert ring._motion.state() != running
    ring.show()
    assert ring._motion.state() == running
    ring.setEnabled(False)
    assert ring._motion.state() != running


def test_giving_a_busy_ring_a_value_stops_it_turning(qapp, qtbot):
    _install(qapp)
    ring = _ring(qtbot)
    ring.setRange(0, 100)
    ring.setValue(30)
    assert ring._motion.state() != QVariantAnimation.State.Running


def test_reduced_motion_shows_a_still_arc(qapp, qtbot):
    _install(qapp, reduced=True)
    ring = _ring(qtbot)
    assert ring._motion.state() != QVariantAnimation.State.Running
    assert ring._arc() == (0.0, 0.28)


def test_busy_arc_is_continuous_across_the_loop(qapp, qtbot):
    _install(qapp)
    ring = _ring(qtbot)
    ring._motion.pause()
    ring._motion.setCurrentTime(0)
    first = ring._arc()
    ring._motion.setCurrentTime(ring._motion.duration() - 1)
    last = ring._arc()
    assert last[1] == pytest.approx(first[1], abs=.01)
    gap = (last[0] - first[0]) % 1
    assert min(gap, 1 - gap) < .01


def test_ring_takes_no_focus_and_has_a_name(qapp):
    ThemeManager.install(qapp, preset="mist")
    ring = ProgressRing(label="Loading photos")
    assert ring.focusPolicy() == Qt.FocusPolicy.NoFocus
    assert ring.accessibleName() == "Loading photos"


def test_invalid_size(qapp):
    ThemeManager.install(qapp, preset="mist")
    with pytest.raises(ValueError):
        ProgressRing(size="huge")


@pytest.mark.parametrize("mode", ["light", "dark"])
@pytest.mark.parametrize("preset", PRESETS)
def test_ring_fill_stands_out_from_its_rail(qapp, preset, mode):
    ThemeManager.install(qapp, preset=preset, mode=mode)
    t = current_theme().control("progress_ring")
    assert contrast_ratio(t.color("fill"), t.color("rail")) >= 3


# ---- EmptyState ----

@pytest.fixture
def empty(qapp, qtbot):
    ThemeManager.install(qapp, preset="mist")
    widget = EmptyState("No photos match", message="Try fewer words.", icon="search", action="Clear filters",
                        secondary_action="Search all folders")
    qtbot.addWidget(widget)
    widget.resize(900, 600)
    widget.show()
    return widget


def test_actions_emit_their_own_signals(empty):
    seen = []
    empty.action_triggered.connect(lambda: seen.append("primary"))
    empty.secondary_action_triggered.connect(lambda: seen.append("secondary"))
    empty._action.click()
    empty._secondary.click()
    assert seen == ["primary", "secondary"]


def test_every_part_but_the_title_can_be_removed(empty):
    empty.set_icon_name(None)
    empty.set_message("")
    empty.set_action("")
    empty.set_secondary_action("")
    assert not any(w.isVisible() for w in (empty._circle, empty._message, empty._actions))
    assert empty._title.isVisible()


def test_one_action_keeps_the_row(empty):
    empty.set_action("")
    assert empty._actions.isVisible() and empty._secondary.isVisible() and not empty._action.isVisible()


def test_title_only(qapp):
    ThemeManager.install(qapp, preset="mist")
    widget = EmptyState("All caught up")
    assert widget.icon_name() is None and widget.action() == "" and widget.message() == ""


@pytest.mark.parametrize(("args", "kwargs"), [(("  ",), {}), (("Empty",), {"icon": "no-such-icon"})])
def test_invalid_arguments(qapp, args, kwargs):
    ThemeManager.install(qapp, preset="mist")
    with pytest.raises(ValueError):
        EmptyState(*args, **kwargs)


def test_removing_a_focused_action_releases_focus(empty, qtbot):
    empty.activateWindow()
    qtbot.waitUntil(empty.isActiveWindow)
    empty._action.setFocus()
    empty.set_action("")
    assert QApplication.focusWidget() is not empty._action


def test_content_is_centred(empty, qtbot):
    qtbot.wait(30)
    box = empty._content.geometry()
    assert abs(box.center().x() - empty.rect().center().x()) <= 2
    assert abs(box.center().y() - empty.rect().center().y()) <= 2


def test_text_is_capped_in_a_wide_space_and_fits_a_narrow_one(empty, qtbot):
    cap = current_theme().control("empty_state").metric("text_width")
    qtbot.wait(30)
    assert empty._content.width() <= cap
    empty.set_action("")
    empty.set_secondary_action("")
    qtbot.wait(30)  # let the window drop the minimum width the buttons gave it
    empty.resize(260, 600)
    qtbot.waitUntil(lambda: empty._content.width() <= 260)


def test_appearing_and_retitling_are_announced(qapp, qtbot, monkeypatch):
    ThemeManager.install(qapp, preset="mist")
    spoken = []
    monkeypatch.setattr(EmptyState, "_announce", lambda self: spoken.append(self._spoken()))
    host = QWidget()
    qtbot.addWidget(host)
    widget = EmptyState("No photos match", host, message="Try fewer words.")
    widget.hide()
    host.show()
    widget.set_title("No videos match")
    assert spoken == []
    widget.show()
    widget.set_title("No folders match")
    assert spoken == ["No videos match. Try fewer words", "No folders match. Try fewer words"]


def test_announcements_are_polite(empty, monkeypatch):
    events = []
    monkeypatch.setattr(QAccessible, "updateAccessibility", events.append)
    empty.set_title("Nothing here")
    assert [e.politeness() for e in events] == [QAccessible.AnnouncementPoliteness.Polite]


@pytest.mark.parametrize("mode", ["light", "dark"])
@pytest.mark.parametrize("preset", PRESETS)
def test_empty_state_icon_contrast(qapp, preset, mode):
    ThemeManager.install(qapp, preset=preset, mode=mode)
    theme = current_theme()
    t = theme.control("empty_state")
    k = t.metric("circle_opacity") / 100
    base, circle = rgba(theme.color("surface"))[:3], rgba(t.color("circle"))[:3]
    fill = "#" + "".join(f"{round(a * (1 - k) + b * k):02x}" for a, b in zip(base, circle, strict=True))
    assert contrast_ratio(t.color("icon"), fill) >= 3
