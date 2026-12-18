"""Paired accent colours, kept independent from application theme overrides."""
from __future__ import annotations

from vgforma_ui.theme.colors import contrast_ratio, to_qcolor
from vgforma_ui.theme.tokens import Mode

_PAIRS = {
    "blue": ("#365F8E", "#9CCAFA"),
    "indigo": ("#5046A0", "#B9B1FF"),
    "violet": ("#7943A5", "#D4ABFF"),
    "plum": ("#913775", "#F2AADA"),
    "rose": ("#AB3053", "#FF9FB6"),
    "red": ("#AE342A", "#FFADA5"),
    "orange": ("#A4430C", "#FFB47B"),
    "amber": ("#885800", "#FFD373"),
    "olive": ("#626814", "#CFD875"),
    "green": ("#237038", "#89DE9C"),
    "jade": ("#006B50", "#75DEB5"),
    "teal": ("#006D70", "#74D9D8"),
    "ocean": ("#006782", "#7AD9F8"),
    "slate": ("#4A6077", "#BDD1EA"),
    "graphite": ("#54565D", "#CECFDA"),
    "umber": ("#795442", "#EDBFA6"),
}
ACCENTS = tuple(_PAIRS)


def accent_colors_for_hex(hex_color: str, mode: Mode) -> dict[str, str]:
    """Return semantic foreground, focus and interactive state colours for an arbitrary hex colour."""
    dark = mode == "dark"
    color = to_qcolor(hex_color)
    base = hex_color if len(hex_color) == 7 else color.name()
    text = "#101820" if contrast_ratio("#101820", base) >= contrast_ratio("#FFFFFF", base) else "#FFFFFF"
    return {
        "accent": base,
        "focus": base,
        "accent_text": text,
        "accent_hover": (color.lighter(108) if dark else color.darker(110)).name(),
        "accent_pressed": (color.darker(112) if dark else color.darker(125)).name(),
    }


def accent_colors(name: str, mode: Mode) -> dict[str, str]:
    """Return the semantic foreground, focus and interactive state colours for an accent."""
    if name not in _PAIRS:
        raise ValueError(f"Unknown accent {name!r}")
    dark = mode == "dark"
    return accent_colors_for_hex(_PAIRS[name][int(dark)], mode)
