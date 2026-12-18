"""Build the library's Qt style sheet from a theme snapshot.

Every rule is scoped by the ``vgf`` dynamic property, so it only touches VGForma widgets and never restyles the host
application's own widgets. Focus rings swap 1 px of padding for 1 px of border so focusing a control never moves its
contents (no layout shift).
"""
from __future__ import annotations

from collections.abc import Mapping

from vgforma_ui.theme.colors import to_qcolor, to_qss
from vgforma_ui.theme.controls import BUTTON_VARIANTS, CLEAR, TEXT_STYLES, button_defaults
from vgforma_ui.theme.controls import ink_on as _ink
from vgforma_ui.theme.controls import state_color as _state_color
from vgforma_ui.theme.tokens import SIZES, ThemeSnapshot

TONES = ("accent", "neutral", "success", "warning", "danger", "info")


def button_variants(t: ThemeSnapshot) -> tuple[str, ...]:
    return BUTTON_VARIANTS + tuple(k[7:] for k in t.components if k.startswith("button."))


def button_ink(t: ThemeSnapshot, variant: str, tone: str = "") -> str:
    if tone:
        return _ink(_tone(t, variant, tone))
    return t.control(f"button.{variant}").color("foreground")


def _tone(t: ThemeSnapshot, variant: str, tone: str) -> str:
    base = t.color("muted_text" if tone == "neutral" else tone)
    if variant != "soft":
        return base
    a, b = to_qcolor(base), to_qcolor(t.color("surface"))
    channels = zip(a.getRgb()[:3], b.getRgb()[:3], strict=True)
    rgb = "#" + "".join(f"{round(x * 0.18 + y * 0.82):02x}" for x, y in channels)
    return rgb + (f"{a.alpha():02x}" if a.alpha() != 255 else "")

TEXT_VARIANTS = tuple(TEXT_STYLES)

def _color(value: str) -> str:
    return "transparent" if value == CLEAR else to_qss(value)


def _rule(selector: str, **props: object) -> str:
    body = "; ".join(f"{k.replace('_', '-')}: {v}" for k, v in props.items())
    return f"{selector} {{ {body}; }}"


def build_stylesheet(t: ThemeSnapshot) -> str:
    c = {k: to_qss(v) for k, v in t.colors.items()}

    ring = t.border("emphasis")
    out: list[str] = []

    if t.font_family:
        out.append(_rule("QWidget[vgf]", font_family=f'"{t.font_family}"'))

    card = t.control("card")

    def surface(key: str) -> str:
        value = card.fills.get(key)
        if value:
            stops = ", ".join(f"stop:{i / (len(value) - 1):.4f} {to_qss(v)}" for i, v in enumerate(value))
            return f"qlineargradient(x1:0, y1:0, x2:1, y2:1, {stops})"
        return to_qss(card.color(key))

    # Surfaces
    out.append(_rule('QWidget[vgf="page"]', background_color=c["canvas"], color=c["text"]))
    out.append(_rule('QFrame[vgf="card"]', background=surface("background"),
                     border=f"{card.metric('border_width')}px solid {to_qss(card.color('border'))}",
                     border_radius=f"{card.metric('radius')}px"))
    out.append(_rule('QFrame[vgf="card"][vgf_elevation="raised"]', background=surface("raised")))
    out.append(_rule('QFrame[vgf="separator"]', background_color=to_qss(t.control("separator").color("color")),
                     border="none"))

    tip = t.control("tooltip")
    out.append(_rule('QLabel[vgf="tooltip"]', background_color=to_qss(tip.color("background")),
                     color=to_qss(tip.color("foreground")),
                     border=f"{tip.metric('border_width')}px solid {to_qss(tip.color('border'))}",
                     border_radius=f"{tip.metric('radius')}px", font_size=f"{tip.metric('font_size')}px"))

    for control, kind in (("QCheckBox", "checkbox"), ("QRadioButton", "radio_group")):
        style = t.control(kind)
        choice = f'{control}[vgf="choice"]'
        out.append(_rule(choice, color=to_qss(style.color("foreground")),
                         border=f"{style.metric('focus_width')}px solid transparent",
                         border_radius=f"{style.metric('focus_radius')}px",
                         padding=f"{style.metric('padding')}px", min_height=f"{style.metric('height')}px",
                         spacing=f"{style.metric('gap')}px"))
        out.append(_rule(choice + '[vgf_focus="true"]', border_color=to_qss(style.color("focus"))))
        out.append(_rule(choice + ":disabled", color=to_qss(style.color("disabled_foreground"))))
        side = style.metric("indicator_size")
        out.append(_rule(choice + "::indicator", background="transparent",
                         width=f"{side}px", height=f"{side}px"))
    group = 'QGroupBox[vgf="radio-group"]'
    radio = t.control("radio_group")
    title_color = to_qss(radio.color("title"))
    out.append(_rule(group, color=title_color, border="none", margin_top=f"{radio.metric('title_margin')}px"))
    out.append(_rule(group + "::title", subcontrol_origin="margin", subcontrol_position="top left",
                     font_weight=radio.metric("title_weight"), color=title_color))

    loading = t.control("loading_overlay")
    out.append(_rule('QWidget[vgf="loading-overlay"]', background_color=to_qss(loading.color("scrim"))))
    out.append(_rule('QScrollArea[vgf="loading-scroll"]', background="transparent"))
    out.append(_rule('QFrame[vgf="loading-icon"]', background_color=to_qss(loading.color("badge_background")),
                     border_radius=f"{loading.metric('badge_radius')}px"))
    out.append(_rule('QLabel[vgf="text"][variant][vgf_loading_step="current"]',
                     color=to_qss(loading.color("current_step")), font_weight=600))
    for part in ("title", "detail", "status"):
        out.append(_rule(f'QLabel[vgf="text"][variant][vgf_loading_part="{part}"]',
                         color=to_qss(loading.color(part))))
    panel = {
        "border": f"{loading.metric('panel_border_width')}px solid {to_qss(loading.color('panel_border'))}",
        "border_radius": f"{loading.metric('panel_radius')}px",
    }
    # With no overlay background override, the composed Card keeps its raised surface, including gradients.
    if "panel_background" in t.components.get("loading_overlay", {}):
        panel["background"] = to_qss(loading.color("panel_background"))
    out.append(_rule('QFrame[vgf="card"][vgf_loading_panel="true"]', **panel))

    # Text
    text_style = t.control("text")
    out.append(_rule('QLabel[vgf="text"]', color=to_qss(text_style.color("body_foreground")),
                     background="transparent", font_size=f"{text_style.metric('body_size')}px"))
    for variant in TEXT_VARIANTS:
        out.append(_rule(f'QLabel[vgf="text"][variant="{variant}"]',
                         color=to_qss(text_style.color(f"{variant}_foreground")),
                         font_size=f"{text_style.metric(f'{variant}_size')}px",
                         font_weight=text_style.metric(f"{variant}_weight")))
    mono = f'"{t.mono_family}"' if t.mono_family else '"Cascadia Mono", "Consolas"'
    out.append(_rule('QLabel[vgf="text"][variant="code"]', font_family=mono))

    expander = t.control("settings_expander")
    disclosure = 'QPushButton[vgf="disclosure"]'
    start, end = expander.metric("leading_padding"), expander.metric("trailing_padding")
    out.append(_rule(disclosure, background_color=to_qss(expander.color("header_background")),
                     color=to_qss(expander.color("foreground")), text_align="left",
                     font_size=f"{expander.metric('header_font_size')}px", font_weight=600,
                     border_radius=f"{expander.metric('header_radius')}px",
                     padding=f"0px {end}px 0px {start}px",
                     border=f"{expander.metric('focus_width')}px solid transparent"))
    out.append(_rule(f"{disclosure}:right-to-left", text_align="right", padding=f"0px {start}px 0px {end}px"))
    out.append(_rule(f"{disclosure}:hover", background_color=to_qss(expander.color("hover"))))
    out.append(_rule(f'{disclosure}[vgf_focus="true"]', border_color=to_qss(expander.color("focus"))))
    out.append(_rule(f"{disclosure}:disabled", color=to_qss(expander.color("disabled_foreground"))))
    # A child background does not inherit its parent's clipping in Qt.
    width, radius = expander.metric("panel_border_width"), expander.metric("panel_radius")
    inner_radius = max(expander.metric("header_radius"), radius - width)
    if to_qcolor(expander.color("header_background")).alpha():
        out.append(_rule(disclosure, border_radius=f"{inner_radius}px"))
        out.append(_rule(f"{disclosure}:checked", border_bottom_left_radius=0, border_bottom_right_radius=0))
    else:
        out.append(_rule(f"{disclosure}:hover", border_radius=f"{inner_radius}px"))
    # Keep the same content inset on the card while its raised outline draws the perimeter.
    panel = {"border": f"{width}px solid transparent", "border_radius": f"{radius}px"}
    # Unset panel backgrounds keep the composed Card surface, including gradients.
    if "panel_background" in t.components.get("settings_expander", {}):
        panel["background"] = to_qss(expander.color("panel_background"))
    out.append(_rule('QFrame[vgf="card"][vgf_settings_expander="true"]', **panel))
    out.append(_rule('QFrame[vgf="settings-expander-plain"]', background="transparent", border="none"))
    out.append(_rule('QFrame[vgf="settings-expander-outline"]', background="transparent",
                     border=f"{width}px solid {to_qss(expander.color('panel_border'))}",
                     border_radius=f"{radius}px"))
    out.append(_rule('QFrame[vgf="separator"][vgf_expander_separator="true"]',
                     background_color=to_qss(expander.color("separator"))))

    icon = t.control("icon_button")
    icon_button = 'QToolButton[vgf="icon-button"]'
    out.append(_rule(icon_button, background_color=to_qss(icon.color("background")),
                     border=f"{icon.metric('focus_width')}px solid transparent",
                     border_radius=f"{icon.metric('radius')}px", padding=0))
    out.append(_rule(f"{icon_button}:hover", background_color=to_qss(icon.color("hover"))))
    out.append(_rule(f"{icon_button}:pressed", background_color=to_qss(icon.color("pressed"))))
    out.append(_rule(f"{icon_button}:checked", background_color=to_qss(icon.color("checked")),
                     border_color=to_qss(icon.color("checked_border"))))
    out.append(_rule(f'{icon_button}[vgf_focus="true"]', border_color=to_qss(icon.color("focus"))))
    out.append(_rule(f"{icon_button}:disabled", background_color=to_qss(icon.color("disabled_background"))))

    # Buttons
    base = button_defaults(t)

    def size_rules(selector: str, m: Mapping[str, int], size: str) -> None:
        pad = m[f"padding_{size}"]
        give = m["focus_width"] - m["border_width"]
        sel = f'{selector}[vgf_size="{size}"]'
        out.append(_rule(sel, padding=f"0px {pad}px", font_size=f"{m[f'font_size_{size}']}px"))
        out.append(_rule(f'{sel}[vgf_focus="true"]', border_width=f"{m['focus_width']}px",
                         padding=f"0px {max(pad - give, 0)}px"))

    out.append(_rule('QPushButton[vgf="button"]', border_radius=f"{base['radius']}px",
                     font_weight=base["font_weight"], border=f"{base['border_width']}px solid transparent"))
    for size in SIZES:
        size_rules('QPushButton[vgf="button"]', base, size)
    for variant in dict.fromkeys(button_variants(t)):
        b = t.control(f"button.{variant}")
        sel = f'QPushButton[vgf="button"][variant="{variant}"]'
        props = {"background_color": _color(b.color("background")), "color": _color(b.color("foreground")),
                 "border_color": _color(b.color("border"))}
        if b.color("border_bottom") != b.color("border"):
            props["border_bottom_color"] = _color(b.color("border_bottom"))
        for key, name, unit in (("radius", "border_radius", "px"), ("font_weight", "font_weight", ""),
                                ("border_width", "border_width", "px")):
            if b.metric(key) != base[key]:
                props[name] = f"{b.metric(key)}{unit}"
        out.append(_rule(sel, **props))
        for state in ("hover", "pressed"):
            out.append(_rule(f"{sel}:{state}", background_color=_color(b.color(state)),
                             color=_color(b.color(f"{state}_foreground")),
                             border_color=_color(b.color(f"{state}_border"))))
        if variant not in ("primary", "danger"):  # checkable non-filled buttons (toggles, nav items) show selection
            out.append(_rule(f"{sel}:checked", background_color=_color(b.color("checked_background")),
                             color=_color(b.color("checked_foreground"))))
        out.append(_rule(f'{sel}[vgf_focus="true"]', border_color=_color(b.color("focus"))))
        out.append(_rule(f"{sel}:disabled", background_color=_color(b.color("disabled_background")),
                         color=_color(b.color("disabled_foreground")), border_color=_color(b.color("disabled_border"))))
        for size in SIZES:
            keys = (f"padding_{size}", f"font_size_{size}", "border_width", "focus_width")
            if any(b.metric(k) != base[k] for k in keys):
                size_rules(sel, b.metrics, size)

    out.append(_rule('QCheckBox[vgf="switch"]', background="transparent",
                     font_size=f"{t.font_size('base')}px"))

    out.append(_rule('QSlider[vgf="slider"]', background="transparent",
                     color=to_qss(t.control("slider").color("foreground"))))

    # Qt/PySide 6.12.1 on Windows: QSS on the combo frame caused an access violation.
    # To recheck in an isolated process, style the QComboBox frame via QSS, then run
    # test_appearance.py and test_lifecycle.py together (popup, destruction, theme repolish).
    # Keep the frame in ComboBox.paintEvent and style only the popup here.
    combo = t.control("combo_box")
    # The popup container paints the surface, border and shadow; the list on top of it stays clear.
    out.append(_rule('QListView[vgf="options"]', background="transparent",
                     color=to_qss(combo.color("popup_foreground")), border="none", padding=0,
                     font_size=f"{combo.metric('font_size')}px", outline=0))
    navigation = t.control("navigation_view")
    route = 'QToolButton[vgf="route"]'
    out.append(_rule('QScrollArea[vgf="navigation-scroll"]', background="transparent", border="none"))
    out.append(_rule('QScrollArea[vgf="scroll-area"]', background="transparent", border="none"))
    out.append(_rule('QWidget[vgf="navigation-sidebar"]',
                     background_color=to_qss(navigation.color("sidebar_background"))))
    for kind in ("title", "section"):
        out.append(_rule(f'QLabel[vgf="text"][variant][vgf_navigation_label="{kind}"]',
                         color=to_qss(navigation.color(kind))))
    out.append(_rule(route, background_color=to_qss(navigation.color("route_background")),
                     color=to_qss(navigation.color("foreground")),
                     font_size=f"{navigation.metric('route_font_size')}px",
                     padding=f"0px {navigation.metric('route_padding')}px",
                     border=f"{navigation.metric('focus_width')}px solid transparent",
                     border_radius=f"{navigation.metric('route_radius')}px"))
    out.append(_rule(f"{route}:hover", background_color=to_qss(navigation.color("hover"))))
    out.append(_rule(f"{route}:checked", background_color=to_qss(navigation.color("selected_background")),
                     color=to_qss(navigation.color("selected_foreground")),
                     border_color=to_qss(navigation.color("selected_border"))))
    out.append(_rule(f'{route}[vgf_focus="true"]', border_color=to_qss(navigation.color("focus"))))
    if t.control_style == "subtle":
        out.append(_rule(route, font_weight=400))
        nav = 'QPushButton[vgf="button"][vgf_nav="true"]'
        out.append(_rule(nav, text_align="left", font_weight=400, border_left_width=f"{ring}px"))
        out.append(_rule(f"{nav}:checked", border_left_color=c["accent"]))

    # Explicit tones come after the variants.
    for variant in ("primary", "soft"):
        for tone in TONES:
            selector = f'QPushButton[vgf="button"][variant="{variant}"][vgf_tone="{tone}"]'
            tone_base = _tone(t, variant, tone)
            for state, factor in (("", 100), (":hover", 108), (":pressed", 116)):
                bg = _state_color(t, tone_base, factor)
                out.append(_rule(selector + state, background_color=to_qss(bg), color=_ink(bg),
                                 border_color=to_qss(bg)))
            b = t.control(f"button.{variant}")
            out.append(_rule(selector + ":focus", border_color=c["text"]))
            out.append(_rule(selector + ":disabled", background_color=_color(b.color("disabled_background")),
                             color=_color(b.color("disabled_foreground")),
                             border_color=_color(b.color("disabled_border"))))
    for size in SIZES:
        selector = f'QPushButton[vgf="button"][vgf_size="{size}"]'
        out.append(_rule(selector + '[vgf_shape="pill"]', border_radius=f"{base[f'height_{size}'] // 2}px"))
        for variant in dict.fromkeys(button_variants(t)):
            height = t.control(f"button.{variant}").metric(f"height_{size}")
            if height != base[f"height_{size}"]:
                out.append(_rule(f'{selector}[variant="{variant}"][vgf_shape="pill"]',
                                 border_radius=f"{height // 2}px"))
        out.append(_rule(selector + '[vgf_shape="square"]', border_radius=0))

    # Menus paint their own surface and rows; the rules only give Qt the geometry to lay them out.
    menu = t.control("menu")
    edge = menu.metric("shadow_size") + menu.metric("border_width") + menu.metric("padding")
    pad_x = menu.metric("item_padding")
    side = pad_x + menu.metric("icon_size") + menu.metric("gap")
    sel = 'QMenu[vgf="menu"]'
    out.append(_rule(sel, background="transparent", border="none", padding=f"{edge}px",
                     font_size=f"{menu.metric('font_size')}px"))
    out.append(_rule(f"{sel}::item", padding=f"0px {side}px", min_height=f"{menu.metric('item_height')}px"))
    out.append(_rule(f"{sel}::separator", height=f"{menu.metric('separator_width')}px",
                     margin=f"{menu.metric('separator_space') // 2}px {pad_x}px"))

    # Text input
    field = t.control("input")
    pad = field.metric("padding")
    focus_width = field.metric("focus_width")
    give = focus_width - field.metric("border_width")
    ic = {key: to_qss(value) for key, value in field.colors.items()}
    sel = 'QLineEdit[vgf="input"]'
    out.append(_rule(sel, background_color=ic["background"], color=ic["foreground"],
                     border=f"{field.metric('border_width')}px solid {ic['border']}",
                     border_radius=f"{field.metric('radius')}px",
                     padding=f"0px {pad}px", font_size=f"{field.metric('font_size')}px",
                     selection_background_color=ic["selection_background"], selection_color=ic["selection_foreground"]))
    out.append(_rule(f"{sel}:hover", border_color=ic["hover_border"]))
    out.append(_rule(f"{sel}:focus", border=f"{focus_width}px solid {ic['focus']}",
                     padding=f"0px {max(pad - give, 0)}px"))
    out.append(_rule(f'{sel}[invalid="true"]', border_color=ic["error"]))
    out.append(_rule(f'{sel}[invalid="true"]:focus', border=f"{focus_width}px solid {ic['error']}"))
    out.append(_rule(f"{sel}:read-only", background_color=ic["read_only_background"]))
    out.append(_rule(f"{sel}:disabled", background_color=ic["disabled_background"], color=ic["disabled_foreground"],
                     border_color=ic["disabled_border"]))

    area = 'QPlainTextEdit[vgf="input"]'
    pad_x, pad_y = max(pad - 4, 0), pad // 2  # the document has a 4px margin of its own
    out.append(_rule(area, background_color=ic["background"], color=ic["foreground"],
                     border=f"{field.metric('border_width')}px solid {ic['border']}",
                     border_radius=f"{field.metric('radius')}px",
                     padding=f"{pad_y}px {pad_x}px", font_size=f"{field.metric('font_size')}px",
                     selection_background_color=ic["selection_background"], selection_color=ic["selection_foreground"]))
    out.append(_rule(f"{area}:hover", border_color=ic["hover_border"]))
    out.append(_rule(f"{area}:focus", border=f"{focus_width}px solid {ic['focus']}",
                     padding=f"{max(pad_y - give, 0)}px {max(pad_x - give, 0)}px"))
    out.append(_rule(f'{area}[invalid="true"]', border_color=ic["error"]))
    out.append(_rule(f'{area}[invalid="true"]:focus', border=f"{focus_width}px solid {ic['error']}"))
    out.append(_rule(f'{area}[readOnly="true"]', background_color=ic["read_only_background"]))
    out.append(_rule(f"{area}:disabled", background_color=ic["disabled_background"], color=ic["disabled_foreground"],
                     border_color=ic["disabled_border"]))

    # Search field. Its icon and buttons are placed inside it by the component, which also sets the text margins.
    search = t.control("search_box")
    sc = {key: to_qss(value) for key, value in search.colors.items()}
    sel = 'QLineEdit[vgf="search"]'
    thin, thick = search.metric("border_width"), search.metric("focus_width")
    out.append(_rule(sel, background_color=sc["background"], color=sc["foreground"],
                     border=f"{thin}px solid {sc['border']}", padding="0px",
                     selection_background_color=sc["selection_background"], selection_color=sc["selection_foreground"]))
    for size in SIZES:
        # Qt draws square corners when the radius is more than half the height.
        radius = min(search.metric("radius"), search.metric(f"height_{size}") // 2)
        out.append(_rule(f'{sel}[vgf_size="{size}"]', border_radius=f"{radius}px",
                         font_size=f"{search.metric(f'font_size_{size}')}px"))
    out.append(_rule(f"{sel}:hover", border_color=sc["hover_border"]))
    out.append(_rule(f"{sel}:focus", border=f"{thick}px solid {sc['focus']}"))
    out.append(_rule(f"{sel}:disabled", background_color=sc["disabled_background"], color=sc["disabled_foreground"],
                     border_color=sc["disabled_border"]))

    # Lists (items are painted by the delegate)
    virtual_list = t.control("virtual_list")
    border_width = virtual_list.metric("border_width")
    out.append(_rule('QListView[vgf="list"]', background_color=to_qss(virtual_list.color("background")),
                     color=to_qss(virtual_list.color("foreground")),
                     border=f"{border_width}px solid {to_qss(virtual_list.color('border'))}",
                     border_radius=f"{virtual_list.metric('frame_radius')}px", outline=0))
    out.append(_rule('QListView[vgf="list"]:focus',
                     border=f"{border_width}px solid {to_qss(virtual_list.color('focus'))}"))

    grid = t.control("virtual_grid")
    grid_border = grid.metric("border_width")
    out.append(_rule('QListView[vgf="grid"]', background_color=to_qss(grid.color("background")),
                     color=to_qss(grid.color("foreground")),
                     border=f"{grid_border}px solid {to_qss(grid.color('border'))}",
                     border_radius=f"{grid.metric('frame_radius')}px", outline=0))
    out.append(_rule('QListView[vgf="grid"]:focus', border=f"{grid_border}px solid {to_qss(grid.color('focus'))}"))

    # Scope scrollbars to the library views and scroll areas. Host scroll areas keep their style.
    scroll = 'QScrollBar[vgf="scrollbar"]'
    sb = t.control("scrollbar")
    track = to_qss(sb.color("track"))
    for direction, thickness in (("vertical", "width"), ("horizontal", "height")):
        bar = f"{scroll}:{direction}"
        out.append(_rule(bar, background=track, margin=0, **{thickness: f"{sb.metric('thickness')}px"}))
        minimum = "min_height" if direction == "vertical" else "min_width"
        grip = f"{scroll}::handle:{direction}"
        if direction == "vertical":
            # The sidebar is narrow, so its scrollbar has its own, slimmer tokens.
            nav = f'QScrollArea[vgf="navigation-scroll"] {scroll}'
            nav_grip = f"{nav}::handle:vertical"
            out.append(_rule(f"{nav}:vertical", background=to_qss(navigation.color("scrollbar_track")),
                             width=f"{navigation.metric('scrollbar_thickness')}px"))
            out.append(_rule(nav_grip, background=to_qss(navigation.color("scrollbar_handle")),
                             border_radius=f"{navigation.metric('scrollbar_radius')}px",
                             margin=f"{navigation.metric('scrollbar_margin')}px"))
            out.append(_rule(f"{nav_grip}:hover", background=to_qss(navigation.color("scrollbar_hover"))))
            out.append(_rule(f"{nav_grip}:pressed", background=to_qss(navigation.color("scrollbar_pressed"))))
        out.append(_rule(grip, background=to_qss(sb.color("handle")), border_radius=f"{sb.metric('radius')}px",
                         margin=f"{sb.metric('handle_margin')}px", **{minimum: f"{sb.metric('minimum_length')}px"}))
        out.append(_rule(grip + ":hover", background=to_qss(sb.color("hover"))))
        out.append(_rule(grip + ":pressed", background=to_qss(sb.color("pressed"))))
        for part in ("add-line", "sub-line"):
            out.append(_rule(f"{scroll}::{part}:{direction}", width="0px", height="0px"))
        for part in ("add-page", "sub-page"):
            out.append(_rule(f"{scroll}::{part}:{direction}", background="transparent"))
    out.append(_rule('QAbstractScrollArea[vgf]::corner', background=track))

    return "\n".join(out) + "\n"
