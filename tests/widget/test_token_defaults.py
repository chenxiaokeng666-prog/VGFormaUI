"""Token defaults that are fixed or computed, plus the scrollbar and hover tokens."""
import pytest

from vgforma_ui import ThemeManager
from vgforma_ui.theme.colors import rgba
from vgforma_ui.theme.controls import CONTROL_METRICS, Fixed, From
from vgforma_ui.theme.schema import ThemeError


def _document(components):
    return {"schema_version": 2, "id": "custom", "extends": "mist", "components": components}


def test_fixed_defaults_do_not_follow_theme_metrics(qapp):
    manager = ThemeManager.install(qapp)
    manager.set_overrides({"motion.normal": 999})
    theme = manager.snapshot
    assert theme.control("tooltip").metric("delay") == 550
    assert theme.control("loading_overlay").metric("show_delay") == 180
    assert theme.control("loading_overlay").metric("minimum_visible") == 300


@pytest.mark.parametrize("kind,key,expected", (
    ("tooltip", "delay", Fixed(550, "motion")),
    ("navigation_view", "sidebar_width", From("font_size", "base", times=14)),
    ("text", "heading_weight", Fixed(600, "font_size")),
))
def test_default_is_declared_in_the_table(kind, key, expected):
    assert CONTROL_METRICS[kind][key] == expected


def test_scrollbar_tokens_can_be_themed(qapp):
    manager = ThemeManager.install(qapp, theme=_document({"scrollbar": {"handle": "#A1B2C3", "thickness": 9}}))
    scrollbar = manager.snapshot.control("scrollbar")
    assert scrollbar.color("handle") == "#A1B2C3"
    assert scrollbar.metric("thickness") == 9
    assert "width: 9px" in qapp.styleSheet()


def test_radio_heading_weight_is_a_token(qapp):
    manager = ThemeManager.install(qapp, theme=_document({"radio_group": {"title_weight": 800}}))
    assert manager.snapshot.control("radio_group").metric("title_weight") == 800
    assert "font-weight: 800" in qapp.styleSheet()


def test_radio_heading_weight_is_bounded(qapp):
    with pytest.raises(ThemeError):
        ThemeManager.install(qapp, theme=_document({"radio_group": {"title_weight": 5000}}))


@pytest.mark.parametrize("kind", ("input", "combo_box"))
@pytest.mark.parametrize("background", ("#DDEEFF", "#000000", "#FFFFFF", "#33669980", "#00000000"))
def test_combo_keeps_hover_feedback_on_a_custom_background(qapp, kind, background):
    fields = {"background": background, "foreground": "#777777"}
    combo = ThemeManager.install(qapp, theme=_document({kind: fields})).snapshot.control("combo_box")
    assert rgba(combo.color("hover")) != rgba(background)


def test_explicit_combo_hover_wins(qapp):
    fields = {"background": "#DDEEFF", "hover": "#112233"}
    combo = ThemeManager.install(qapp, theme=_document({"combo_box": fields})).snapshot.control("combo_box")
    assert combo.color("hover") == "#112233"
