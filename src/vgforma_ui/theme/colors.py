"""Colour parsing and WCAG contrast. Colours are CSS-style hex: #RRGGBB or #RRGGBBAA (alpha last)."""
from __future__ import annotations

import re

from PySide6.QtGui import QColor

_HEX = re.compile(r"^#(?:[0-9a-fA-F]{6}|[0-9a-fA-F]{8})$")


def is_hex_color(value: object) -> bool:
    return isinstance(value, str) and bool(_HEX.match(value))


def rgba(value: str) -> tuple[int, int, int, int]:
    """Split '#RRGGBB' or '#RRGGBBAA' into 0-255 channels."""
    if not is_hex_color(value):
        raise ValueError(f"not a #RRGGBB or #RRGGBBAA colour: {value!r}")
    h = value[1:]
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    a = int(h[6:8], 16) if len(h) == 8 else 255
    return r, g, b, a


def to_qcolor(value: str) -> QColor:
    # Not QColor(str): Qt reads 8-digit hex as #AARRGGBB, the opposite of CSS.
    return QColor(*rgba(value))


def to_qss(value: str | tuple[str, ...] | list[str]) -> str:
    if isinstance(value, (tuple, list)):
        stops = ", ".join(
            f"stop:{index / max(1, len(value) - 1):.3g} {to_qss(stop)}"
            for index, stop in enumerate(value)
        )
        return f"qlineargradient(x1:0, y1:0, x2:1, y2:1, {stops})"
    r, g, b, a = rgba(value)
    return f"#{r:02x}{g:02x}{b:02x}" if a == 255 else f"rgba({r}, {g}, {b}, {a})"


def _channel(c: int) -> float:
    s = c / 255
    return s / 12.92 if s <= 0.04045 else ((s + 0.055) / 1.055) ** 2.4


def luminance(value: str) -> float:
    r, g, b, _ = rgba(value)
    return 0.2126 * _channel(r) + 0.7152 * _channel(g) + 0.0722 * _channel(b)


def contrast_ratio(fg: str, bg: str) -> float:
    """WCAG 2 contrast ratio between two opaque colours (alpha is ignored)."""
    a, b = luminance(fg), luminance(bg)
    hi, lo = max(a, b), min(a, b)
    return (hi + 0.05) / (lo + 0.05)


#: (foreground, background, minimum ratio). Text pairs need 4.5:1; focus rings and control edges 3:1.
CONTRAST_PAIRS: tuple[tuple[str, str, float], ...] = (
    ("text", "canvas", 4.5),
    ("text", "surface", 4.5),
    ("text", "elevated", 4.5),
    ("muted_text", "surface", 4.5),
    ("muted_text", "canvas", 4.5),
    ("accent_text", "accent", 4.5),
    ("accent_text", "accent_hover", 4.5),
    ("accent_text", "accent_pressed", 4.5),
    ("danger_text", "danger", 4.5),
    ("danger_text", "danger_hover", 4.5),
    ("selection_text", "selection", 4.5),
    ("focus", "surface", 3.0),
    ("focus", "canvas", 3.0),
    ("control_border", "surface", 3.0),
    ("danger", "surface", 4.5),  # also used for error text
)


def contrast_failures(colors: dict[str, str] | object) -> list[str]:
    """Human-readable list of pairs below their target, empty if the theme passes."""
    out = []
    for fg, bg, need in CONTRAST_PAIRS:
        ratio = contrast_ratio(colors[fg], colors[bg])  # type: ignore[index]
        if ratio + 1e-9 < need:
            out.append(f"{fg} on {bg}: {ratio:.2f}:1, needs {need}:1")
    return out
