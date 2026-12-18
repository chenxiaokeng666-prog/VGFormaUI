"""``style=`` and ``look=`` for the components that draw themselves from ``theme.control(kind)``. Internal.

Each entry in ``SPECS`` maps the shared style vocabulary onto one control's existing tokens. ``@styleable`` adds the
public API to the class, and ``tokens(widget, kind)`` is what the component reads instead of ``theme.control(kind)``.
Parts of a control that are drawn by the application style sheet get the same rules, rebuilt from the merged tokens
and scoped to that one widget.

Card, Button and ProgressRing predate this and have their own wiring on top of the same ``_style`` resolver.
"""
from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from functools import wraps
from types import MappingProxyType

from PySide6.QtCore import QEvent
from PySide6.QtWidgets import QWidget

from vgforma_ui.components import _style
from vgforma_ui.components._base import repolish
from vgforma_ui.styles.qss import build_stylesheet
from vgforma_ui.theme.colors import rgba
from vgforma_ui.theme.controls import TEXT_STYLES, ControlTokens, _progress_rail, ink_on, state_color
from vgforma_ui.theme.manager import current_theme, on_theme_changed
from vgforma_ui.theme.tokens import SIZES, ThemeSnapshot

Fields = Mapping[str, tuple[str, ...]]
Derive = Callable[[ThemeSnapshot, str], str]


def _hover(theme: ThemeSnapshot, color: str) -> str:
    return _shift(theme, color, 108, 20)


def _pressed(theme: ThemeSnapshot, color: str) -> str:
    return _shift(theme, color, 116, 40)


def _shift(theme: ThemeSnapshot, color: str, factor: int, extra: int) -> str:
    r, g, b, alpha = rgba(color)
    if alpha == 255:
        return state_color(theme, color, factor)
    if alpha == 0:
        r, g, b, _ = rgba(theme.color("text"))
    return f"#{r:02x}{g:02x}{b:02x}{min(255, alpha + extra):02x}"


def _readable(theme: ThemeSnapshot, color: str) -> str:
    return _style.readable_on(color, theme)


def _ink(theme: ThemeSnapshot, color: str) -> str:
    return ink_on(_style.composite(color, theme.color("surface")))


def _same(theme: ThemeSnapshot, color: str) -> str:
    return color


@dataclass(frozen=True)
class Spec:
    kind: str
    colors: Fields = field(default_factory=dict)
    sizes: Fields = field(default_factory=dict)
    states: Mapping[str, Fields] = field(default_factory=dict)
    #: For a colour key, tokens that are worked out from it unless the style sets them.
    derive: Mapping[str, Mapping[str, Derive]] = field(default_factory=dict)
    #: Markers of the application style sheet's rules for this control, on the widget itself...
    own_rules: tuple[str, ...] = ()
    #: ...and on widgets inside it.
    inner_rules: tuple[str, ...] = ()
    #: The label takes the text colour of a styled surface around it.
    ambient: bool = False
    #: A `background` on this component recolours the Text inside it.
    surface: bool = False
    #: The metric holding the control's height, to cap `radius` at half of it. ``{size}`` is the control's size.
    height: str = ""


def _f(**fields: str) -> Fields:
    return {key: tuple(value.split()) for key, value in fields.items()}


def _each(prefix: str) -> str:
    return " ".join(f"{prefix}_{size}" for size in SIZES)


_CHECKED = {"checked_hover": _hover, "checked_pressed": _pressed, "checked_foreground": _ink}
_UNCHECKED = {"hover": _hover, "pressed": _hover}
_CHOICE_STATES = {
    "hover": _f(background="hover", fill="checked_hover"),
    "pressed": _f(background="pressed", fill="checked_pressed"),
    "focus": _f(border="focus"),
    "disabled": _f(background="disabled_background", border="disabled_border", foreground="disabled_foreground"),
}
_TEXT_COLORS = " ".join(f"{name}_foreground" for name in TEXT_STYLES if name != "error")

SPECS: dict[str, Spec] = {
    "AccentPicker": Spec(
        "accent_picker", colors=_f(border="focus"), sizes=_f(radius="radius", gap="gap", size="size"),
    ),
    "Avatar": Spec(
        "avatar", colors=_f(background="background", foreground="foreground"), sizes=_f(radius="radius"),
        derive={"background": {"foreground": _ink}},
    ),
    "Badge": Spec(
        "badge", colors=_f(fill="neutral accent info success warning danger", foreground="foreground"),
        sizes=_f(radius="radius", padding="padding", gap="gap", font_size="font_size"),
        states={"disabled": _f(background="disabled_background", foreground="disabled_foreground")},
    ),
    "Checkbox": Spec(
        "checkbox", ambient=True, own_rules=('QCheckBox[vgf="choice"]',),
        colors=_f(background="background", border="border", fill="checked_background", foreground="foreground"),
        sizes=_f(radius="radius", border_width="border_width", padding="padding", gap="gap"),
        states=_CHOICE_STATES, derive={"background": _UNCHECKED, "fill": _CHECKED},
    ),
    "ComboBox": Spec(
        "combo_box", height="height",
        colors=_f(background="background popup_background", foreground="foreground popup_foreground",
                  border="border popup_border", fill="option_marker"),
        sizes=_f(radius="radius", border_width="border_width", padding="padding", gap="gap", font_size="font_size"),
        states={"hover": _f(background="hover"), "focus": _f(border="focus"),
                "disabled": _f(background="disabled_background", foreground="disabled_foreground",
                               border="disabled_border")},
        derive={"background": {"hover": _hover, "foreground": _readable, "popup_foreground": _readable}},
    ),
    "ContentDialog": Spec(
        "dialog", surface=True, colors=_f(background="background", border="border"),
        sizes=_f(radius="radius", border_width="border_width", padding="padding", gap="gap"),
    ),
    "DropZone": Spec(
        "drop_zone", surface=True,
        colors=_f(background="background", border="border", fill="accent icon hover_border"),
        sizes=_f(radius="radius", border_width="border_width", padding="padding", gap="gap"),
        states={"hover": _f(border="hover_border"),
                "disabled": _f(background="disabled_background", border="disabled_border")},
    ),
    "EmptyState": Spec(
        "empty_state", colors=_f(fill="icon circle"), sizes=_f(padding="padding", gap="action_gap"),
    ),
    "HeroSurface": Spec(
        "hero_surface", surface=True,
        colors=_f(background="background background_end", border="border", fill="glow accent_text"),
        sizes=_f(radius="radius", border_width="border_width", padding="padding", gap="gap"),
    ),
    "Icon": Spec(
        "icon", colors=_f(foreground="foreground"), sizes=_f(size="size"),
        states={"disabled": _f(foreground="disabled_foreground")},
    ),
    "IconButton": Spec(
        "icon_button", height="size", own_rules=('QToolButton[vgf="icon-button"]',),
        colors=_f(background="background", foreground="icon"), sizes=_f(radius="radius", size="size"),
        states={"hover": _f(background="hover"), "pressed": _f(background="pressed"),
                "checked": _f(background="checked", border="checked_border"), "focus": _f(border="focus"),
                "disabled": _f(background="disabled_background", foreground="disabled_icon")},
        derive={"background": {"hover": _hover, "pressed": _pressed, "checked": _pressed, "icon": _readable}},
    ),
    "InfoBar": Spec(
        "info_bar", surface=True, colors=_f(background="background", fill="info success warning danger"),
        sizes=_f(radius="radius", border_width="border_width", padding="padding", gap="gap"),
    ),
    "LinkButton": Spec(
        "link_button", colors=_f(foreground="foreground"),
        sizes={"radius": ("radius",), "padding": ("padding",), "gap": ("gap",),
               "font_size": tuple(_each("font_size").split())},
        states={"hover": _f(foreground="hover"), "pressed": _f(foreground="pressed"), "focus": _f(border="focus"),
                "disabled": _f(foreground="disabled_foreground")},
        derive={"foreground": {"hover": _hover, "pressed": _pressed}},
    ),
    "LoadingOverlay": Spec(
        "loading_overlay",
        inner_rules=('[vgf_loading_panel="true"]', '[vgf_loading_part=', '[vgf_loading_step=', '[vgf="loading-icon"]'),
        colors=_f(background="panel_background", border="panel_border", fill="badge_background",
                  foreground="title detail status current_step"),
        sizes=_f(radius="panel_radius", border_width="panel_border_width", padding="panel_padding", gap="panel_gap"),
        derive={"background": {"title": _readable, "detail": _readable, "status": _readable,
                               "current_step": _readable},
                "fill": {"badge_foreground": _ink}},
    ),
    "Menu": Spec(
        "menu",
        colors=_f(background="background", foreground="foreground icon check shortcut", border="border", fill="hover"),
        sizes=_f(radius="radius", border_width="border_width"),
        states={"hover": _f(background="hover", foreground="hover_foreground"),
                "disabled": _f(foreground="disabled_foreground")},
        derive={"background": {"foreground": _readable, "icon": _readable, "check": _readable, "shortcut": _readable},
                "fill": {"hover_foreground": _readable}},
    ),
    "NavigationRail": Spec(
        "navigation_rail",
        colors=_f(background="background", foreground="icon", fill="selected_background"),
        sizes=_f(radius="radius", gap="gap", padding="padding"),
        states={"hover": _f(background="hover"),
                "checked": _f(background="selected_background", foreground="selected_foreground"),
                "focus": _f(border="focus"), "disabled": _f(foreground="disabled_foreground")},
        derive={"background": {"icon": _readable}, "fill": {"selected_foreground": _readable}},
    ),
    "NavigationView": Spec(
        "navigation_view",
        inner_rules=('[vgf="route"]', '[vgf="navigation-sidebar"]', '[vgf_navigation_label='),
        colors=_f(background="sidebar_background", foreground="foreground icon title section trailing",
                  fill="selected_background selected_indicator"),
        sizes=_f(radius="route_radius", font_size="route_font_size", gap="route_gap"),
        states={"hover": _f(background="hover"),
                "checked": _f(background="selected_background", foreground="selected_foreground"),
                "focus": _f(border="focus"), "disabled": _f(foreground="disabled_foreground")},
        derive={"background": {"foreground": _readable, "icon": _readable, "title": _readable, "section": _readable,
                               "trailing": _readable},
                "fill": {"selected_foreground": _readable}},
    ),
    "ProgressBar": Spec(
        "progress_bar", colors=_f(fill="fill", rail="rail", foreground="foreground"),
        sizes={"radius": ("radius",), "thickness": tuple(_each("thickness").split())},
        states={"disabled": _f(fill="disabled_fill", rail="disabled_rail", foreground="disabled_foreground")},
        derive={"fill": {"rail": _progress_rail}},
    ),
    "RadioGroup": Spec(
        "radio_group", ambient=True,
        own_rules=('QGroupBox[vgf="radio-group"]',), inner_rules=('QRadioButton[vgf="choice"]',),
        colors=_f(background="background", border="border", fill="checked_background", foreground="foreground title"),
        sizes=_f(border_width="border_width", padding="group_padding", gap="group_gap"),
        states=_CHOICE_STATES, derive={"background": _UNCHECKED, "fill": _CHECKED},
    ),
    "SearchBox": Spec(
        "search_box", own_rules=('QLineEdit[vgf="search"]',),
        colors=_f(background="background", foreground="foreground", border="border"),
        sizes={"radius": ("radius",), "border_width": ("border_width",), "gap": ("gap",),
               "font_size": tuple(_each("font_size").split())},
        states={"hover": _f(border="hover_border"), "focus": _f(border="focus"),
                "disabled": _f(background="disabled_background", foreground="disabled_foreground",
                               border="disabled_border")},
        derive={"background": {"foreground": _readable, "placeholder": _readable, "icon": _readable},
                "border": {"hover_border": _same}},
    ),
    "SegmentedControl": Spec(
        "segmented_control", height="height_{size}",
        colors=_f(background="track", border="track_border", fill="indicator indicator_border underline",
                  foreground="foreground"),
        sizes=_f(radius="radius indicator_radius", border_width="border_width", padding="padding", gap="gap",
                 font_size="font_size"),
        states={"hover": _f(background="hover", foreground="hover_foreground"), "focus": _f(border="focus"),
                "disabled": _f(background="disabled_background", foreground="disabled_foreground")},
        derive={"background": {"hover": _hover, "foreground": _readable, "hover_foreground": _readable},
                "fill": {"selected_foreground": _readable}},
    ),
    "Separator": Spec(
        "separator", own_rules=('QFrame[vgf="separator"]',), colors=_f(fill="color"), sizes=_f(thickness="thickness"),
    ),
    "Skeleton": Spec(
        "skeleton", colors=_f(background="background", border="highlight"), sizes=_f(radius="radius"),
    ),
    "SettingsExpander": Spec(
        "settings_expander", surface=True,
        own_rules=('[vgf_settings_expander="true"]',),
        inner_rules=('QPushButton[vgf="disclosure"]', '[vgf="settings-expander-outline"]',
                     '[vgf_expander_separator="true"]'),
        colors=_f(background="panel_background", border="panel_border separator", foreground="foreground indicator"),
        sizes=_f(radius="panel_radius", border_width="panel_border_width", font_size="header_font_size"),
        states={"hover": _f(background="hover"), "focus": _f(border="focus"),
                "disabled": _f(foreground="disabled_foreground")},
        derive={"background": {"hover": _hover, "foreground": _readable, "indicator": _readable}},
    ),
    "SettingsSection": Spec(
        "settings_section", surface=True,
        colors=_f(background="background", border="border separator", fill="tile_background tile_icon"),
        sizes=_f(radius="radius", border_width="border_width", padding="row_padding", gap="heading_gap"),
    ),
    "Slider": Spec(
        "slider",
        colors=_f(fill="fill", rail="rail tick", thumb="thumb_background", border="thumb_border",
                  foreground="foreground"),
        sizes=_f(thickness="track_width"),
        states={"hover": _f(fill="hover"), "pressed": _f(fill="pressed"), "focus": _f(border="focus"),
                "disabled": _f(fill="disabled_fill")},
        derive={"fill": {"hover": _hover, "pressed": _pressed}},
    ),
    "StatusBar": Spec(
        "status_bar", colors=_f(background="background", border="border", foreground="foreground message icon"),
        sizes=_f(font_size="font_size", padding="padding", gap="gap"),
        states={"disabled": _f(foreground="disabled_foreground")},
        derive={"background": {"foreground": _readable, "message": _readable, "icon": _readable}},
    ),
    "Switch": Spec(
        "switch", ambient=True,
        colors=_f(background="background", border="border", fill="checked_background", foreground="foreground",
                  thumb="thumb active_thumb"),
        sizes=_f(border_width="border_width", padding="padding", gap="gap"),
        states=_CHOICE_STATES, derive={"background": _UNCHECKED, "fill": _CHECKED},
    ),
    "Text": Spec(
        "text", colors=_f(foreground=_TEXT_COLORS),
        sizes={"font_size": tuple(f"{name}_size" for name in TEXT_STYLES)},
    ),
    "TextInput": Spec(
        "input", height="height_{size}", own_rules=('QLineEdit[vgf="input"]',),
        colors=_f(background="background read_only_background", foreground="foreground", border="border"),
        sizes=_f(radius="radius", border_width="border_width", padding="padding", font_size="font_size"),
        states={"hover": _f(border="hover_border"), "focus": _f(border="focus"),
                "disabled": _f(background="disabled_background", foreground="disabled_foreground",
                               border="disabled_border")},
        derive={"background": {"foreground": _readable, "placeholder": _readable},
                "border": {"hover_border": _same}},
    ),
    "PasswordInput": Spec(
        "input", height="height_{size}", own_rules=('QLineEdit[vgf="input"]',),
        colors=_f(background="background read_only_background", foreground="foreground", border="border"),
        sizes=_f(radius="radius", border_width="border_width", padding="padding", font_size="font_size"),
        states={"hover": _f(border="hover_border"), "focus": _f(border="focus"),
                "disabled": _f(background="disabled_background", foreground="disabled_foreground",
                               border="disabled_border")},
        derive={"background": {"foreground": _readable, "placeholder": _readable},
                "border": {"hover_border": _same}},
    ),
    "NumberBox": Spec(
        "input", height="height_{size}", inner_rules=('QLineEdit[vgf="input"]',),
        colors=_f(background="background read_only_background", foreground="foreground", border="border"),
        sizes=_f(radius="radius", border_width="border_width", padding="padding", font_size="font_size"),
        states={"hover": _f(border="hover_border"), "focus": _f(border="focus"),
                "disabled": _f(background="disabled_background", foreground="disabled_foreground",
                               border="disabled_border")},
        derive={"background": {"foreground": _readable, "placeholder": _readable},
                "border": {"hover_border": _same}},
    ),
    "PathInput": Spec(
        "input", height="height_{size}", inner_rules=('QLineEdit[vgf="input"]',),
        colors=_f(background="background read_only_background", foreground="foreground", border="border"),
        sizes=_f(radius="radius", border_width="border_width", padding="padding", font_size="font_size"),
        states={"hover": _f(border="hover_border"), "focus": _f(border="focus"),
                "disabled": _f(background="disabled_background", foreground="disabled_foreground",
                               border="disabled_border")},
        derive={"background": {"foreground": _readable, "placeholder": _readable},
                "border": {"hover_border": _same}},
    ),
    "TextArea": Spec(
        "input", surface=True, own_rules=('QPlainTextEdit[vgf="input"]',),
        colors=_f(background="background read_only_background", foreground="foreground", border="border"),
        sizes=_f(radius="radius", border_width="border_width", padding="padding", font_size="font_size"),
        states={"hover": _f(border="hover_border"), "focus": _f(border="focus"),
                "disabled": _f(background="disabled_background", foreground="disabled_foreground",
                               border="disabled_border")},
        derive={"background": {"foreground": _readable, "placeholder": _readable},
                "border": {"hover_border": _same}},
    ),
    "ScrollArea": Spec(
        "scrollbar", own_rules=('QScrollBar[vgf="scrollbar"]',),
        colors=_f(background="track", fill="handle"),
        sizes=_f(radius="radius", thickness="thickness"),
        states={"hover": _f(fill="hover"), "pressed": _f(fill="pressed"), "focus": _f(border="focus")},
        derive={"fill": {"hover": _hover, "pressed": _pressed}},
    ),
    "UserCard": Spec(
        "user_card",
        colors=_f(background="background", border="border", foreground="foreground detail icon"),
        sizes=_f(radius="radius", border_width="border_width", padding="padding", gap="gap", font_size="font_size"),
        states={"hover": _f(background="hover"), "focus": _f(border="focus"),
                "disabled": _f(foreground="disabled_foreground")},
        derive={"background": {"hover": _hover, "foreground": _readable, "detail": _readable, "icon": _readable}},
    ),
    "TitleBar": Spec(
        "title_bar",
        colors=_f(background="background", border="border", foreground="foreground inactive_foreground glyph"),
        sizes=_f(font_size="font_size", padding="padding", gap="gap"),
        states={"hover": _f(background="hover"), "pressed": _f(background="pressed")},
        derive={"background": {"hover": _hover, "pressed": _pressed, "foreground": _readable,
                               "inactive_foreground": _readable, "glyph": _readable}},
    ),
    "Toast": Spec(
        "toast", surface=True,
        colors=_f(background="background", border="border", fill="info success warning danger"),
        sizes=_f(radius="radius", border_width="border_width", padding="padding", gap="gap"),
    ),
    "Tooltip": Spec(
        "tooltip", own_rules=('QLabel[vgf="tooltip"]',),
        colors=_f(background="background", foreground="foreground", border="border"),
        sizes=_f(radius="radius", border_width="border_width", font_size="font_size", padding="horizontal_padding"),
        derive={"background": {"foreground": _readable}},
    ),
    "VirtualGrid": Spec(
        "virtual_grid", own_rules=('QListView[vgf="grid"]',),
        colors=_f(background="background", foreground="foreground subtitle", border="border",
                  fill="selected_background"),
        sizes=_f(radius="frame_radius", border_width="border_width", gap="gap", padding="tile_padding",
                 font_size="font_size"),
        states={"hover": _f(background="hover"), "focus": _f(border="focus")},
        derive={"background": {"hover": _hover, "foreground": _readable, "subtitle": _readable},
                "fill": {"selected_foreground": _readable}},
    ),
    "ImageViewer": Spec(
        "image_viewer", colors=_f(background="background", foreground="message", border="border"),
        sizes=_f(radius="frame_radius", border_width="border_width", gap="gap", font_size="font_size"),
        states={"focus": _f(border="focus")}, derive={"background": {"message": _readable}},
    ),
    "VirtualList": Spec(
        "virtual_list", own_rules=('QListView[vgf="list"]',),
        colors=_f(background="background", foreground="foreground subtitle", border="border",
                  fill="selected_background"),
        sizes=_f(radius="frame_radius", border_width="border_width"),
        states={"hover": _f(background="hover"), "focus": _f(border="focus")},
        derive={"background": {"hover": _hover, "foreground": _readable, "subtitle": _readable},
                "fill": {"selected_foreground": _readable}},
    ),
}


def _schema(name: str, spec: Spec) -> _style.StyleSchema:
    state_only = {key for fields in spec.states.values() for key in fields}
    effects = {"shadow", "opacity"}
    keys = set(spec.colors) | set(spec.sizes) | state_only | effects
    return _style.StyleSchema(
        name, keys, {state: tuple(fields) for state, fields in spec.states.items()},
        resting=tuple(effects), top_level=set(spec.colors) | set(spec.sizes) | effects,
        derives={key: tuple(k for k in ("foreground",) if key in ("background", "fill") and k in spec.colors)
                 for key in spec.colors},
    )


# ---- reading the merged tokens ----------------------------------------------------------------------------------

def tokens(widget: object, kind: str, theme: ThemeSnapshot | None = None) -> ControlTokens:
    """``theme.control(kind)``, with the style of the component ``widget`` is, or is a part of."""
    theme = theme or current_theme()
    current = widget
    while current is not None:
        current = getattr(current, "_vgf_owner", current)
        spec = getattr(current, "_vgf_spec", None)
        if spec is not None and spec.kind == kind:
            return _merged(current, spec, theme)
        current = current.parentWidget() if isinstance(current, QWidget) else None
    return theme.control(kind)


def _merged(owner: object, spec: Spec, theme: ThemeSnapshot) -> ControlTokens:
    style: _style.WidgetStyle = owner._overrides
    base = theme.control(spec.kind)
    if not style:
        return base
    rest = style.values(theme)
    cached = owner.__dict__.get("_vgf_tokens")
    if cached is not None and cached[0] is rest:
        return cached[1]
    colors, metrics, fills = dict(base.colors), dict(base.metrics), dict(base.fills)
    changed: dict[str, str] = {}
    for key, value in rest.items():
        for name, derive in spec.derive.get(key, {}).items():
            changed[name] = derive(theme, str(value))
    for key, value in rest.items():
        for name in spec.colors.get(key, ()):
            if isinstance(value, tuple):
                fills[name] = value
                changed[name] = value[0]
            else:
                changed[name] = str(value)
        for name in spec.sizes.get(key, ()):
            metrics[name] = int(value)
    for state, fields in spec.states.items():
        for key, value in style.values(theme, state).items():
            for name in fields.get(key, ()):
                changed[name] = str(value)
    if spec.height and "radius" in rest:
        # Qt draws square corners, or an ellipse, when the radius is more than half the height. 999 means a pill.
        half = metrics[spec.height.format(size=getattr(owner, "_size", "md"))] // 2
        for name in spec.sizes["radius"]:
            metrics[name] = min(metrics[name], half)
        if "indicator_radius" in metrics:
            metrics["indicator_radius"] = min(metrics["indicator_radius"], max(0, half - metrics["track_padding"]))
    for name, value in changed.items():
        colors[name] = value
        if name not in fills:
            fills.pop(name, None)
    result = ControlTokens(MappingProxyType(colors), MappingProxyType(metrics), MappingProxyType(fills))
    owner.__dict__["_vgf_tokens"] = (rest, result)
    return result


class _Scoped:
    """A theme snapshot in which one control's tokens are replaced, for rebuilding its style sheet rules."""

    def __init__(self, theme: ThemeSnapshot, kind: str, merged: ControlTokens) -> None:
        self._theme, self._kind, self._merged = theme, kind, merged
        base = theme.control(kind)
        changed = {key: value for key, value in merged.colors.items() if base.colors.get(key) != value}
        self.components = {**theme.components, kind: {**theme.components.get(kind, {}), **changed}}

    def control(self, kind: str) -> ControlTokens:
        return self._merged if kind == self._kind else self._theme.control(kind)

    def __getattr__(self, name: str) -> object:
        return getattr(self._theme, name)


def _sheet(owner: object, spec: Spec, theme: ThemeSnapshot, style_id: str) -> str:
    scope = f'[vgf_style_id="{style_id}"]'
    out = []
    for line in build_stylesheet(_Scoped(theme, spec.kind, _merged(owner, spec, theme))).splitlines():
        selector = line.split(" {", 1)[0]
        own = next((m for m in spec.own_rules if m in selector), None)
        if own is not None:
            out.append(line.replace(own, own + scope, 1))
        elif any(m in selector for m in spec.inner_rules):
            out.append(f"*{scope} {line}")
    return "\n".join(out)


def _sync_sheet(owner: object, spec: Spec, theme: ThemeSnapshot) -> None:
    if not (spec.own_rules or spec.inner_rules):
        return
    target: QWidget = getattr(owner, "_bubble", owner)
    state = owner.__dict__
    sheet = ""
    if owner._overrides:
        if "_vgf_style_id" not in state:
            state["_vgf_style_id"] = _style.unique_id()
            target.setProperty("vgf_style_id", state["_vgf_style_id"])
        sheet = _sheet(owner, spec, theme, state["_vgf_style_id"])
    owned = state.get("_vgf_sheet", "")
    # Only replace a style sheet written here. One the app set is left alone.
    if sheet != owned and target.styleSheet() == owned:
        state["_vgf_sheet"] = sheet
        target.setStyleSheet(sheet)


def _ambient_layers(widget: QWidget) -> list[dict]:
    theme = current_theme()
    current = widget
    while not current.isWindow():
        current = current.parentWidget()
        if current is None:
            break
        lookup = getattr(current, "_text_colors", None)
        found = lookup(theme) if lookup is not None else None
        if isinstance(found, tuple):
            return [{"foreground": found[0]}]
        if found is None and lookup is not None:
            break
    return []


# ---- the decorator ----------------------------------------------------------------------------------------------

def styleable(cls: type, name: str | None = None) -> type:
    """Give a component ``style=``, ``look=``, ``style_overrides()``, ``set_style_overrides()``, ``look()``
    and ``set_look()``. ``name`` is the component name in looks and area styles, when it is not the class name."""
    name = name or cls.__name__
    spec = SPECS[name]
    schema = _style.SCHEMAS.get(name) or _schema(name, spec)
    is_widget = issubclass(cls, QWidget)
    original_init = cls.__init__
    original_apply = getattr(cls, "_apply_theme", None)

    def mine(self: object) -> bool:
        return getattr(self, "_vgf_spec", None) is spec

    def refresh(self: object) -> bool:
        anchor = self if is_widget else self._owner
        ambient = _ambient_layers(anchor) if spec.ambient else []
        return self._overrides.refresh(anchor, ambient)

    @wraps(original_init)
    def init(self, *args, style: Mapping[str, object] | None = None, look: str | None = None, **kwargs) -> None:
        # A subclass with its own style wiring keeps it: ProgressRing is a ProgressBar, SettingsCard is a Card.
        owner = "_vgf_spec" not in self.__dict__ and not isinstance(self, _style.StyledComponent)
        if owner:
            state = _style.WidgetStyle(schema, style, look)
            self.__dict__["_overrides"] = state
            self.__dict__["_vgf_spec"] = spec
        original_init(self, *args, **kwargs)
        if owner:
            self._style_ready = True
            if not is_widget:
                self._bubble._vgf_owner = self
            if original_apply is None:
                on_theme_changed(self, lambda theme: apply_theme(self, theme))
            apply_theme(self, current_theme())

    def apply_theme(self, theme: ThemeSnapshot) -> None:
        if mine(self):
            refresh(self)
            _sync_sheet(self, spec, theme)
            if is_widget:
                _style.apply_effects(self, self._overrides.values(theme), theme)
        if original_apply is not None:
            original_apply(self, theme)
        if mine(self):
            hook = getattr(self, "_style_changed", None)
            if hook is not None:
                hook(theme)

    def restyle(self) -> None:
        theme = current_theme()
        self.__dict__.pop("_vgf_tokens", None)
        apply_theme(self, theme)
        if is_widget:
            for child in self.findChildren(QWidget):
                update = getattr(child, "_apply_theme", None)
                if update is not None and getattr(child, "_vgf_spec", None) is None \
                        and not isinstance(child, _style.StyledComponent):
                    update(theme)
                sync = getattr(child, "_sync_surface", None)
                if sync is not None:
                    sync()
                child.update()
            repolish(self)
            self.updateGeometry()
            self.update()

    def style_overrides(self) -> dict[str, object]:
        """A copy of this component's own style overrides."""
        return self._overrides.raw()

    def set_style_overrides(self, style: Mapping[str, object] | None) -> None:
        """Replace this component's own style overrides. ``None`` removes them."""
        self._overrides.replace(style)
        restyle(self)

    def look(self) -> str | None:
        """The name of this component's look, if it has one."""
        return self._overrides.look

    def set_look(self, name: str | None) -> None:
        """Use a look registered with ``ThemeManager.register_look``. ``None`` removes it."""
        self._overrides.set_look(name)
        refresh(self)
        restyle(self)

    def sync_style(self) -> None:
        if getattr(self, "_style_ready", False) and mine(self) and refresh(self):
            restyle(self)

    cls.__init__ = init
    cls._apply_theme = apply_theme
    cls.style_overrides = style_overrides
    cls.set_style_overrides = set_style_overrides
    cls.look = look
    cls.set_look = set_look
    cls._sync_style = sync_style

    if spec.surface:
        def text_colors(self, theme: ThemeSnapshot):
            return _style.text_colors_for(self._overrides.values(theme), theme) if mine(self) else None

        cls._text_colors = text_colors

    if is_widget:
        original_show = cls.showEvent
        original_change = cls.changeEvent

        def show_event(self, event) -> None:
            sync_style(self)
            original_show(self, event)

        def change_event(self, event) -> None:
            original_change(self, event)
            if event.type() == QEvent.Type.ParentChange:
                sync_style(self)

        cls.showEvent = show_event
        cls.changeEvent = change_event
    return cls
