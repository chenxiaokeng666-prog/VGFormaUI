"""Build the library's Qt style sheet from a theme snapshot.

Every rule is scoped by the ``vgf`` dynamic property, so it only touches VGForma widgets and never restyles the host
application's own widgets. Focus rings swap 1 px of padding for 1 px of border so focusing a control never moves its
contents (no layout shift).
"""
from __future__ import annotations

from vgforma_ui.theme.colors import contrast_ratio, to_qcolor, to_qss
from vgforma_ui.theme.tokens import ThemeSnapshot

BUTTON_VARIANTS = ("primary", "secondary", "outline", "ghost", "danger", "soft")
TONES = ("accent", "neutral", "success", "warning", "danger", "info")


def button_variants(t: ThemeSnapshot) -> tuple[str, ...]:
    return BUTTON_VARIANTS + tuple(k[7:] for k in t.components if k.startswith("button."))


def _ink(bg: str) -> str:
    return max(("#FFFFFF", "#000000"), key=lambda x: contrast_ratio(x, bg))


def button_ink(t: ThemeSnapshot, variant: str, tone: str = "") -> str:
    if tone:
        return _ink(_tone(t, variant, tone))
    values = t.components.get(f"button.{variant}", {})
    if "foreground" in values:
        return str(values["foreground"])
    if "background" in values:
        return _ink(str(values["background"]))
    return t.color({"primary": "accent_text", "danger": "danger_text"}.get(variant, "text"))


def _tone(t: ThemeSnapshot, variant: str, tone: str) -> str:
    base = t.color("muted_text" if tone == "neutral" else tone)
    if variant != "soft":
        return base
    a, b = to_qcolor(base), to_qcolor(t.color("surface"))
    channels = zip(a.getRgb()[:3], b.getRgb()[:3], strict=True)
    return "#" + "".join(f"{round(x * 0.18 + y * 0.82):02x}" for x, y in channels)

TEXT_VARIANTS: tuple[str, ...] = ("display", "title", "heading", "body", "caption", "muted", "error")

# Horizontal padding (spacing step) and font size per control size.
_SIZE_PAD = {"sm": 3, "md": 4, "lg": 5}
_SIZE_FONT = {"sm": "sm", "md": "base", "lg": "lg"}

# (background, foreground, border) per state; None background = transparent.
_VARIANTS: dict[str, dict[str, tuple[str | None, str, str | None]]] = {
    "primary": {
        "normal": ("accent", "accent_text", "accent"),
        "hover": ("accent_hover", "accent_text", "accent_hover"),
        "pressed": ("accent_pressed", "accent_text", "accent_pressed"),
    },
    "soft": {
        "normal": ("selection", "selection_text", "selection"),
        "hover": ("elevated", "text", "control_border"),
        "pressed": ("border", "text", "control_border"),
    },
    "secondary": {
        "normal": ("elevated", "text", "elevated"),
        "hover": ("border", "text", "border"),
        "pressed": ("border", "text", "control_border"),
    },
    "outline": {
        "normal": (None, "text", "control_border"),
        "hover": ("elevated", "text", "control_border"),
        "pressed": ("border", "text", "control_border"),
    },
    "ghost": {
        "normal": (None, "text", None),
        "hover": ("elevated", "text", None),
        "pressed": ("border", "text", None),
    },
    "danger": {
        "normal": ("danger", "danger_text", "danger"),
        "hover": ("danger_hover", "danger_text", "danger_hover"),
        "pressed": ("danger_hover", "danger_text", "text"),
    },
}
# Filled buttons already use the accent colour, so their focus ring uses the text colour to stay visible.
_FOCUS_RING = {"primary": "text", "danger": "text"}


def _rule(selector: str, **props: object) -> str:
    body = "; ".join(f"{k.replace('_', '-')}: {v}" for k, v in props.items())
    return f"{selector} {{ {body}; }}"


def build_stylesheet(t: ThemeSnapshot) -> str:
    c = {k: to_qss(v) for k, v in t.colors.items()}

    def col(key: str | None) -> str:
        return "transparent" if key is None else c[key]

    bw = t.border("standard")
    ring = t.border("emphasis")
    shift = ring - bw  # padding given up when the border grows on focus
    out: list[str] = []

    if t.font_family:
        out.append(_rule("QWidget[vgf]", font_family=f'"{t.font_family}"'))

    def component_color(kind: str, key: str, default: str) -> str:
        return to_qss(str(t.components.get(kind, {}).get(key, t.color(default))))

    def component_radius(kind: str, default: str) -> str:
        return f"{t.components.get(kind, {}).get('radius', t.radius(default))}px"

    def surface(key: str, default: str) -> str:
        value = t.components.get("card", {}).get(key, t.color(default))
        if isinstance(value, tuple):
            stops = ", ".join(f"stop:{i / (len(value) - 1):.4f} {to_qss(v)}" for i, v in enumerate(value))
            return f"qlineargradient(x1:0, y1:0, x2:1, y2:1, {stops})"
        return to_qss(str(value))

    # Surfaces
    out.append(_rule('QWidget[vgf="page"]', background_color=c["canvas"], color=c["text"]))
    out.append(_rule('QFrame[vgf="card"]', background=surface("background", "surface"),
                     border=f"{bw}px solid {component_color('card', 'border', 'border')}",
                     border_radius=component_radius("card", "lg")))
    out.append(_rule('QFrame[vgf="card"][vgf_elevation="raised"]', background=surface("raised", "elevated")))
    out.append(_rule('QFrame[vgf="separator"]', background_color=c["border"], border="none"))

    out.append(_rule('QLabel[vgf="tooltip"]', background_color=c["elevated"], color=c["text"],
                     border=f"{bw}px solid {c['control_border']}", border_radius=f"{t.radius('md')}px",
                     font_size=f"{t.font_size('sm')}px"))

    for control in ("QCheckBox", "QRadioButton"):
        choice = f'{control}[vgf="choice"]'
        out.append(_rule(choice, color=c["text"], border=f"{ring}px solid transparent",
                         border_radius=f"{t.radius('md')}px", padding=f"{t.space(1)}px",
                         min_height=f"{t.control_height('sm')}px", spacing=f"{t.space(2)}px"))
        out.append(_rule(choice + ":focus", border_color=c["focus"]))
        out.append(_rule(choice + ":disabled", color=c["disabled_text"]))
        side = t.control_height("sm") * 2 // 3
        out.append(_rule(choice + "::indicator", background="transparent",
                         width=f"{side}px", height=f"{side}px"))
    out.append(_rule('QGroupBox[vgf="radio-group"]', color=c["text"]))

    scrim = to_qcolor(t.color("overlay"))
    scrim.setAlphaF(scrim.alphaF() * (.7 if t.is_dark else .48))
    out.append(_rule('QWidget[vgf="loading-overlay"]',
                     background_color=f"rgba({scrim.red()}, {scrim.green()}, {scrim.blue()}, {scrim.alpha()})"))
    out.append(_rule('QScrollArea[vgf="loading-scroll"]', background="transparent"))
    out.append(_rule('QFrame[vgf="loading-icon"]', background_color=c["accent"],
                     border_radius=f"{t.radius('md')}px"))
    out.append(_rule('QLabel[vgf="text"][variant][vgf_loading_step="current"]',
                     color=c["text"], font_weight=600))
    out.append(_rule('QFrame[vgf="card"][vgf_loading_panel="true"]',
                     border=f"{bw}px solid {c['control_border']}"))

    # Text
    out.append(_rule('QLabel[vgf="text"]', color=c["text"], background="transparent",
                     font_size=f"{t.font_size('base')}px"))
    text_styles = {
        "display": ("3xl", 700, "text"), "title": ("2xl", 600, "text"), "heading": ("lg", 600, "text"),
        "body": ("base", 400, "text"), "caption": ("sm", 400, "muted_text"), "muted": ("base", 400, "muted_text"),
        "error": ("sm", 400, "danger"),
    }
    for variant, (size, weight, color) in text_styles.items():
        out.append(_rule(f'QLabel[vgf="text"][variant="{variant}"]', color=c[color],
                         font_size=f"{t.font_size(size)}px", font_weight=weight))

    disclosure = 'QPushButton[vgf="disclosure"]'
    out.append(_rule(disclosure, background_color="transparent", color=c["text"], text_align="left",
                     font_size=f"{t.font_size()}px", font_weight=600, border_radius=f"{t.radius('md')}px",
                     padding=f"0px {t.space(10)}px 0px {t.space(4)}px", border=f"{ring}px solid transparent"))
    out.append(_rule(f"{disclosure}:right-to-left", text_align="right",
                     padding=f"0px {t.space(4)}px 0px {t.space(10)}px"))
    out.append(_rule(f"{disclosure}:hover", background_color=c["elevated"]))
    out.append(_rule(f"{disclosure}:focus", border_color=c["focus"]))
    out.append(_rule(f"{disclosure}:disabled", color=c["disabled_text"]))

    icon_button = 'QToolButton[vgf="icon-button"]'
    out.append(_rule(icon_button, background="transparent", border=f"{ring}px solid transparent",
                     border_radius=f"{t.radius()}px", padding=0))
    out.append(_rule(f"{icon_button}:hover", background_color=c["elevated"]))
    out.append(_rule(f"{icon_button}:pressed", background_color=c["selection"]))
    out.append(_rule(f"{icon_button}:checked", background_color=c["selection"], border_color=c["accent"]))
    out.append(_rule(f"{icon_button}:focus", border_color=c["focus"]))
    out.append(_rule(f"{icon_button}:disabled", background_color=c["disabled_bg"]))

    # Buttons
    out.append(_rule('QPushButton[vgf="button"]', border_radius=f"{t.radius('md')}px",
                     font_weight=t.button_weight, border=f"{bw}px solid transparent"))
    for size, step in _SIZE_PAD.items():
        pad = t.space(step)
        sel = f'QPushButton[vgf="button"][vgf_size="{size}"]'
        out.append(_rule(sel, padding=f"0px {pad}px", font_size=f"{t.font_size(_SIZE_FONT[size])}px"))
        out.append(_rule(f"{sel}:focus", border_width=f"{ring}px", padding=f"0px {max(pad - shift, 0)}px"))
    for variant in dict.fromkeys(button_variants(t)):
        states = _VARIANTS.get(variant, _VARIANTS["secondary"])
        sel = f'QPushButton[vgf="button"][variant="{variant}"]'
        for state, (bg, fg, border) in states.items():
            pseudo = {"normal": "", "hover": ":hover", "pressed": ":pressed"}[state]
            out.append(_rule(f"{sel}{pseudo}", background_color=col(bg), color=c[fg], border_color=col(border)))
        if variant not in _FOCUS_RING:  # checkable non-filled buttons (toggles, nav items) show selection
            out.append(_rule(f"{sel}:checked", background_color=c["selection"], color=c["selection_text"]))
        out.append(_rule(f"{sel}:focus", border_color=c[_FOCUS_RING.get(variant, "focus")]))
        disabled_bg = "transparent" if variant == "ghost" else c["disabled_bg"]
        disabled_border = "transparent" if variant == "ghost" else c["disabled_bg"]
        out.append(_rule(f"{sel}:disabled", background_color=disabled_bg, color=c["disabled_text"],
                         border_color=disabled_border))

    out.append(_rule('QCheckBox[vgf="switch"]', background="transparent",
                     font_size=f"{t.font_size('base')}px"))

    out.append(_rule('QSlider[vgf="slider"]', background="transparent", color=c["muted_text"]))

    # Qt/PySide 6.12.1 on Windows: QSS on the combo frame caused an access violation.
    # To recheck in an isolated process, style the QComboBox frame via QSS, then run
    # test_appearance.py and test_lifecycle.py together (popup, destruction, theme repolish).
    # Keep the frame in ComboBox.paintEvent and style only the popup here.
    out.append(_rule('QListView[vgf="options"]', background_color=c["surface"], color=c["text"],
                     border=f"{bw}px solid {c['border']}", border_radius=f"{t.radius('lg')}px",
                     padding=f"{t.space(1)}px 0px", font_size=f"{t.font_size()}px", outline=0))
    route = 'QToolButton[vgf="route"]'
    out.append(_rule('QScrollArea[vgf="navigation-scroll"]', background="transparent", border="none"))
    out.append(_rule(route, background="transparent", color=c["text"], font_size=f"{t.font_size()}px",
                     padding=f"0px {t.space(1)}px", border=f"{ring}px solid transparent",
                     border_radius=f"{t.radius()}px"))
    out.append(_rule(f"{route}:hover", background_color=c["elevated"]))
    out.append(_rule(f"{route}:checked", background_color=c["selection"], color=c["selection_text"],
                     border_color=c["control_border"]))
    out.append(_rule(f"{route}:focus", border_color=c["focus"]))
    if t.control_style == "subtle":
        out.append(_rule(route, border_radius=f"{t.radius('sm')}px", font_weight=400))
        out.append(_rule(f"{route}:checked", border_color="transparent", border_left_color=c["accent"]))
        out.append(_rule(f"{route}:focus", border_color=c["focus"]))
        nav = 'QPushButton[vgf="button"][vgf_nav="true"]'
        out.append(_rule(nav, text_align="left", font_weight=400, border_left_width=f"{ring}px"))
        out.append(_rule(f"{nav}:checked", border_left_color=c["accent"]))
        secondary = 'QPushButton[vgf="button"][variant="secondary"]'
        out.append(_rule(secondary, background_color=c["surface"], border_color=c["border"],
                         border_bottom_color=c["control_border"], font_weight=400))
        out.append(_rule(f"{secondary}:hover", background_color=c["elevated"]))
        out.append(_rule(f"{secondary}:pressed", background_color=c["selection"]))
        out.append(_rule(f"{secondary}:focus", border_color=c["focus"]))

    # Inherited variant settings override preset treatments. Explicit tones come last.
    for kind, fields in t.components.items():
        if not kind.startswith("button."):
            continue
        variant = kind[7:]
        selector = f'QPushButton[vgf="button"][variant="{variant}"]'
        props = {}
        if "background" in fields:
            props["background_color"] = to_qss(str(fields["background"]))
            props["border_color"] = props["background_color"]
        if "foreground" in fields or "background" in fields:
            props["color"] = to_qss(button_ink(t, variant))
        if "border" in fields:
            props["border_color"] = to_qss(str(fields["border"]))
        if "radius" in fields:
            props["border_radius"] = component_radius(kind, "md")
        if props:
            out.append(_rule(selector, **props))
        for state in ("hover", "pressed"):
            if state in fields or "background" in fields:
                base = str(fields.get(state, fields.get("background")))
                if state not in fields:
                    base = to_qcolor(base).darker(108 if state == "hover" else 116).name()
                out.append(_rule(f"{selector}:{state}", background_color=to_qss(base),
                                 color=to_qss(str(fields.get("foreground", _ink(base))))))

    for variant in ("primary", "soft"):
        for tone in TONES:
            selector = f'QPushButton[vgf="button"][variant="{variant}"][vgf_tone="{tone}"]'
            base = _tone(t, variant, tone)
            for state, factor in (("", 100), (":hover", 108), (":pressed", 116)):
                bg = to_qcolor(base).darker(factor).name()
                out.append(_rule(selector + state, background_color=bg, color=_ink(bg), border_color=bg))
            out.append(_rule(selector + ":focus", border_color=c["text"]))
            out.append(_rule(selector + ":disabled", background_color=c["disabled_bg"],
                             color=c["disabled_text"], border_color=c["disabled_bg"]))
    for size in _SIZE_PAD:
        selector = f'QPushButton[vgf="button"][vgf_size="{size}"]'
        out.append(_rule(selector + '[vgf_shape="pill"]', border_radius=f"{t.control_height(size) // 2}px"))
        out.append(_rule(selector + '[vgf_shape="square"]', border_radius=0))

    # Text input
    pad = t.space(3)
    sel = 'QLineEdit[vgf="input"]'
    out.append(_rule(sel, background_color=component_color("input", "background", "surface"),
                     color=component_color("input", "foreground", "text"),
                     border=f"{bw}px solid {component_color('input', 'border', 'control_border')}",
                     border_radius=component_radius("input", "md"),
                     padding=f"0px {pad}px", font_size=f"{t.font_size('base')}px",
                     selection_background_color=c["selection"], selection_color=c["selection_text"]))
    out.append(_rule(f"{sel}:hover", border_color=c["muted_text"]))
    out.append(_rule(f"{sel}:focus", border=f"{ring}px solid {c['focus']}", padding=f"0px {max(pad - shift, 0)}px"))
    out.append(_rule(f'{sel}[invalid="true"]', border_color=c["danger"]))
    out.append(_rule(f'{sel}[invalid="true"]:focus', border=f"{ring}px solid {c['danger']}"))
    out.append(_rule(f"{sel}:read-only", background_color=c["canvas"]))
    out.append(_rule(f"{sel}:disabled", background_color=c["disabled_bg"], color=c["disabled_text"],
                     border_color=c["disabled_bg"]))

    # Lists (items are painted by the delegate)
    out.append(_rule('QListView[vgf="list"]', background_color=c["surface"], color=c["text"],
                     border=f"{bw}px solid {c['border']}", border_radius=f"{t.radius('lg')}px", outline=0))
    out.append(_rule('QListView[vgf="list"]:focus', border=f"{bw}px solid {c['focus']}"))

    return "\n".join(out) + "\n"
