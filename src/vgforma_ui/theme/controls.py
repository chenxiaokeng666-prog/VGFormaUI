"""Resolved values shared by control painting, sizing and stylesheets."""
from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from types import MappingProxyType
from typing import TYPE_CHECKING, Literal

from PySide6.QtGui import QColor

from vgforma_ui.theme.colors import contrast_ratio, rgba, to_qcolor

if TYPE_CHECKING:
    from vgforma_ui.theme.tokens import ThemeSnapshot

Ref = tuple[str, str]


@dataclass(frozen=True)
class Fixed:
    """A default that does not follow any theme metric. ``group`` supplies the validation bounds."""

    value: int
    group: str

    def resolve(self, metrics: Mapping[str, Mapping[str, int]]) -> int:
        return self.value


@dataclass(frozen=True)
class From:
    """A default computed from a theme metric: ``base * times // divide + plus``, never below ``at_least``."""

    group: str
    key: str
    times: float = 1
    divide: int = 1
    plus: Ref | None = None
    at_least: Ref | None = None

    def resolve(self, metrics: Mapping[str, Mapping[str, int]]) -> int:
        value = round(metrics[self.group][self.key] * self.times) // self.divide
        if self.plus is not None:
            value += metrics[self.plus[0]][self.plus[1]]
        if self.at_least is not None:
            value = max(value, metrics[self.at_least[0]][self.at_least[1]])
        return value


MetricDefault = Ref | Fixed | From


def metric_group(default: MetricDefault) -> str:
    return default[0] if isinstance(default, tuple) else default.group


TEXT_STYLES = {
    "display": ("3xl", 700, "text"),
    "title": ("2xl", 600, "text"),
    "heading": ("lg", 600, "text"),
    "body": ("base", 400, "text"),
    "caption": ("sm", 400, "muted_text"),
    "muted": ("base", 400, "muted_text"),
    "error": ("sm", 400, "danger"),
    "code": ("sm", 400, "text"),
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
    "indicator_size": From("control_height", "sm", times=2, divide=3),
}
CONTROL_COLORS = {
    "combo_box": {
        "background": "surface", "foreground": "text", "border": "control_border", "hover": "elevated",
        "focus": "focus", "disabled_background": "disabled_bg", "disabled_foreground": "disabled_text",
        "disabled_border": "disabled_bg", "popup_background": "surface", "popup_foreground": "text",
        "popup_border": "border", "shadow": "text", "option_hover": "elevated", "option_selected": "selection",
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
    "progress_ring": {
        "rail": "border", "fill": "accent", "foreground": "text",
        "disabled_rail": "disabled_bg", "disabled_fill": "control_border", "disabled_foreground": "disabled_text",
    },
    "empty_state": {"icon": "accent", "circle": "accent"},
    "loading_overlay": {
        "scrim": "overlay", "panel_background": "elevated", "panel_border": "control_border",
        "title": "text", "detail": "muted_text", "status": "muted_text", "current_step": "text",
        "badge_background": "accent", "badge_foreground": "accent_text",
    },
    "tooltip": {"background": "elevated", "foreground": "text", "border": "control_border",
                "highlight": "canvas", "shadow": "text"},
    "navigation_view": {
        "sidebar_background": "canvas", "route_background": "canvas",
        "foreground": "text", "icon": "text", "title": "text", "section": "muted_text",
        "trailing": "muted_text", "branch": "control_border",
        "disabled_foreground": "disabled_text",
        "hover": "elevated", "selected_background": "selection", "selected_foreground": "selection_text",
        "selected_border": "control_border", "selected_indicator": "control_border", "focus": "focus",
        "scrollbar_track": "canvas", "scrollbar_handle": "control_border", "scrollbar_hover": "muted_text",
        "scrollbar_pressed": "text",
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
    "popup": {"background": "surface", "border": "border", "shadow": "text"},
    "segmented_control": {
        "track": "surface", "track_border": "border", "indicator": "selection", "indicator_border": "control_border",
        "underline": "accent", "baseline": "border", "foreground": "muted_text", "hover": "elevated",
        "hover_foreground": "text", "selected_foreground": "selection_text", "underline_foreground": "text",
        "icon": "text", "focus": "focus", "disabled_foreground": "disabled_text", "disabled_background": "disabled_bg",
    },
    "status_bar": {
        "background": "surface", "border": "border", "foreground": "muted_text", "message": "text",
        "disabled_foreground": "disabled_text", "icon": "muted_text", "info": "info", "success": "success",
        "warning": "warning", "danger": "danger", "busy": "accent",
    },
    "link_button": {
        "foreground": "accent", "hover": "accent_hover", "pressed": "accent_pressed", "focus": "focus",
        "disabled_foreground": "disabled_text",
    },
    "badge": {
        "neutral": "muted_text", "accent": "accent", "info": "info", "success": "success", "warning": "warning",
        "danger": "danger", "foreground": "text", "disabled_background": "disabled_bg",
        "disabled_foreground": "disabled_text",
    },
    "info_bar": {
        "background": "surface", "info": "info", "success": "success", "warning": "warning", "danger": "danger",
    },
    "toast": {
        "background": "elevated", "border": "control_border",
        "info": "info", "success": "success", "warning": "warning", "danger": "danger",
    },
    "dialog": {"background": "elevated", "border": "control_border", "scrim": "overlay"},
    "title_bar": {
        "background": "surface", "border": "border", "foreground": "text", "inactive_foreground": "muted_text",
        "glyph": "text", "hover": "elevated", "pressed": "border", "close_hover": "danger",
        "close_pressed": "danger_hover",
    },
    "settings_section": {
        "background": "surface", "border": "border", "separator": "border",
        "tile_background": "accent", "tile_icon": "accent",
    },
    "menu": {
        "background": "surface", "border": "border", "shadow": "text", "foreground": "text", "icon": "text",
        "shortcut": "muted_text", "hover": "selection", "hover_foreground": "selection_text",
        "check": "text", "disabled_foreground": "disabled_text", "separator": "border",
    },
    "skeleton": {"background": "elevated", "highlight": "border"},
    "input": {
        "background": "surface", "foreground": "text", "border": "control_border", "hover_border": "muted_text",
        "focus": "focus", "error": "danger", "placeholder": "muted_text", "read_only_background": "canvas",
        "disabled_background": "disabled_bg", "disabled_foreground": "disabled_text", "disabled_border": "disabled_bg",
        "selection_background": "selection", "selection_foreground": "selection_text",
    },
    "search_box": {
        "background": "surface", "foreground": "text", "border": "control_border", "hover_border": "muted_text",
        "focus": "focus", "icon": "muted_text", "placeholder": "muted_text",
        "disabled_background": "disabled_bg", "disabled_foreground": "disabled_text", "disabled_border": "disabled_bg",
        "selection_background": "selection", "selection_foreground": "selection_text",
    },
    "drop_zone": {
        "background": "surface", "border": "control_border", "hover_border": "accent", "accent": "accent",
        "danger": "danger", "icon": "accent", "disabled_background": "disabled_bg", "disabled_border": "disabled_text",
    },
    "hero_surface": {
        "background": "surface", "background_end": "canvas", "glow": "accent", "accent_text": "accent",
        "border": "border",
    },
    "avatar": {"background": "selection", "foreground": "selection_text"},
    "user_card": {
        "background": "surface", "hover": "elevated", "border": "border", "foreground": "text",
        "detail": "muted_text", "icon": "muted_text", "focus": "focus", "disabled_foreground": "disabled_text",
    },
    "navigation_rail": {
        "background": "canvas", "icon": "muted_text", "hover": "elevated", "selected_background": "selection",
        "selected_foreground": "selection_text", "focus": "focus", "disabled_foreground": "disabled_text",
    },
    "card": {"background": "surface", "raised": "elevated", "border": "border", "highlight": "canvas"},
    "scrollbar": {
        "track": "surface", "handle": "control_border", "hover": "muted_text", "pressed": "text",
        "focus": "focus",
    },
    "virtual_list": {
        "background": "surface", "border": "border", "foreground": "text", "subtitle": "muted_text",
        "selected_background": "selection", "selected_foreground": "selection_text",
        "hover": "elevated", "focus": "focus", "media_background": "canvas", "media_icon": "muted_text",
    },
    "virtual_grid": {
        "background": "surface", "border": "border", "foreground": "text", "subtitle": "muted_text",
        "selected_background": "selection", "selected_foreground": "selection_text", "selected_border": "accent",
        "hover": "elevated", "focus": "focus", "well": "canvas", "placeholder": "muted_text",
        "check": "accent", "check_mark": "accent_text",
        "action_background": "surface", "action_foreground": "text", "action_border": "control_border",
    },
    "image_viewer": {
        "background": "canvas", "border": "border", "focus": "focus", "message": "muted_text",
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
        "anchor_gap": ("spacing", "1"), "shadow_size": ("spacing", "3"),
        "option_height": ("control_height", "md"), "option_padding": ("spacing", "3"),
        "option_inset": ("spacing", "1"), "option_extra_width": ("spacing", "6"),
    },
    "checkbox": _CHOICE_METRICS,
    "radio_group": {key: value for key, value in _CHOICE_METRICS.items() if key != "radius"} | {
        "group_padding": ("spacing", "2"), "group_gap": ("spacing", "1"),
        # The margin makes room for the title line, so it follows the text size.
        "title_margin": ("font_size", "base"), "title_weight": Fixed(600, "font_size"),
    },
    "switch": {
        "focus_radius": ("radius", "sm"), "height": ("control_height", "md"),
        "width": ("control_height", "md"), "padding": ("spacing", "1"), "gap": ("spacing", "3"),
        "border_width": ("border", "standard"), "focus_width": ("border", "emphasis"),
        "motion": ("motion", "normal"),
    },
    "slider": {
        "height": ("control_height", "md"), "track_width": From("border", "emphasis", times=2),
        "thumb_border_width": ("border", "standard"), "tick_width": ("border", "standard"),
        "tick_offset": ("spacing", "2"), "tick_end_offset": ("spacing", "3"),
        "focus_width": ("border", "emphasis"), "focus_radius": ("radius", "sm"),
    },
    "progress_bar": {
        "thickness_sm": ("spacing", "1"), "thickness_md": ("spacing", "2"), "thickness_lg": ("spacing", "3"),
        "radius": ("radius", "pill"), "label_gap": ("spacing", "2"),
        "fill_duration": ("motion", "normal"), "busy_cycle_duration": From("motion", "slow", times=6),
    },
    "progress_ring": {
        "diameter_sm": ("font_size", "lg"), "diameter_md": ("control_height", "md"),
        "diameter_lg": From("control_height", "lg", times=8, divide=5),
        "thickness_sm": Fixed(2, "border"), "thickness_md": Fixed(3, "border"), "thickness_lg": Fixed(5, "border"),
        "font_size": ("font_size", "sm"),
        "fill_duration": ("motion", "normal"), "busy_cycle_duration": From("motion", "slow", times=5),
    },
    "empty_state": {
        "circle_size": From("control_height", "lg", times=8, divide=5), "circle_opacity": Fixed(10, "spacing"),
        "icon_size": ("font_size", "2xl"), "icon_gap": ("spacing", "4"), "text_gap": ("spacing", "1"),
        "action_gap": ("spacing", "4"), "padding": ("spacing", "6"),
        "text_width": From("font_size", "base", times=30),
    },
    "loading_overlay": {
        "horizontal_padding": ("spacing", "3"), "vertical_padding": ("spacing", "2"),
        "panel_width": From("font_size", "base", times=32),
        "panel_padding": ("spacing", "4"), "panel_gap": ("spacing", "3"),
        "panel_radius": ("radius", "lg"), "panel_border_width": ("border", "standard"),
        "badge_size": From("control_height", "md", at_least=("font_size", "xl")), "badge_radius": ("radius", "md"),
        "show_delay": Fixed(180, "motion"), "minimum_visible": Fixed(300, "motion"),
    },
    "tooltip": {
        "border_width": ("border", "standard"), "radius": ("radius", "md"),
        "font_size": ("font_size", "sm"), "maximum_width": From("font_size", "base", times=28),
        "horizontal_padding": ("spacing", "3"), "vertical_padding": ("spacing", "2"),
        "anchor_gap": ("spacing", "1"), "delay": Fixed(550, "motion"),
        "shadow_size": ("spacing", "2"), "fade_ms": ("motion", "fast"),
    },
    "navigation_view": {
        "sidebar_width": From("font_size", "base", times=14),
        "compact_width": From("control_height", "lg", plus=("spacing", "3")),
        "layout_gap": ("spacing", "6"), "sidebar_gap": ("spacing", "2"), "header_gap": ("spacing", "2"),
        "route_gap": ("spacing", "1"), "route_height": ("control_height", "md"),
        "route_padding": ("spacing", "2"), "route_radius": ("radius", "md"),
        "route_font_size": ("font_size", "base"), "route_icon_size": ("font_size", "lg"),
        "route_icon_gap": ("spacing", "3"), "indicator_width": ("border", "emphasis"),
        "trailing_font_size": ("font_size", "sm"), "trailing_gap": ("spacing", "2"), "dot_size": ("spacing", "2"),
        "indent": ("spacing", "6"), "branch_radius": ("radius", "md"), "chevron_size": ("font_size", "base"),
        "focus_width": ("border", "emphasis"),
        "motion": ("motion", "normal"),
        "scrollbar_thickness": From("spacing", "1", plus=("border", "emphasis")),
        "scrollbar_radius": ("radius", "sm"), "scrollbar_margin": Fixed(1, "spacing"),
    },
    "icon_button": {
        "size": ("control_height", "md"), "icon_size": ("font_size", "xl"),
        "focus_width": ("border", "emphasis"), "radius": ("radius", "md"),
        "dot_size": ("spacing", "2"),
    },
    "settings_expander": {
        "panel_radius": ("radius", "lg"), "panel_border_width": ("border", "standard"),
        "header_height": From("control_height", "lg", plus=("spacing", "2")), "header_radius": ("radius", "md"),
        "header_font_size": ("font_size", "base"), "leading_padding": ("spacing", "4"),
        "trailing_padding": ("spacing", "10"), "focus_width": ("border", "emphasis"),
        "indicator_offset": ("spacing", "5"), "indicator_extent": ("spacing", "1"),
        "indicator_width": ("border", "standard"), "separator_width": Fixed(1, "border"),
        "motion": ("motion", "normal"),
    },
    "accent_picker": {
        "size": ("control_height", "lg"), "radius": ("radius", "sm"), "gap": ("spacing", "0"),
        "focus_width": ("border", "emphasis"), "swatch_inset": From("border", "emphasis", times=1.5),
        "check_width": ("border", "emphasis"), "disabled_opacity": Fixed(50, "spacing"),
    },
    "popup": {
        "radius": ("radius", "lg"), "border_width": ("border", "standard"), "padding": ("spacing", "1"),
        "anchor_gap": ("spacing", "1"), "shadow_size": ("spacing", "3"),
    },
    "segmented_control": {
        "radius": ("radius", "md"), "indicator_radius": ("radius", "sm"),
        "border_width": ("border", "standard"), "focus_width": ("border", "emphasis"),
        "height_sm": ("control_height", "sm"), "height_md": ("control_height", "md"),
        "height_lg": ("control_height", "lg"),
        "track_padding": From("spacing", "1", divide=2, plus=("border", "standard")),
        "padding": ("spacing", "4"), "gap": ("spacing", "2"), "icon_size": ("font_size", "lg"),
        "font_size": ("font_size", "base"), "selected_weight": Fixed(600, "font_size"),
        "indicator_thickness": ("border", "emphasis"), "motion": ("motion", "normal"),
    },
    "status_bar": {
        "height": ("control_height", "md"), "border_width": Fixed(1, "border"),
        "font_size": ("font_size", "sm"), "icon_size": ("font_size", "base"),
        "padding": ("spacing", "2"), "gap": ("spacing", "2"),
    },
    "link_button": {
        "radius": ("radius", "sm"), "focus_width": ("border", "emphasis"),
        "padding": ("spacing", "2"), "gap": ("spacing", "1"),
        "height_sm": ("control_height", "sm"), "height_md": ("control_height", "md"),
        "height_lg": ("control_height", "lg"),
        "font_size_sm": ("font_size", "sm"), "font_size_md": ("font_size", "base"), "font_size_lg": ("font_size", "lg"),
        "icon_size_sm": ("font_size", "base"), "icon_size_md": ("font_size", "lg"), "icon_size_lg": ("font_size", "xl"),
    },
    "badge": {
        "radius": ("radius", "pill"), "height": From("font_size", "sm", plus=("spacing", "2")),
        "padding": ("spacing", "2"), "gap": ("spacing", "2"), "dot_size": ("spacing", "2"),
        "font_size": ("font_size", "sm"), "font_weight": Fixed(600, "font_size"), "soft_opacity": Fixed(16, "spacing"),
    },
    "info_bar": {
        "radius": ("radius", "md"), "border_width": ("border", "standard"),
        "padding": ("spacing", "2"), "gap": ("spacing", "3"), "icon_size": ("font_size", "lg"),
        "tint_opacity": Fixed(8, "spacing"), "border_opacity": Fixed(40, "spacing"),
    },
    "toast": {
        "radius": ("radius", "lg"), "border_width": ("border", "standard"),
        "padding": ("spacing", "2"), "gap": ("spacing", "3"), "icon_size": ("font_size", "lg"),
        "width": From("font_size", "base", times=26), "margin": ("spacing", "4"), "stack_gap": ("spacing", "2"),
    },
    "dialog": {
        "radius": ("radius", "lg"), "border_width": ("border", "standard"),
        "padding": ("spacing", "5"), "gap": ("spacing", "4"), "margin": ("spacing", "4"),
        "width": From("font_size", "base", times=32),
    },
    "title_bar": {
        "height": ("control_height", "lg"), "button_width": From("control_height", "md", plus=("spacing", "3")),
        "border_width": Fixed(1, "border"), "glyph_size": Fixed(10, "spacing"), "glyph_width": Fixed(1, "border"),
        "icon_size": ("font_size", "lg"), "font_size": ("font_size", "sm"),
        "padding": ("spacing", "3"), "gap": ("spacing", "2"),
    },
    "skeleton": {"radius": ("radius", "md"), "motion": ("motion", "slow")},
    "settings_section": {
        "radius": ("radius", "lg"), "border_width": ("border", "standard"), "separator_width": Fixed(1, "border"),
        "heading_gap": ("spacing", "2"),
        "row_padding": ("spacing", "5"), "row_padding_vertical": ("spacing", "3"),
        "tile_size": ("control_height", "md"), "tile_radius": ("radius", "md"),
        "tile_icon_size": ("font_size", "lg"), "tile_opacity": Fixed(10, "spacing"),
    },
    "menu": {
        "radius": ("radius", "lg"), "border_width": ("border", "standard"), "padding": ("spacing", "1"),
        "shadow_size": ("spacing", "3"), "item_radius": ("radius", "sm"), "item_height": ("control_height", "md"),
        "item_padding": ("spacing", "3"), "gap": ("spacing", "2"), "icon_size": ("font_size", "lg"),
        "font_size": ("font_size", "base"), "separator_space": ("spacing", "2"),
        "separator_width": Fixed(1, "border"),
    },
    "input": {
        "radius": ("radius", "md"), "padding": ("spacing", "3"), "font_size": ("font_size", "base"),
        "border_width": ("border", "standard"), "focus_width": ("border", "emphasis"),
        "height_sm": ("control_height", "sm"), "height_md": ("control_height", "md"),
        "height_lg": ("control_height", "lg"),
    },
    "search_box": {
        "radius": ("radius", "pill"), "border_width": ("border", "standard"), "focus_width": ("border", "emphasis"),
        "gap": ("spacing", "2"), "inset": ("spacing", "1"),
        "height_sm": From("control_height", "sm", plus=("spacing", "1")),
        "height_md": From("control_height", "md", plus=("spacing", "2")),
        "height_lg": From("control_height", "lg", plus=("spacing", "4")),
        "padding_sm": ("spacing", "3"), "padding_md": ("spacing", "3"), "padding_lg": ("spacing", "5"),
        "font_size_sm": ("font_size", "sm"), "font_size_md": ("font_size", "base"), "font_size_lg": ("font_size", "lg"),
        "icon_size_sm": ("font_size", "base"), "icon_size_md": ("font_size", "lg"), "icon_size_lg": ("font_size", "xl"),
    },
    "drop_zone": {
        "radius": ("radius", "lg"), "border_width": ("border", "standard"), "active_width": ("border", "emphasis"),
        "padding": ("spacing", "6"), "gap": ("spacing", "2"), "icon_size": ("font_size", "2xl"),
        "tint_opacity": Fixed(4, "spacing"), "active_opacity": Fixed(12, "spacing"),
    },
    "hero_surface": {
        "radius": ("radius", "lg"), "border_width": ("border", "standard"),
        "padding": ("spacing", "6"), "gap": ("spacing", "6"), "glow_opacity": Fixed(13, "spacing"),
    },
    "avatar": {
        "radius": ("radius", "md"), "size_sm": From("control_height", "sm", plus=("border", "emphasis")),
        "size_md": ("control_height", "md"), "size_lg": From("control_height", "lg", plus=("spacing", "2")),
    },
    "user_card": {
        "radius": ("radius", "lg"), "padding": ("spacing", "2"), "compact_padding": ("spacing", "1"),
        "gap": ("spacing", "3"), "border_width": ("border", "standard"), "focus_width": ("border", "emphasis"),
        "font_size": ("font_size", "base"), "detail_font_size": ("font_size", "sm"),
    },
    "navigation_rail": {
        "width": From("control_height", "lg", plus=("spacing", "4")), "item_size": ("control_height", "lg"),
        "icon_size": ("font_size", "lg"), "radius": ("radius", "md"), "gap": ("spacing", "1"),
        "padding": ("spacing", "3"), "focus_width": ("border", "emphasis"), "dot_size": ("spacing", "2"),
    },
    "card": {
        "radius": ("radius", "lg"), "border_width": ("border", "standard"),
        "gap": ("spacing", "3"), "body_gap": ("spacing", "2"),
        "shadow_size": ("spacing", "3"),
    },
    "scrollbar": {
        "thickness": ("spacing", "3"), "radius": ("radius", "sm"),
        "handle_margin": From("spacing", "1", divide=2), "minimum_length": ("spacing", "6"),
        "focus_width": ("border", "emphasis"),
    },
    "virtual_list": {
        "frame_radius": ("radius", "lg"), "border_width": ("border", "standard"),
        "row_height": ("control_height", "md"), "row_radius": ("radius", "md"),
        "row_inset": ("spacing", "1"), "vertical_padding": ("spacing", "2"),
        "horizontal_padding": ("spacing", "3"), "focus_width": ("border", "standard"),
        "media_size": ("spacing", "10"), "media_radius": ("radius", "md"),
        "icon_size": ("font_size", "xl"), "caption_size": ("font_size", "sm"),
        "detail_gap": ("spacing", "2"), "badge_padding": ("spacing", "2"),
        "title_weight": Fixed(600, "font_size"),
    },
    "virtual_grid": {
        "frame_radius": ("radius", "lg"), "border_width": ("border", "standard"), "focus_width": ("border", "emphasis"),
        "gap": ("spacing", "2"), "tile_padding": ("spacing", "2"), "tile_radius": ("radius", "lg"),
        "image_radius": ("radius", "md"), "text_gap": ("spacing", "1"), "overlay_inset": ("spacing", "2"),
        "font_size": ("font_size", "base"), "caption_font_size": ("font_size", "sm"),
        "check_size": ("spacing", "6"), "action_size": ("control_height", "sm"),
    },
    "image_viewer": {
        "frame_radius": ("radius", "lg"), "border_width": ("border", "standard"), "focus_width": ("border", "emphasis"),
        "gap": ("spacing", "2"), "font_size": ("font_size", "base"),
    },
    "text": {
        **{f"{variant}_size": ("font_size", size) for variant, (size, _, _) in TEXT_STYLES.items()},
        **{f"{variant}_weight": Fixed(weight, "font_size") for variant, (_, weight, _) in TEXT_STYLES.items()},
    },
    "separator": {"thickness": Fixed(1, "border")},
    "icon": {"size": ("font_size", "xl"), "stroke_width": Fixed(2, "border")},
}
CONTROL_METRIC_BOUNDS = {
    ("slider", "track_width"): (0, 16),
    ("progress_bar", "busy_cycle_duration"): (0, 12_000),
    ("progress_ring", "busy_cycle_duration"): (0, 12_000),
    ("progress_ring", "diameter_sm"): (8, 512),
    ("progress_ring", "diameter_md"): (8, 512),
    ("progress_ring", "diameter_lg"): (8, 512),
    ("empty_state", "circle_opacity"): (0, 100),
    ("empty_state", "circle_size"): (16, 512),
    ("empty_state", "text_width"): (80, 4096),
    ("loading_overlay", "panel_width"): (80, 4096),
    ("tooltip", "maximum_width"): (32, 4096),
    ("navigation_view", "sidebar_width"): (48, 1024),
    ("navigation_view", "compact_width"): (24, 512),
    ("settings_expander", "header_height"): (16, 256),
    ("accent_picker", "swatch_inset"): (0, 64),
    ("accent_picker", "disabled_opacity"): (0, 100),
    **{("text", f"{variant}_weight"): (100, 900) for variant in TEXT_STYLES},
    ("radio_group", "title_weight"): (100, 900),
    ("segmented_control", "selected_weight"): (100, 900),
    ("badge", "font_weight"): (100, 900),
    ("virtual_list", "title_weight"): (100, 900),
    ("badge", "soft_opacity"): (0, 100),
    ("settings_section", "tile_opacity"): (0, 100),
    ("info_bar", "tint_opacity"): (0, 100),
    ("drop_zone", "tint_opacity"): (0, 100),
    ("hero_surface", "glow_opacity"): (0, 100),
    ("drop_zone", "active_opacity"): (0, 100),
    ("info_bar", "border_opacity"): (0, 100),
    ("toast", "width"): (120, 4096),
    ("dialog", "width"): (160, 4096),
}
ControlKind = Literal[
    "combo_box", "checkbox", "radio_group", "switch", "slider", "progress_bar",
    "progress_ring", "empty_state", "loading_overlay",
    "tooltip", "navigation_view", "icon_button", "settings_expander", "accent_picker", "virtual_list", "virtual_grid",
    "image_viewer",
    "text", "separator", "icon", "scrollbar", "input", "card", "popup", "menu",
    "segmented_control", "status_bar", "link_button",
    "badge", "title_bar", "settings_section", "info_bar", "toast", "dialog", "search_box",
    "drop_zone", "hero_surface", "avatar", "user_card", "navigation_rail",
]


@dataclass(frozen=True)
class ControlTokens:
    """Read-only component colors and logical metrics. Motion is measured in milliseconds."""

    colors: Mapping[str, str]
    metrics: Mapping[str, int]
    #: Gradient stops for the few surface colours that accept them. ``colors`` holds the first stop.
    fills: Mapping[str, tuple[str, ...]] = field(default_factory=lambda: MappingProxyType({}))

    def color(self, key: str) -> str:
        return self.colors[key]

    def metric(self, key: str) -> int:
        return self.metrics[key]


def state_color(theme: ThemeSnapshot, base: str, factor: int) -> str:
    """Shift a fill for hover or pressed: lighter in dark mode, darker in light mode. Alpha is kept."""
    color = to_qcolor(base)
    if factor != 100:
        color = color.lighter(factor) if theme.is_dark else color.darker(factor)
    # Qt puts alpha first. Theme literals and the QSS conversion use alpha last.
    return color.name(QColor.NameFormat.HexRgb) + (f"{color.alpha():02x}" if color.alpha() != 255 else "")


def ink_on(background: str) -> str:
    return max(("#FFFFFF", "#000000"), key=lambda x: contrast_ratio(x, background))


BUTTON_VARIANTS = ("primary", "secondary", "outline", "ghost", "danger", "soft")
CLEAR = "#00000000"
_FILLED = ("primary", "danger")

# (background, foreground, border) for rest, hover and pressed, as semantic roles. None is transparent.
_BUTTON_ROLES: dict[str, tuple[tuple[str | None, str, str | None], ...]] = {
    "primary": (("accent", "accent_text", "accent"), ("accent_hover", "accent_text", "accent_hover"),
                ("accent_pressed", "accent_text", "accent_pressed")),
    "soft": (("selection", "selection_text", "selection"), ("elevated", "text", "control_border"),
             ("border", "text", "control_border")),
    "secondary": (("elevated", "text", "elevated"), ("border", "text", "border"),
                  ("border", "text", "control_border")),
    "outline": ((None, "text", "control_border"), ("elevated", "text", "control_border"),
                ("border", "text", "control_border")),
    "ghost": ((None, "text", None), ("elevated", "text", None), ("border", "text", None)),
    "danger": (("danger", "danger_text", "danger"), ("danger_hover", "danger_text", "danger_hover"),
               ("danger_hover", "danger_text", "text")),
}
BUTTON_COLORS = (
    "background", "foreground", "border", "border_bottom", "hover", "hover_foreground", "hover_border",
    "pressed", "pressed_foreground", "pressed_border", "focus", "checked_background", "checked_foreground",
    "disabled_background", "disabled_foreground", "disabled_border",
)
BUTTON_METRICS: dict[str, MetricDefault] = {
    "radius": ("radius", "md"), "border_width": ("border", "standard"), "focus_width": ("border", "emphasis"),
    "font_weight": Fixed(600, "font_size"),
    "padding_sm": ("spacing", "3"), "padding_md": ("spacing", "4"), "padding_lg": ("spacing", "5"),
    "font_size_sm": ("font_size", "sm"), "font_size_md": ("font_size", "base"), "font_size_lg": ("font_size", "lg"),
    "height_sm": ("control_height", "sm"), "height_md": ("control_height", "md"),
    "height_lg": ("control_height", "lg"), "icon_gap": ("spacing", "2"),
}


def _default_metrics(theme: ThemeSnapshot, table: Mapping[str, MetricDefault]) -> dict[str, int]:
    return {
        key: theme.metrics[spec[0]][spec[1]] if isinstance(spec, tuple) else spec.resolve(theme.metrics)
        for key, spec in table.items()
    }


def button_defaults(theme: ThemeSnapshot) -> dict[str, int]:
    """Button metrics before any per-variant override."""
    return _default_metrics(theme, BUTTON_METRICS) | {"font_weight": theme.button_weight}


def _resolve_button(theme: ThemeSnapshot, variant: str) -> ControlTokens:
    fields = theme.components.get(f"button.{variant}", {})

    def role(name: str | None) -> str:
        return CLEAR if name is None else theme.color(name)

    rest, hover, pressed = _BUTTON_ROLES.get(variant, _BUTTON_ROLES["secondary"])
    metrics = button_defaults(theme)
    ghost = variant == "ghost"
    colors = {
        "background": role(rest[0]), "foreground": role(rest[1]), "border": role(rest[2]),
        "hover": role(hover[0]), "hover_foreground": role(hover[1]), "hover_border": role(hover[2]),
        "pressed": role(pressed[0]), "pressed_foreground": role(pressed[1]), "pressed_border": role(pressed[2]),
        "focus": theme.color("text" if variant in _FILLED else "focus"),
        "checked_background": theme.color("selection"), "checked_foreground": theme.color("selection_text"),
        "disabled_background": CLEAR if ghost else theme.color("disabled_bg"),
        "disabled_foreground": theme.color("disabled_text"),
        "disabled_border": CLEAR if ghost else theme.color("disabled_bg"),
    }
    colors["border_bottom"] = colors["border"]
    if theme.control_style == "subtle" and variant == "secondary":
        colors.update(background=theme.color("surface"), border=theme.color("border"),
                      border_bottom=theme.color("control_border"),
                      hover=theme.color("elevated"), pressed=theme.color("selection"))
        metrics["font_weight"] = 400
    if "background" in fields:
        background = str(fields["background"])
        colors.update(background=background, border=background, border_bottom=background,
                      foreground=ink_on(background))
    for state, factor in (("hover", 108), ("pressed", 116)):
        if state in fields or "background" in fields:
            fill = str(fields[state]) if state in fields else state_color(theme, str(fields["background"]), factor)
            colors[state] = fill
            colors[f"{state}_foreground"] = str(fields.get("foreground", ink_on(fill)))
    for state in ("hover", "pressed"):
        if "foreground" in fields:
            colors[f"{state}_foreground"] = str(fields["foreground"])
        if "border" in fields:
            colors[f"{state}_border"] = str(fields["border"])
        elif "background" in fields:
            colors[f"{state}_border"] = colors[state]
    if "border" in fields:
        colors["border_bottom"] = str(fields["border"])
    for key, value in fields.items():
        if key in metrics:
            metrics[key] = int(value)
        elif key in colors:
            colors[key] = str(value)
    return ControlTokens(MappingProxyType(colors), MappingProxyType(metrics))


def _hover_over(background: str, foreground: str) -> str:
    """A hover fill for a themed background: a small step towards the text colour, keeping the alpha."""
    r, g, b, alpha = rgba(background)
    ink = rgba(foreground)[:3]
    if alpha == 0:
        return "#{:02x}{:02x}{:02x}14".format(*ink)
    mixed = [round(a + (z - a) * .08) for a, z in zip((r, g, b), ink, strict=True)]
    return "#{:02x}{:02x}{:02x}".format(*mixed) + (f"{alpha:02x}" if alpha != 255 else "")


def _progress_rail(theme: ThemeSnapshot, fill: str) -> str:
    base = rgba(theme.color("border"))[:3]
    edge = rgba(theme.color("control_border"))[:3]
    for amount in (.55, .35, .15):
        channels = [round(a + (b - a) * amount) for a, b in zip(base, edge, strict=True)]
        candidate = "#{:02x}{:02x}{:02x}".format(*channels)
        if contrast_ratio(fill, candidate) >= 3:
            return candidate
    if contrast_ratio(fill, theme.color("border")) < 3:
        # Themes with strong borders, such as high contrast: lighten the rail towards the surface instead.
        surface = rgba(theme.color("surface"))[:3]
        for amount in (.45, .35, .25, .15):
            channels = [round(a + (b - a) * amount) for a, b in zip(surface, edge, strict=True)]
            candidate = "#{:02x}{:02x}{:02x}".format(*channels)
            if contrast_ratio(fill, candidate) >= 3:
                return candidate
    return theme.color("border")


def resolve_controls(theme: ThemeSnapshot) -> Mapping[str, ControlTokens]:
    controls = {}
    for kind, defaults in CONTROL_COLORS.items():
        fields = theme.components.get(kind, {})
        colors = {key: theme.color(role) for key, role in defaults.items()}
        metrics = _default_metrics(theme, CONTROL_METRICS[kind])
        fills: dict[str, tuple[str, ...]] = {}
        if kind == "combo_box":
            inherited = theme.components.get("input", {})
            for key in ("background", "foreground", "border"):
                if key in inherited:
                    colors[key] = str(inherited[key])
            if "radius" in inherited:
                metrics["radius"] = int(inherited["radius"])
            if "background" in fields or "background" in inherited:
                colors["hover"] = _hover_over(
                    str(fields.get("background", colors["background"])),
                    str(fields.get("foreground", colors["foreground"])),
                )
        if kind in ("progress_bar", "progress_ring"):
            colors["rail"] = _progress_rail(theme, str(fields.get("fill", colors["fill"])))
        if kind == "loading_overlay":
            card = theme.components.get("card", {})
            if isinstance(raised := card.get("raised"), str):
                colors["panel_background"] = raised
            metrics["panel_radius"] = int(card.get("radius", metrics["panel_radius"]))
            scrim = to_qcolor(colors["scrim"])
            scrim.setAlphaF(scrim.alphaF() * (.7 if theme.is_dark else .48))
            colors["scrim"] = scrim.name() + f"{scrim.alpha():02x}"
        if kind == "dialog":
            scrim = to_qcolor(colors["scrim"])
            scrim.setAlphaF(scrim.alphaF() * (.7 if theme.is_dark else .48))
            colors["scrim"] = scrim.name() + f"{scrim.alpha():02x}"
        if kind == "navigation_view":
            colors["sidebar_background"] = colors["route_background"] = colors["scrollbar_track"] = "#00000000"
            if theme.control_style == "subtle":
                colors["selected_border"] = "#00000000"
                colors["selected_indicator"] = theme.color("accent")
                metrics["route_radius"] = theme.radius("sm")
            elif "selected_border" in fields:
                colors["selected_indicator"] = str(fields["selected_border"])
        if kind == "icon_button":
            colors["background"] = "#00000000"
        if kind == "hero_surface" and (theme.high_contrast or theme.theme_id == "high-contrast"):
            colors["background_end"] = colors["background"]
            metrics["glow_opacity"] = 0
        if kind == "info_bar" and (theme.high_contrast or theme.theme_id == "high-contrast"):
            metrics["border_opacity"] = 100
        if kind in ("popup", "menu", "combo_box", "tooltip"):
            # No semantic role is a shadow colour.
            colors["shadow"] = "#00000050" if theme.is_dark else "#00000024"
        if kind == "icon":
            if theme.density == "compact":
                metrics["size"] = max(12, round(metrics["size"] * 0.85))
                metrics["stroke_width"] = 1
            elif theme.density == "comfortable":
                metrics["size"] = round(metrics["size"] * 1.15)
                metrics["stroke_width"] = 2
        if kind == "settings_expander":
            colors["header_background"] = "#00000000"
            card = theme.components.get("card", {})
            if isinstance(background := card.get("background"), str):
                colors["panel_background"] = background
            colors["panel_border"] = str(card.get("border", colors["panel_border"]))
            metrics["panel_radius"] = int(card.get("radius", metrics["panel_radius"]))
        for key, value in fields.items():
            if key in colors and isinstance(value, tuple):
                fills[key], colors[key] = value, value[0]
            elif key in colors:
                colors[key] = str(value)
            elif key in metrics:
                metrics[key] = int(value)
        if theme.reduced_motion:
            if kind in ("switch", "settings_expander", "navigation_view", "segmented_control"):
                metrics["motion"] = 0
            if kind in ("progress_bar", "progress_ring"):
                metrics["fill_duration"] = metrics["busy_cycle_duration"] = 0
        controls[kind] = ControlTokens(MappingProxyType(colors), MappingProxyType(metrics), MappingProxyType(fills))
    custom = tuple(key[7:] for key in theme.components if key.startswith("button."))
    for variant in dict.fromkeys(BUTTON_VARIANTS + custom):
        controls[f"button.{variant}"] = _resolve_button(theme, variant)
    return MappingProxyType(controls)
