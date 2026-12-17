"""Per-widget style overrides: the shared vocabulary, validation, resolution and the surface painter.

Internal. Components expose this as ``style=`` and ``set_style_overrides()``. See docs/specs/per-widget-styling.md.
"""
from __future__ import annotations

import re
from collections.abc import Collection, Mapping
from copy import deepcopy
from difflib import get_close_matches
from itertools import count
from types import MappingProxyType

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QBrush, QLinearGradient, QPainter, QPen

from vgforma_ui.theme.colors import contrast_ratio, is_hex_color, rgba, to_qcolor
from vgforma_ui.theme.controls import ink_on
from vgforma_ui.theme.manager import current_theme
from vgforma_ui.theme.tokens import ThemeSnapshot

_TINT = re.compile(r"([a-z_]+)/(\d{1,3})")
_COLORS = frozenset({"background", "foreground", "border", "fill", "rail"})
# Every size changes geometry, so none of them may appear in a state block.
_SIZES = {
    "border_width": (0, 32), "radius": (0, 999), "padding": (0, 256), "gap": (0, 256),
    "font_size": (6, 128), "diameter": (8, 512), "thickness": (1, 128),
}
_EMPTY: Mapping[str, object] = MappingProxyType({})

_ids = count(1)


def unique_id() -> str:
    """A value for the property that scopes one widget's style sheet to that widget."""
    return str(next(_ids))


def colors_locked(theme: ThemeSnapshot) -> bool:
    """High contrast, from Windows or chosen as the preset, keeps its own colours."""
    return theme.high_contrast or theme.theme_id == "high-contrast"


class StyleSchema:
    """The keys and states one component accepts."""

    def __init__(self, component: str, keys: Collection[str], states: Collection[str],
                 resting: Collection[str] = ()) -> None:
        """``resting`` names colour keys that have one value for all states, so state blocks reject them."""
        self.component = component
        self.keys = frozenset(keys)
        self.states = frozenset(states)
        self.resting = frozenset(resting)

    def validate(self, style: Mapping[str, object] | None) -> dict[str, object]:
        """A private deep copy of ``style``, or an error naming what is wrong with it."""
        if style is None:
            return {}
        _mapping(style, "style")
        copy = deepcopy(dict(style))
        theme = current_theme()
        modes = copy.get("modes", {})
        _mapping(modes, "style['modes']")
        for mode, block in modes.items():
            path = f"style['modes'][{mode!r}]"
            if mode != "dark":
                raise ValueError(f"Unknown mode {path}. Available: dark")
            _mapping(block, path)
            self._check_block(block, theme, path, extra=("states",))
        self._check_block(copy, theme, "style", extra=("states", "modes"))
        return copy

    def _check_block(self, block: Mapping, theme: ThemeSnapshot, path: str, extra: Collection[str]) -> None:
        for key, value in block.items():
            where = f"{path}[{key!r}]"
            if key == "states" and key in extra:
                self._check_states(value, theme, where)
            elif key in extra:
                continue
            elif key in self.keys:
                _resolve_value(str(key), value, theme, where)
            else:
                raise ValueError(self._unknown(key, where, self.keys | set(extra)))

    def _check_states(self, states: object, theme: ThemeSnapshot, path: str) -> None:
        _mapping(states, path)
        for state, block in states.items():  # type: ignore[union-attr]
            where = f"{path}[{state!r}]"
            if state not in self.states:
                raise ValueError(f"{self.component} has no state {state!r} at {where}. "
                                 f"Available: {', '.join(sorted(self.states))}")
            _mapping(block, where)
            colors = (self.keys & _COLORS) - self.resting
            for key, value in block.items():
                at = f"{where}[{key!r}]"
                if key in self.resting:
                    raise ValueError(f"{at} cannot change with state on {self.component}. Set it at the top level")
                if key in colors:
                    _resolve_value(str(key), value, theme, at)
                elif key in self.keys:
                    raise ValueError(f"{at} cannot change with state: it would move the layout while the user "
                                     "interacts. Set it at the top level")
                else:
                    raise ValueError(self._unknown(key, at, colors))

    def _unknown(self, key: object, where: str, known: Collection[str]) -> str:
        close = get_close_matches(str(key), sorted(known), n=1)
        hint = f" Did you mean {close[0]!r}?" if close else ""
        return f"{self.component} does not support {where}.{hint} Available: {', '.join(sorted(known))}"


class WidgetStyle:
    """One widget's overrides, resolved once per theme snapshot and cached."""

    def __init__(self, schema: StyleSchema, style: Mapping[str, object] | None) -> None:
        self._schema = schema
        self._raw = schema.validate(style)
        self._theme: ThemeSnapshot | None = None
        self._resolved: dict[str | None, Mapping[str, object]] = {}

    def __bool__(self) -> bool:
        return bool(self._raw)

    def replace(self, style: Mapping[str, object] | None) -> None:
        raw = self._schema.validate(style)  # raises before anything changes
        self._raw = raw
        self._theme = None

    def raw(self) -> dict[str, object]:
        return deepcopy(self._raw)

    def values(self, theme: ThemeSnapshot, state: str | None = None) -> Mapping[str, object]:
        """What the overrides set at the top level, or for one state. Colours are hex, sizes are pixels."""
        if theme is not self._theme:
            self._theme = theme
            self._resolved = {None: self._resolve(theme, None)}
            for name in self._schema.states:
                self._resolved[name] = self._resolve(theme, name)
        return self._resolved.get(state, _EMPTY)

    def _resolve(self, theme: ThemeSnapshot, state: str | None) -> Mapping[str, object]:
        sources = [self._raw]
        if theme.is_dark:
            sources.append(self._raw.get("modes", {}).get("dark", {}))  # type: ignore[union-attr]
        out: dict[str, object] = {}
        for source in sources:
            block = source if state is None else source.get("states", {}).get(state, {})
            for key, value in block.items():
                if key in ("states", "modes") or (key in _COLORS and colors_locked(theme)):
                    continue
                out[key] = _resolve_value(key, value, theme, key)
        return MappingProxyType(out)


def _mapping(value: object, path: str) -> None:
    if not isinstance(value, Mapping):
        raise TypeError(f"{path} must be a mapping of keys to values; got {type(value).__name__}")


def _resolve_value(key: str, value: object, theme: ThemeSnapshot, where: str) -> object:
    if key in _COLORS:
        return _color(value, theme, where)
    low, high = _SIZES[key]
    if type(value) is int:
        if low <= value <= high:
            return value
        raise ValueError(f"{where} must be from {low} to {high}; got {value}")
    if isinstance(value, str):
        group, _, step = value.partition(".")
        scale = theme.metrics.get(group)
        if scale is not None and step in scale:
            return min(high, max(low, scale[step]))
    raise ValueError(f"{where} must be a whole number of pixels or a theme step such as 'radius.lg' or 'spacing.4'; "
                     f"got {value!r}")


def _color(value: object, theme: ThemeSnapshot, where: str) -> str:
    if isinstance(value, str):
        if is_hex_color(value):
            return value
        if value == "transparent":
            return "#00000000"
        if value in theme.colors:
            return theme.color(value)
        match = _TINT.fullmatch(value)
        if match and match[1] in theme.colors and int(match[2]) <= 100:
            r, g, b, alpha = rgba(theme.color(match[1]))
            return f"#{r:02x}{g:02x}{b:02x}{round(alpha * int(match[2]) / 100):02x}"
    raise ValueError(f"{where} must be a hex colour, a theme colour such as 'accent', a tint such as 'accent/10', "
                     f"or 'transparent'; got {value!r}")


def composite(color: str, under: str) -> str:
    """The opaque colour seen when ``color`` is painted over the opaque colour ``under``."""
    *top, alpha = rgba(color)
    mixed = (round((a * alpha + b * (255 - alpha)) / 255) for a, b in zip(top, rgba(under)[:3], strict=True))
    return "#" + "".join(f"{channel:02x}" for channel in mixed)


def readable_on(background: str, theme: ThemeSnapshot) -> str:
    """The theme's text colour if it can be read on ``background``, otherwise black or white."""
    seen = composite(background, theme.color("surface"))
    text = theme.color("text")
    return text if contrast_ratio(text, seen) >= 4.5 else ink_on(seen)


def paint_surface(painter: QPainter, box: QRectF, *, background: str | tuple[str, ...], border: str,
                  border_width: float, radius: float) -> None:
    """Paint a rounded fill and border. A tuple of colours is a diagonal gradient, as themes define for cards."""
    painter.save()
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setPen(Qt.PenStyle.NoPen)
    radius = min(radius, box.width() / 2, box.height() / 2)
    if isinstance(background, str):
        painter.setBrush(to_qcolor(background))
    else:
        gradient = QLinearGradient(box.topLeft(), box.bottomRight())
        for index, stop in enumerate(background):
            gradient.setColorAt(index / (len(background) - 1), to_qcolor(stop))
        painter.setBrush(QBrush(gradient))
    painter.drawRoundedRect(box, radius, radius)
    if border_width > 0 and rgba(border)[3]:
        half = border_width / 2
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.setPen(QPen(to_qcolor(border), border_width))
        inner = max(0.0, radius - half)
        painter.drawRoundedRect(box.adjusted(half, half, -half, -half), inner, inner)
    painter.restore()
