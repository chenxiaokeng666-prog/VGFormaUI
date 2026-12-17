"""Per-widget style overrides on Card and ProgressRing."""
from dataclasses import replace

import pytest
from PySide6.QtCore import QRect
from PySide6.QtWidgets import QWidget

from vgforma_ui import Card, ProgressRing, ThemeManager
from vgforma_ui.components import _style
from vgforma_ui.theme.manager import current_theme

RED, BLUE, GREEN = "#d01234", "#1234d0", "#12a034"


@pytest.fixture
def manager(qapp):
    theme = ThemeManager.install(qapp, preset="mist", mode="light")
    theme.set_reduced_motion(True)
    return theme


@pytest.fixture
def host(manager, qtbot):
    widget = QWidget()
    qtbot.addWidget(widget)
    widget.resize(600, 500)
    widget.show()
    return widget


def card_in(host, style=None, **kwargs):
    card = Card(style=style, parent=host, **kwargs)
    card.setGeometry(QRect(20, 20, 300, 200))
    card.show()
    return card


def pixel(widget, x, y):
    image = widget.grab().toImage()
    ratio = image.devicePixelRatio()
    return image.pixelColor(int(x * ratio), int(y * ratio)).name()


# ---- validation ----

@pytest.mark.parametrize(("style", "message"), [
    ({"backgroud": RED}, "Did you mean 'background'"),
    ({"fill": RED}, "Card does not support"),
    ({"shadow": "md"}, "Card does not support"),
    ({"background": "purpel"}, "must be a hex colour"),
    ({"background": "accent/400"}, "must be a hex colour"),
    ({"radius": -1}, "must be from 0"),
    ({"radius": 4.5}, "whole number of pixels"),
    ({"radius": True}, "whole number of pixels"),
    ({"padding": "spacing.999"}, "theme step"),
    ({"states": {"pressed": {}}}, "Card has no state 'pressed'"),
    ({"states": {"hover": {"padding": 20}}}, "would move the layout"),
    ({"states": {"hover": {"radius": 20}}}, "would move the layout"),
    ({"states": {"hover": {"glow": RED}}}, "does not support"),
    ({"hover": {"background": RED}}, "Card does not support"),
    ({"modes": {"sepia": {}}}, "Unknown mode"),
    ({"modes": {"dark": {"states": {"hover": {"gap": 4}}}}}, "would move the layout"),
    ({"modes": {"dark": {"modes": {}}}}, "Card does not support"),
])
def test_invalid_styles_say_why(manager, style, message):
    with pytest.raises(ValueError, match=message):
        Card(style=style)


@pytest.mark.parametrize("style", ["red", {"states": []}, {"modes": "dark"}, {"modes": {"dark": 3}}])
def test_wrong_types(manager, style):
    with pytest.raises(TypeError):
        Card(style=style)


@pytest.mark.parametrize("style", [{"background": RED}, {"states": {"hover": {"fill": RED}}}, {"padding": 4}])
def test_ring_accepts_only_what_it_draws(manager, style):
    with pytest.raises(ValueError):
        ProgressRing(style=style)


def test_a_failed_replacement_changes_nothing(manager):
    card = Card(style={"background": RED, "radius": 9})
    with pytest.raises(ValueError):
        card.set_style_overrides({"background": BLUE, "radius": -1})
    assert card.style_overrides() == {"background": RED, "radius": 9}


def test_the_callers_dict_is_copied(manager):
    style = {"states": {"hover": {"background": RED}}}
    card = Card(style=style)
    style["states"]["hover"]["background"] = "not a colour"
    assert card.style_overrides() == {"states": {"hover": {"background": RED}}}


def test_the_returned_dict_is_a_copy(manager):
    card = Card(style={"modes": {"dark": {"background": RED}}})
    card.style_overrides()["modes"]["dark"]["background"] = BLUE
    assert card.style_overrides() == {"modes": {"dark": {"background": RED}}}


# ---- resolution ----

def resolved(style, theme, state=None):
    return dict(_style.WidgetStyle(_style.StyleSchema("T", ("background", "border", "radius"), ("hover",)),
                                   style).values(theme, state))


def test_theme_names_tints_and_steps(manager):
    theme = current_theme()
    values = resolved({"background": "accent", "border": "#10203080", "radius": "radius.lg"}, theme)
    assert values == {"background": theme.color("accent"), "border": "#10203080", "radius": theme.radius("lg")}
    assert resolved({"background": "accent/50"}, theme)["background"].endswith("80")
    assert resolved({"background": "transparent"}, theme)["background"] == "#00000000"


def test_dark_applies_over_the_top_level_only_in_dark_mode(manager):
    style = {"background": RED, "radius": 7, "modes": {"dark": {"background": BLUE}}}
    assert resolved(style, current_theme()) == {"background": RED, "radius": 7}
    manager.set_mode("dark")
    assert resolved(style, current_theme()) == {"background": BLUE, "radius": 7}


def test_dark_states_apply_over_top_level_states(manager):
    style = {"states": {"hover": {"background": RED, "border": RED}},
             "modes": {"dark": {"states": {"hover": {"background": BLUE}}}}}
    manager.set_mode("dark")
    assert resolved(style, current_theme(), "hover") == {"background": BLUE, "border": RED}


@pytest.mark.parametrize("change", [{"high_contrast": True}, {"theme_id": "high-contrast"}])
def test_high_contrast_keeps_sizes_and_drops_colours(manager, change):
    theme = replace(current_theme(), **change)
    style = {"background": RED, "radius": 7, "states": {"hover": {"border": BLUE}}}
    assert resolved(style, theme) == {"radius": 7}
    assert resolved(style, theme, "hover") == {}


def test_values_are_resolved_once_per_theme(manager, monkeypatch):
    calls = []
    real = _style._resolve_value
    style = _style.WidgetStyle(_style.StyleSchema("T", ("background",), ()), {"background": "accent"})
    monkeypatch.setattr(_style, "_resolve_value", lambda *args: calls.append(1) or real(*args))
    for _ in range(50):
        style.values(current_theme())
    assert len(calls) == 1
    manager.set_mode("dark")
    style.values(current_theme())
    assert len(calls) == 2


# ---- Card ----

def test_card_paints_its_background(host):
    assert pixel(card_in(host, {"background": RED}), 150, 100) == RED


def test_card_paints_its_border(host):
    assert pixel(card_in(host, {"background": RED, "border": BLUE, "border_width": 6}), 150, 2) == BLUE


def test_card_radius_clears_the_corner(host):
    square = pixel(card_in(host, {"background": RED, "border_width": 0, "radius": 0}), 1, 1)
    round_ = pixel(card_in(host, {"background": RED, "border_width": 0, "radius": 60}), 1, 1)
    assert square == RED and round_ != RED


def test_card_padding_and_gap(host):
    card = card_in(host, {"padding": 31, "gap": 17})
    assert card.layout().contentsMargins().left() == 31
    assert card.layout().spacing() == card.body_layout().spacing() == 17


def test_keys_that_are_not_set_follow_the_theme(host):
    card = card_in(host, {"border": BLUE})
    assert pixel(card, 150, 100) == current_theme().control("card").color("background").lower()


def test_theme_names_follow_the_mode(host, manager):
    card = card_in(host, {"background": "accent"})
    light = pixel(card, 150, 100)
    manager.set_mode("dark")
    assert pixel(card, 150, 100) == current_theme().color("accent").lower() != light


def test_disabled_state(host):
    card = card_in(host, {"background": RED, "states": {"disabled": {"background": GREEN}}})
    card.setEnabled(False)
    assert pixel(card, 150, 100) == GREEN


def test_hover_state(host, monkeypatch):
    card = card_in(host, {"background": RED, "states": {"hover": {"background": GREEN}}})
    monkeypatch.setattr(Card, "underMouse", lambda self: True)
    assert pixel(card, 150, 100) == GREEN


def test_a_theme_gradient_survives_an_unrelated_override(qapp, qtbot):
    ThemeManager.install(qapp, theme={"schema_version": 2, "id": "grad", "extends": "mist",
                                      "extra": {"wash": [RED, BLUE]},
                                      "components": {"card": {"background": "@extra.wash"}}})
    card = Card(style={"radius": 4})
    qtbot.addWidget(card)
    card.resize(300, 200)
    card.show()
    assert pixel(card, 12, 12) != pixel(card, 288, 188)


def test_clearing_returns_the_card_to_the_theme(host):
    plain = card_in(host)
    before = plain.grab().toImage()
    plain.set_style_overrides({"background": RED, "border": BLUE, "border_width": 8, "padding": 40})
    plain.set_style_overrides(None)
    assert plain.styleSheet() == ""
    assert plain.grab().toImage() == before


def test_a_cards_style_does_not_reach_a_card_inside_it(host, qtbot):
    inner = Card()
    outer = card_in(host, {"background": RED, "border": RED})
    outer.add(inner, 1)
    inner.show()
    qtbot.waitUntil(lambda: outer.rect().contains(inner.geometry()))
    centre = inner.geometry().center()
    assert pixel(outer, centre.x(), centre.y()) == current_theme().control("card").color("background").lower()
    assert inner.styleSheet() == ""


def test_a_card_keeps_a_style_sheet_the_app_gave_it(manager):
    card = Card()
    card.setStyleSheet("QFrame { margin: 3px; }")
    card.set_style_overrides({"radius": 4})
    assert card.styleSheet() == "QFrame { margin: 3px; }"


# ---- ProgressRing ----

def ring_in(host, style, value=40):
    ring = ProgressRing(size="lg", style=style)
    ring.setParent(host)
    ring.setValue(value)
    ring.resize(ring.sizeHint())
    ring.show()
    return ring


def test_ring_fill_rail_and_size(host):
    ring = ring_in(host, {"fill": RED, "rail": BLUE, "diameter": 80, "thickness": 8})
    assert ring.sizeHint().width() == 80
    assert pixel(ring, 76, 40) == RED
    assert pixel(ring, 4, 40) == BLUE


def test_ring_derives_a_rail_from_its_fill(host):
    from vgforma_ui.theme.controls import _progress_rail

    ring = ring_in(host, {"fill": "#f5d90a"})
    assert ring._tokens.color("rail") == _progress_rail(current_theme(), "#f5d90a")


def test_ring_disabled_state(host):
    ring = ring_in(host, {"diameter": 80, "thickness": 8, "states": {"disabled": {"fill": GREEN}}})
    ring.setEnabled(False)
    assert pixel(ring, 76, 40) == GREEN


def test_ring_style_survives_a_theme_change(host, manager):
    ring = ring_in(host, {"fill": RED, "diameter": 80})
    manager.set_mode("dark")
    assert ring._tokens.color("fill") == RED and ring.sizeHint().width() == 80


def test_clearing_returns_the_ring_to_the_theme(host):
    ring = ring_in(host, {"fill": RED, "diameter": 120})
    ring.set_style_overrides(None)
    assert ring._tokens is current_theme().control("progress_ring")


def test_one_rings_style_leaves_another_alone(host):
    ring_in(host, {"fill": RED})
    other = ProgressRing()
    assert other._tokens.color("fill") == current_theme().color("accent")
