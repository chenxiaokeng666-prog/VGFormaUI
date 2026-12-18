"""Per-widget style overrides on Card and ProgressRing."""
from dataclasses import replace

import pytest
from PySide6.QtCore import QRect
from PySide6.QtWidgets import QWidget

from vgforma_ui import Card, ProgressRing, Text, ThemeManager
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
    ({"blur": 4}, "Card does not support"),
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
    style = _style.WidgetStyle(_style.StyleSchema("T", ("background",), ()), {"background": "accent"})
    real = style._resolve
    monkeypatch.setattr(style, "_resolve", lambda *args: calls.append(1) or real(*args))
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


# ---- text on a styled card (ISSUES 4.42) ----

DARK = "#101020"


def text_color(text):
    text.ensurePolished()
    return text.palette().color(text.foregroundRole()).name()


def text_on(host, style, variant="body"):
    text = Text("Hello", variant=variant)
    card = Card(text, style=style, parent=host)
    card.setGeometry(QRect(20, 20, 300, 200))
    card.show()
    return card, text


@pytest.mark.parametrize("variant", ["body", "heading", "title", "display"])
def test_text_turns_light_on_a_dark_card(host, variant):
    _, text = text_on(host, {"background": DARK}, variant)
    assert text_color(text) == "#ffffff"


def test_text_stays_the_themes_when_it_is_readable(host):
    _, text = text_on(host, {"background": "accent/10"})
    assert text.styleSheet() == ""


def test_card_foreground_wins(host):
    _, text = text_on(host, {"background": DARK, "foreground": GREEN})
    assert text_color(text) == GREEN


def test_muted_text_is_softer_than_body(host):
    _, text = text_on(host, {"background": DARK}, "muted")
    assert "199" in text.styleSheet()


def test_error_text_keeps_its_colour(host):
    _, text = text_on(host, {"background": DARK}, "error")
    assert text.styleSheet() == ""


def test_text_follows_a_variant_change(host):
    _, text = text_on(host, {"background": DARK})
    text.set_variant("error")
    assert text.styleSheet() == ""


def test_clearing_the_card_hands_text_back(host):
    card, text = text_on(host, {"background": DARK})
    card.set_style_overrides(None)
    assert text.styleSheet() == ""


def test_styling_the_card_later_reaches_existing_text(host):
    card, text = text_on(host, None)
    card.set_style_overrides({"background": DARK})
    assert text_color(text) == "#ffffff"


def test_text_added_after_styling(host, qtbot):
    card = card_in(host, {"background": DARK})
    text = Text("Late")
    card.add(text)
    qtbot.waitUntil(text.isVisible)
    assert text_color(text) == "#ffffff"


def test_text_moved_out_of_the_card(host):
    _, text = text_on(host, {"background": DARK})
    text.setParent(host)
    assert text.styleSheet() == ""


def test_unstyled_card_inside_a_dark_card_keeps_theme_text(host):
    outer = card_in(host, {"background": DARK})
    text = Text("Inner")
    outer.add(Card(text))
    text._sync_surface()
    assert text.styleSheet() == ""


def test_see_through_card_inherits_from_the_card_around_it(host):
    outer = card_in(host, {"background": DARK})
    text = Text("Inner")
    outer.add(Card(text, style={"background": "transparent"}))
    text._sync_surface()
    assert text_color(text) == "#ffffff"


def test_text_colour_follows_the_mode(host, manager):
    _, text = text_on(host, {"background": "#FFFFFF", "modes": {"dark": {"background": DARK}}})
    assert text.styleSheet() == ""
    manager.set_mode("dark")
    assert text.styleSheet() == ""  # the dark theme's own text is already light
    manager.set_mode("light")
    assert text.styleSheet() == ""


def test_high_contrast_keeps_theme_text(host, manager):
    _, text = text_on(host, {"background": DARK, "foreground": GREEN})
    manager.set_preset("high-contrast")
    assert text.styleSheet() == ""


def test_app_style_sheet_on_text_is_left_alone(host):
    card, text = text_on(host, None)
    text.setStyleSheet("color: red;")
    card.set_style_overrides({"background": DARK})
    assert text.styleSheet() == "color: red;"


def test_card_foreground_is_rejected_in_states():
    with pytest.raises(ValueError, match="cannot change with state on Card"):
        Card(style={"states": {"hover": {"foreground": RED}}})


# ---- Stage 4: gradients, shadows, opacity and transitions ----

def test_gradient_background_on_card_and_text_contrast(host):
    card = card_in(host, {"background": [DARK, BLUE]})
    top_left = pixel(card, 30, 30)
    bottom_right = pixel(card, 270, 170)
    assert top_left != bottom_right

    _, text = text_on(host, {"background": [DARK, BLUE]})
    assert text_color(text) == "#ffffff"


def test_gradient_background_rejected_with_one_stop():
    with pytest.raises(ValueError, match="at least 2"):
        Card(style={"background": [RED]})


def test_shadow_and_opacity_effects_are_applied_and_cleared(host, manager):
    from PySide6.QtWidgets import QGraphicsDropShadowEffect, QGraphicsOpacityEffect

    card = card_in(host, {"shadow": "md"})
    assert isinstance(card.graphicsEffect(), QGraphicsDropShadowEffect)
    manager.set_preset("high-contrast")
    assert card.graphicsEffect() is None
    manager.set_preset("mist")
    assert isinstance(card.graphicsEffect(), QGraphicsDropShadowEffect)

    card.set_style_overrides({"opacity": 0.6})
    assert isinstance(card.graphicsEffect(), QGraphicsOpacityEffect)
    assert card.graphicsEffect().opacity() == pytest.approx(0.6)

    card.set_style_overrides(None)
    assert card.graphicsEffect() is None


def test_invalid_shadow_opacity_or_transition_is_rejected():
    with pytest.raises(ValueError, match="shadow"):
        Card(style={"shadow": "huge"})
    with pytest.raises(ValueError, match="0.0 to 1.0"):
        Card(style={"opacity": 1.5})
    with pytest.raises(ValueError, match="motion"):
        Card(style={"transition": "fast"})


def test_card_hover_transition_animates_and_respects_reduced_motion(host, manager):
    manager.set_reduced_motion(False)
    card = card_in(host, {"background": RED, "transition": "motion.normal", "states": {"hover": {"background": BLUE}}})
    card.set_style_overrides({"background": GREEN, "transition": 150, "states": {"hover": {"background": BLUE}}})
    assert card._transition_anim.duration() == 150

    manager.set_reduced_motion(True)
    assert card._overrides.values(current_theme())["transition"] == 0


def test_button_accepts_gradient_shadow_and_opacity(host):
    from PySide6.QtWidgets import QGraphicsDropShadowEffect

    from vgforma_ui import Button

    button = Button("Save", parent=host, style={"background": [RED, BLUE], "shadow": "sm", "opacity": 0.9})
    button.show()
    assert "qlineargradient" in button.styleSheet()
    assert isinstance(button.graphicsEffect(), QGraphicsDropShadowEffect)
