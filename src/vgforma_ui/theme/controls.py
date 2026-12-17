"""Resolved values shared by control painting, sizing and stylesheets."""
from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from types import MappingProxyType
from typing import TYPE_CHECKING, Literal

from vgforma_ui.theme.colors import contrast_ratio, rgba, to_qcolor

if TYPE_CHECKING:
    from vgforma_ui.theme.tokens import ThemeSnapshot

TEXT_STYLES = {
    "display": ("3xl", 700, "text"),
    "title": ("2xl", 600, "text"),
    "heading": ("lg", 600, "text"),
    "body": ("base", 400, "text"),
    "caption": ("sm", 400, "muted_text"),
    "muted": ("base", 400, "muted_text"),
    "error": ("sm", 400, "danger"),
}

_CHOICE_COLORS = {
    "background": "surface", "foreground": "text", "border": "control_border",
    "hover": "elevated", "pressed": "elevated", "checked_background": "accent",
    "checked_foreground": "accent_text", "checked_hover": "accent_hover",
    "checked_pressed": "accent_pressed", "focus": "focus", "disabled_background": "disabled_bg",
    "disabled_foreground": "disabled_text", "disabled_border": "disabled_text",
}
_CHOICE_METRICS = {
    "radius": ("radius", "sm"), "focus_radius": ("radius", "md"),
    "height": ("control_height", "sm"), "padding": ("spacing", "1"), "gap": ("spacing", "2"),
    "border_width": ("border", "standard"), "focus_width": ("border", "emphasis"),
    "indicator_size": ("control_height", "sm"),
}
CONTROL_COLORS = {
    "combo_box": {
        "background": "surface", "foreground": "text", "border": "control_border", "hover": "elevated",
        "focus": "focus", "disabled_background": "disabled_bg", "disabled_foreground": "disabled_text",
        "disabled_border": "disabled_bg", "popup_background": "surface", "popup_foreground": "text",
        "popup_border": "border", "option_hover": "elevated", "option_selected": "selection",
        "option_selected_foreground": "selection_text", "option_marker": "accent",
    },
    "checkbox": _CHOICE_COLORS,
    "radio_group": _CHOICE_COLORS | {"title": "text"},
    "switch": _CHOICE_COLORS | {"thumb": "muted_text", "active_thumb": "text"},
    "slider": {
        "foreground": "muted_text", "rail": "control_border", "fill": "accent",
        "hover": "accent_hover", "pressed": "accent_pressed", "disabled_fill": "disabled_text",
        "thumb_background": "surface", "thumb_border": "control_border", "tick": "control_border",
        "focus": "focus",
    },
    "progress_bar": {
        "rail": "border", "fill": "accent", "foreground": "text",
        "disabled_rail": "disabled_bg", "disabled_fill": "control_border", "disabled_foreground": "disabled_text",
    },
    "loading_overlay": {
        "scrim": "overlay", "panel_background": "elevated", "panel_border": "control_border",
        "title": "text", "detail": "muted_text", "status": "muted_text", "current_step": "text",
        "badge_background": "accent", "badge_foreground": "accent_text",
    },
    "tooltip": {"background": "elevated", "foreground": "text", "border": "control_border"},
    "navigation_view": {
        "sidebar_background": "canvas", "route_background": "canvas",
        "foreground": "text", "icon": "text", "title": "text", "section": "muted_text",
        "hover": "elevated", "selected_background": "selection", "selected_foreground": "selection_text",
        "selected_border": "control_border", "selected_indicator": "control_border", "focus": "focus",
    },
    "icon_button": {
        "background": "canvas", "hover": "elevated", "pressed": "selection", "checked": "selection",
        "checked_border": "accent", "focus": "focus", "disabled_background": "disabled_bg",
        "icon": "text", "disabled_icon": "disabled_text",
    },
    "settings_expander": {
        "panel_background": "surface", "panel_border": "border", "header_background": "canvas",
        "foreground": "text", "hover": "elevated", "focus": "focus", "disabled_foreground": "disabled_text",
        "indicator": "text", "disabled_indicator": "disabled_text", "separator": "border",
    },
    "accent_picker": {"focus": "text"},
    "virtual_list": {
        "background": "surface", "border": "border", "foreground": "text", "subtitle": "muted_text",
        "selected_background": "selection", "selected_foreground": "selection_text",
        "hover": "elevated", "focus": "focus",
    },
    "text": {f"{variant}_foreground": color for variant, (_, _, color) in TEXT_STYLES.items()},
    "separator": {"color": "border"},
    "icon": {"foreground": "text", "disabled_foreground": "disabled_text"},
}
CONTROL_METRICS = {
    "combo_box": {
        "radius": ("radius", "md"), "height": ("control_height", "md"), "padding": ("spacing", "3"),
        "gap": ("spacing", "2"), "font_size": ("font_size", "base"),
        "border_width": ("border", "standard"), "focus_width": ("border", "emphasis"),
        "arrow_size": ("spacing", "1"), "popup_radius": ("radius", "lg"),
        "popup_padding": ("spacing", "1"), "option_radius": ("radius", "sm"),
        "option_height": ("control_height", "md"), "option_padding": ("spacing", "3"),
        "option_inset": ("spacing", "1"), "option_extra_width": ("spacing", "6"),
    },
    "checkbox": _CHOICE_METRICS,
    "radio_group": {key: value for key, value in _CHOICE_METRICS.items() if key != "radius"} | {
        "group_padding": ("spacing", "2"), "group_gap": ("spacing", "1"),
        "title_margin": ("font_size", "base"),
    },
    "switch": {
        "focus_radius": ("radius", "sm"), "height": ("control_height", "md"),
        "width": ("control_height", "md"), "padding": ("spacing", "1"), "gap": ("spacing", "3"),
        "border_width": ("border", "standard"), "focus_width": ("border", "emphasis"),
        "motion": ("motion", "normal"),
    },
    "slider": {
        "height": ("control_height", "md"), "track_width": ("border", "emphasis"),
        "thumb_border_width": ("border", "standard"), "tick_width": ("border", "standard"),
        "tick_offset": ("spacing", "2"), "tick_end_offset": ("spacing", "3"),
        "focus_width": ("border", "emphasis"), "focus_radius": ("radius", "sm"),
    },
    "progress_bar": {
        "thickness_sm": ("spacing", "1"), "thickness_md": ("spacing", "2"), "thickness_lg": ("spacing", "3"),
        "radius": ("radius", "pill"), "label_gap": ("spacing", "2"),
        "fill_duration": ("motion", "normal"), "busy_cycle_duration": ("motion", "slow"),
    },
    "loading_overlay": {
        "horizontal_padding": ("spacing", "3"), "vertical_padding": ("spacing", "2"),
        "panel_width": ("font_size", "base"), "panel_padding": ("spacing", "4"), "panel_gap": ("spacing", "3"),
        "panel_radius": ("radius", "lg"), "panel_border_width": ("border", "standard"),
        "badge_size": ("control_height", "md"), "badge_radius": ("radius", "md"),
        "show_delay": ("motion", "normal"), "minimum_visible": ("motion", "normal"),
    },
    "tooltip": {
        "border_width": ("border", "standard"), "radius": ("radius", "md"),
        "font_size": ("font_size", "sm"), "maximum_width": ("font_size", "base"),
        "horizontal_padding": ("spacing", "3"), "vertical_padding": ("spacing", "2"),
        "anchor_gap": ("spacing", "1"), "delay": ("motion", "normal"),
    },
    "navigation_view": {
        "sidebar_width": ("font_size", "base"), "compact_width": ("control_height", "lg"),
        "layout_gap": ("spacing", "6"), "sidebar_gap": ("spacing", "2"), "header_gap": ("spacing", "2"),
        "route_gap": ("spacing", "1"), "route_height": ("control_height", "md"),
        "route_padding": ("spacing", "1"), "route_radius": ("radius", "md"),
        "route_font_size": ("font_size", "base"), "route_icon_size": ("font_size", "lg"),
        "focus_width": ("border", "emphasis"),
    },
    "icon_button": {
        "size": ("control_height", "md"), "icon_size": ("font_size", "xl"),
        "focus_width": ("border", "emphasis"), "radius": ("radius", "md"),
    },
    "settings_expander": {
        "panel_radius": ("radius", "lg"), "panel_border_width": ("border", "standard"),
        "header_height": ("control_height", "lg"), "header_radius": ("radius", "md"),
        "header_font_size": ("font_size", "base"), "leading_padding": ("spacing", "4"),
        "trailing_padding": ("spacing", "10"), "focus_width": ("border", "emphasis"),
        "indicator_offset": ("spacing", "5"), "indicator_extent": ("spacing", "1"),
        "indicator_width": ("border", "standard"), "separator_width": ("border", "standard"),
        "motion": ("motion", "normal"),
    },
    "accent_picker": {
        "size": ("control_height", "lg"), "radius": ("radius", "sm"), "gap": ("spacing", "0"),
        "focus_width": ("border", "emphasis"), "swatch_inset": ("border", "emphasis"),
        "check_width": ("border", "emphasis"), "disabled_opacity": ("spacing", "0"),
    },
    "virtual_list": {
        "frame_radius": ("radius", "lg"), "border_width": ("border", "standard"),
        "row_height": ("control_height", "md"), "row_radius": ("radius", "md"),
        "row_inset": ("spacing", "1"), "vertical_padding": ("spacing", "2"),
        "horizontal_padding": ("spacing", "3"), "focus_width": ("border", "standard"),
    },
    "text": {
        **{f"{variant}_size": ("font_size", size) for variant, (size, _, _) in TEXT_STYLES.items()},
        **{f"{variant}_weight": ("font_size", "base") for variant in TEXT_STYLES},
    },
    "separator": {"thickness": ("border", "standard")},
    "icon": {"size": ("font_size", "xl")},
}
CONTROL_METRIC_BOUNDS = {
    ("slider", "track_width"): (0, 16),
    ("progress_bar", "busy_cycle_duration"): (0, 12_000),
    ("loading_overlay", "panel_width"): (80, 4096),
    ("tooltip", "maximum_width"): (32, 4096),
    ("navigation_view", "sidebar_width"): (48, 1024),
    ("navigation_view", "compact_width"): (24, 512),
    ("settings_expander", "header_height"): (16, 256),
    ("accent_picker", "swatch_inset"): (0, 64),
    ("accent_picker", "disabled_opacity"): (0, 100),
    **{("text", f"{variant}_weight"): (100, 900) for variant in TEXT_STYLES},
}
ControlKind = Literal[
    "combo_box", "checkbox", "radio_group", "switch", "slider", "progress_bar", "loading_overlay",
    "tooltip", "navigation_view", "icon_button", "settings_expander", "accent_picker", "virtual_list",
    "text", "separator", "icon",
]


@dataclass(frozen=True)
class ControlTokens:
    """Read-only component colors and logical metrics. Motion is measured in milliseconds."""

    colors: Mapping[str, str]
    metrics: Mapping[str, int]

    def color(self, key: str) -> str:
        return self.colors[key]

    def metric(self, key: str) -> int:
        return self.metrics[key]


def _progress_rail(theme: ThemeSnapshot, fill: str) -> str:
    base = rgba(theme.color("border"))[:3]
    edge = rgba(theme.color("control_border"))[:3]
    for amount in (.55, .35, .15):
        channels = [round(a + (b - a) * amount) for a, b in zip(base, edge, strict=True)]
        candidate = "#{:02x}{:02x}{:02x}".format(*channels)
        if contrast_ratio(fill, candidate) >= 3:
            return candidate
    return theme.color("border")


def resolve_controls(theme: ThemeSnapshot) -> Mapping[str, ControlTokens]:
    controls = {}
    for kind, defaults in CONTROL_COLORS.items():
        fields = theme.components.get(kind, {})
        colors = {key: theme.color(role) for key, role in defaults.items()}
        metrics = {key: theme.metrics[group][name] for key, (group, name) in CONTROL_METRICS[kind].items()}
        if kind in ("checkbox", "radio_group"):
            metrics["indicator_size"] = metrics["height"] * 2 // 3
        if kind == "combo_box":
            inherited = theme.components.get("input", {})
            for key in ("background", "foreground", "border"):
                if key in inherited:
                    colors[key] = str(inherited[key])
            if "radius" in inherited:
                metrics["radius"] = int(inherited["radius"])
            if "background" in fields or "background" in inherited:
                colors["hover"] = str(fields.get("background", colors["background"]))
        if kind == "slider":
            metrics["track_width"] *= 2
        if kind == "progress_bar":
            metrics["busy_cycle_duration"] *= 6
            colors["rail"] = _progress_rail(theme, str(fields.get("fill", colors["fill"])))
        if kind == "loading_overlay":
            card = theme.components.get("card", {})
            if isinstance(raised := card.get("raised"), str):
                colors["panel_background"] = raised
            metrics["panel_radius"] = int(card.get("radius", metrics["panel_radius"]))
            metrics["panel_width"] *= 32
            metrics["badge_size"] = max(metrics["badge_size"], theme.font_size("xl"))
            metrics["show_delay"], metrics["minimum_visible"] = 180, 300
            scrim = to_qcolor(colors["scrim"])
            scrim.setAlphaF(scrim.alphaF() * (.7 if theme.is_dark else .48))
            colors["scrim"] = scrim.name() + f"{scrim.alpha():02x}"
        if kind == "tooltip":
            metrics["maximum_width"] *= 28
            metrics["delay"] = 550
        if kind == "navigation_view":
            colors["sidebar_background"] = colors["route_background"] = "#00000000"
            metrics["sidebar_width"] *= 14
            metrics["compact_width"] += theme.space(3)
            if theme.control_style == "subtle":
                colors["selected_border"] = "#00000000"
                colors["selected_indicator"] = theme.color("accent")
                metrics["route_radius"] = theme.radius("sm")
            elif "selected_border" in fields:
                colors["selected_indicator"] = str(fields["selected_border"])
        if kind == "icon_button":
            colors["background"] = "#00000000"
        if kind == "settings_expander":
            colors["header_background"] = "#00000000"
            card = theme.components.get("card", {})
            if isinstance(background := card.get("background"), str):
                colors["panel_background"] = background
            colors["panel_border"] = str(card.get("border", colors["panel_border"]))
            metrics["panel_radius"] = int(card.get("radius", metrics["panel_radius"]))
            metrics["header_height"] += theme.space(2)
            metrics["separator_width"] = 1
        if kind == "accent_picker":
            metrics["swatch_inset"] = round(metrics["focus_width"] * 1.5)
            metrics["disabled_opacity"] = 50
        if kind == "text":
            metrics.update({f"{variant}_weight": weight for variant, (_, weight, _) in TEXT_STYLES.items()})
        if kind == "separator":
            metrics["thickness"] = 1
        for key, value in fields.items():
            if key in colors:
                colors[key] = str(value)
            elif key in metrics:
                metrics[key] = int(value)
        if theme.reduced_motion:
            if kind in ("switch", "settings_expander"):
                metrics["motion"] = 0
            if kind == "progress_bar":
                metrics["fill_duration"] = metrics["busy_cycle_duration"] = 0
        controls[kind] = ControlTokens(MappingProxyType(colors), MappingProxyType(metrics))
    return MappingProxyType(controls)
