"""Turn a Button's style overrides into a style sheet for that one button. Internal.

Qt keeps drawing the button, label, icon and mnemonic. A widget's own sheet beats every rule in the application sheet,
including its ``:hover`` and ``:disabled`` rules, so once a colour is set here each state it would mask is written too.
"""
from __future__ import annotations

from collections.abc import Mapping

from vgforma_ui.components import _style
from vgforma_ui.theme.colors import rgba, to_qss
from vgforma_ui.theme.controls import state_color
from vgforma_ui.theme.tokens import ThemeSnapshot

SCHEMA = _style.StyleSchema(
    "Button",
    keys=("background", "foreground", "border", "border_width", "radius", "padding", "font_size", "shadow", "opacity"),
    states=("hover", "pressed", "checked", "focus", "disabled"),
    resting=("shadow", "opacity"),
    derives={"background": ("foreground", "border")},
)

# How far a state moves from the resting fill: (shade factor for opaque fills, added opacity for translucent ones).
_STEPS = {"hover": (108, 20), "checked": (116, 40), "pressed": (116, 40)}


def _state_fill(theme: ThemeSnapshot, fill: str | tuple[str, ...], state: str) -> str | tuple[str, ...]:
    if isinstance(fill, tuple):
        return tuple(str(_state_fill(theme, stop, state)) for stop in fill)
    factor, extra = _STEPS[state]
    r, g, b, alpha = rgba(fill)
    if alpha == 255:
        return state_color(theme, fill, factor)
    if alpha == 0:  # nothing to shade: wash with the text colour
        r, g, b, _ = rgba(theme.color("text"))
    return f"#{r:02x}{g:02x}{b:02x}{min(255, alpha + extra):02x}"


def _sample(fill: str | tuple[str, ...]) -> str:
    return fill[0] if isinstance(fill, tuple) else fill


def colors(style: _style.WidgetStyle, theme: ThemeSnapshot, variant: str) -> dict[str, dict[str, str]]:
    """Colours to write, by state. ``""`` is the resting state. A state with nothing to write is absent."""
    base = style.values(theme)
    fill, ink, edge = base.get("background"), base.get("foreground"), base.get("border")
    tokens = theme.control(f"button.{variant}")
    out: dict[str, dict[str, str]] = {}

    rest: dict[str, object] = {}
    if fill:
        sample = _sample(fill)
        rest = {"background": fill, "foreground": ink or _style.readable_on(sample, theme), "border": edge or sample}
    else:
        if ink:
            rest["foreground"] = ink
        if edge:
            rest["border"] = edge
    if rest:
        out[""] = rest

    for state in ("hover", "checked", "pressed"):
        own = style.values(theme, state)
        look: dict[str, object] = {}
        state_fill = own.get("background") or (_state_fill(theme, fill, state) if fill else None)
        if state_fill:
            sample = _sample(state_fill)
            look["background"] = state_fill
            look["foreground"] = own.get("foreground") or ink or _style.readable_on(sample, theme)
            look["border"] = own.get("border") or edge or sample
        else:
            if own.get("foreground") or ink:
                look["foreground"] = own.get("foreground") or ink
            if own.get("border") or edge:
                look["border"] = own.get("border") or edge
        if look:
            out[state] = look

    own = style.values(theme, "focus")
    focus = {k: v for k, v in own.items() if k in ("background", "foreground", "border")}
    if "border" not in focus and (fill or edge):
        focus["border"] = theme.color("text") if fill else tokens.color("focus")
    if focus:
        out["focus"] = focus

    disabled = {}
    if rest:  # the resting rule would otherwise mask the theme's disabled look
        disabled = {key: tokens.color(f"disabled_{key}") for key in ("background", "foreground", "border")}
        if not fill:
            del disabled["background"]
    disabled.update({k: v for k, v in style.values(theme, "disabled").items() if k in _style._COLORS})
    if disabled:
        out["disabled"] = disabled
    return out


def sheet(style: _style.WidgetStyle, theme: ThemeSnapshot, style_id: str, variant: str, size: str) -> str:
    looks = colors(style, theme, variant)
    base = style.values(theme)
    rules: dict[str, dict[str, str]] = {}
    names = {"background": "background-color", "foreground": "color", "border": "border-color"}
    # Order matters: pressed beats hover and checked, the focus ring beats all three, disabled beats everything.
    for state in ("", "hover", "checked", "pressed", "focus", "disabled"):
        if state in looks:
            rules[state] = {
                ("background" if key == "background" and isinstance(value, tuple) else names[key]): to_qss(value)
                for key, value in looks[state].items()
            }

    rest = rules.setdefault("", {})
    if "radius" in base:
        # Qt draws square corners when the radius is more than half the height, so a pill has to be capped.
        half = theme.control(f"button.{variant}").metric(f"height_{size}") // 2
        rest["border-radius"] = f"{min(base['radius'], half)}px"
    if "font_size" in base:
        rest["font-size"] = f"{base['font_size']}px"
    if "padding" in base or "border_width" in base:
        metrics = theme.control(f"button.{variant}")
        width = base.get("border_width", metrics.metric("border_width"))
        padding = base.get("padding", metrics.metric(f"padding_{size}"))
        ring = max(width, metrics.metric("focus_width"))
        rest.update({"border-width": f"{width}px", "border-style": "solid", "padding": f"0px {padding}px"})
        # The focus ring takes its extra width out of the padding, so focusing never moves the label.
        rules.setdefault("focus", {}).update({"border-width": f"{ring}px",
                                              "padding": f"0px {max(0, padding - (ring - width))}px"})

    selector = f'QPushButton[vgf_style_id="{style_id}"]'
    out = []
    for state in ("", "hover", "checked", "pressed", "focus", "disabled"):
        props: Mapping[str, str] = rules.get(state, {})
        if props:
            pseudo = f":{state}" if state else ""
            body = "; ".join(f"{key}: {value}" for key, value in props.items())
            out.append(f"{selector}{pseudo} {{ {body}; }}")
    return "\n".join(out)
