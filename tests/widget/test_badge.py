"""Badge: tones, variants, counts and painted colours."""
import pytest
from PySide6.QtCore import Qt

from vgforma_ui import ACCENTS, PRESETS, Badge, ThemeManager
from vgforma_ui.theme.colors import contrast_ratio, rgba
from vgforma_ui.theme.controls import ink_on

TONES = ("neutral", "accent", "info", "success", "warning", "danger")


def _install(qapp, **fields):
    return ThemeManager.install(qapp, theme={"schema_version": 2, "id": "badges", "extends": "mist",
                                             "components": {"badge": fields}})


def _badge(qtbot, text="Trial", **kwargs):
    badge = Badge(text, **kwargs)
    qtbot.addWidget(badge)
    badge.resize(badge.sizeHint())
    badge.show()
    return badge


def _pixel(badge, x, y):
    image = badge.grab().toImage()
    ratio = image.devicePixelRatio()
    return image.pixelColor(int(x * ratio), int(y * ratio)).name().upper()


@pytest.mark.parametrize("kwargs", ({"tone": "purple"}, {"variant": "outline"}))
def test_invalid_options_raise(qapp, kwargs):
    _install(qapp)
    with pytest.raises(ValueError):
        Badge("Trial", **kwargs)


def test_text_is_required(qapp):
    _install(qapp)
    with pytest.raises(ValueError):
        Badge(" ")


@pytest.mark.parametrize("count,maximum,text", ((0, 99, "0"), (12, 99, "12"), (99, 99, "99"), (100, 99, "99+"),
                                                (12, 9, "9+")))
def test_counts(qapp, qtbot, count, maximum, text):
    _install(qapp)
    badge = _badge(qtbot)
    badge.set_count(count, maximum=maximum)
    assert badge.text() == text


@pytest.mark.parametrize("count,maximum,error", ((-1, 99, ValueError), (5, 0, ValueError), (2.5, 99, TypeError),
                                                 (True, 99, TypeError)))
def test_invalid_counts_keep_the_old_text(qapp, qtbot, count, maximum, error):
    _install(qapp)
    badge = _badge(qtbot)
    with pytest.raises(error):
        badge.set_count(count, maximum=maximum)
    assert badge.text() == "Trial"


def test_one_character_is_a_circle(qapp, qtbot):
    _install(qapp, height=26, padding=4)
    hint = _badge(qtbot, "1").sizeHint()
    assert hint.width() == hint.height()


def test_height_comes_from_tokens_and_follows_the_theme(qapp, qtbot):
    manager = _install(qapp, height=30)
    badge = _badge(qtbot)
    assert badge.sizeHint().height() == 30
    manager.load_theme({"schema_version": 2, "id": "taller", "extends": "mist",
                        "components": {"badge": {"height": 40}}})
    assert badge.sizeHint().height() == 40


def test_solid_fill_is_the_tone(qapp, qtbot):
    _install(qapp, danger="#D01234", height=30, padding=16)
    badge = _badge(qtbot, tone="danger", variant="solid")
    assert _pixel(badge, 7, 15) == "#D01234"


def test_dot_is_the_tone(qapp, qtbot):
    _install(qapp, success="#12D034", dot_size=12, height=30)
    badge = _badge(qtbot, "Online", tone="success", variant="dot")
    assert _pixel(badge, 6, 15) == "#12D034"


def test_dot_moves_to_the_right_in_right_to_left(qapp, qtbot):
    _install(qapp, success="#12D034", dot_size=12, height=30)
    badge = _badge(qtbot, "Online", tone="success", variant="dot")
    badge.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
    assert _pixel(badge, badge.width() - 6, 15) == "#12D034"


def test_disabled_loses_the_tone(qapp, qtbot):
    _install(qapp, danger="#D01234", disabled_background="#1234D0", height=30, padding=16)
    badge = _badge(qtbot, tone="danger", variant="solid")
    badge.setEnabled(False)
    assert _pixel(badge, 7, 15) == "#1234D0"


@pytest.mark.parametrize("tone,description", (("neutral", ""), ("info", "Information"), ("success", "Success"),
                                              ("warning", "Warning"), ("danger", "Error")))
def test_tone_is_described(qapp, qtbot, tone, description):
    _install(qapp)
    badge = _badge(qtbot)
    badge.set_tone(tone)
    assert badge.accessibleDescription() == description


@pytest.mark.parametrize("preset", PRESETS)
@pytest.mark.parametrize("mode", ("light", "dark"))
def test_text_is_readable(qapp, preset, mode):
    manager = ThemeManager.install(qapp, preset=preset, mode=mode)
    for accent in (None, *ACCENTS):
        manager.set_accent(accent)
        theme = manager.snapshot
        t = theme.control("badge")
        amount = t.metric("soft_opacity") / 100
        for tone in TONES:
            assert contrast_ratio(ink_on(t.color(tone)), t.color(tone)) >= 4.5, (accent, tone, "solid")
            top, under = rgba(t.color(tone))[:3], rgba(theme.color("surface"))[:3]
            mixed = "#{:02x}{:02x}{:02x}".format(*(round(a * amount + b * (1 - amount))
                                                   for a, b in zip(top, under, strict=True)))
            assert contrast_ratio(t.color("foreground"), mixed) >= 4.5, (accent, tone, "soft")
