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

from PySide6.QtCore import QEvent, QRectF, Qt
from PySide6.QtGui import QBrush, QLinearGradient, QPainter, QPen
from PySide6.QtWidgets import QWidget

from vgforma_ui.components._base import repolish
from vgforma_ui.theme.colors import contrast_ratio, is_hex_color, rgba, to_qcolor
from vgforma_ui.theme.controls import ink_on
from vgforma_ui.theme.manager import ThemeManager, current_theme
from vgforma_ui.theme.tokens import ThemeSnapshot

_TINT = re.compile(r"([a-z_]+)/(\d{1,3})")
_COLORS = frozenset({"background", "foreground", "border", "fill", "rail", "thumb"})
# Every size changes geometry, so none of them may appear in a state block.
_SIZES = {
    "border_width": (0, 32), "radius": (0, 999), "padding": (0, 256), "gap": (0, 256),
    "font_size": (6, 128), "diameter": (8, 512), "thickness": (1, 128), "size": (8, 512),
}
_EMPTY: Mapping[str, object] = MappingProxyType({})

_ids = count(1)

# Every component that takes style=, by name, so looks and area styles can be validated against it.
SCHEMAS: dict[str, StyleSchema] = {}


def unique_id() -> str:
    """A value for the property that scopes one widget's style sheet to that widget."""
    return str(next(_ids))


def colors_locked(theme: ThemeSnapshot) -> bool:
    """High contrast, from Windows or chosen as the preset, keeps its own colours."""
    return theme.high_contrast or theme.theme_id == "high-contrast"


class StyleSchema:
    """The keys and states one component accepts."""

    def __init__(self, component: str, keys: Collection[str],
                 states: Collection[str] | Mapping[str, Collection[str]], resting: Collection[str] = (),
                 derives: Mapping[str, Collection[str]] | None = None,
                 top_level: Collection[str] | None = None) -> None:
        """``resting`` names colour keys that have one value for all states, so state blocks reject them.

        ``derives`` names, for a colour key, the other keys that are worked out from it when they are not given.
        ``states`` may map each state to the colour keys it accepts, and ``top_level`` may leave out keys that only
        exist inside a state. By default every state accepts every colour key.
        """
        self.derives = dict(derives or {})
        SCHEMAS[component] = self
        self.component = component
        self.keys = frozenset(keys)
        self.states = frozenset(states)
        self.resting = frozenset(resting)
        self.top_level = frozenset(keys if top_level is None else top_level)
        default = (self.keys & _COLORS) - self.resting
        self.state_keys = {state: frozenset(states[state]) if isinstance(states, Mapping) else default
                           for state in states}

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
            elif key in self.top_level:
                _resolve_value(str(key), value, theme, where)
            elif key in self.keys:
                states = sorted(state for state, keys in self.state_keys.items() if key in keys)
                raise ValueError(f"{where} can only be set for a state: {', '.join(states)}")
            else:
                raise ValueError(self._unknown(key, where, self.top_level | set(extra)))

    def _check_states(self, states: object, theme: ThemeSnapshot, path: str) -> None:
        _mapping(states, path)
        for state, block in states.items():  # type: ignore[union-attr]
            where = f"{path}[{state!r}]"
            if state not in self.states:
                raise ValueError(f"{self.component} has no state {state!r} at {where}. "
                                 f"Available: {', '.join(sorted(self.states))}")
            _mapping(block, where)
            colors = self.state_keys[state]
            for key, value in block.items():
                at = f"{where}[{key!r}]"
                if key in self.resting:
                    raise ValueError(f"{at} cannot change with state on {self.component}. Set it at the top level")
                if key in colors:
                    _resolve_value(str(key), value, theme, at)
                elif key in self.keys & _COLORS:
                    takes = ", ".join(sorted(colors)) or "nothing"
                    raise ValueError(f"{self.component} does not support {at}. The {state} state takes: {takes}")
                elif key in self.keys:
                    raise ValueError(f"{at} cannot change with state: it would move the layout while the user "
                                     "interacts. Set it at the top level")
                else:
                    raise ValueError(self._unknown(key, at, colors))

    def _unknown(self, key: object, where: str, known: Collection[str]) -> str:
        close = get_close_matches(str(key), sorted(known), n=1)
        hint = f" Did you mean {close[0]!r}?" if close else ""
        return f"{self.component} does not support {where}.{hint} Available: {', '.join(sorted(known))}"


def validate_components(styles: Mapping[str, object]) -> dict[str, dict[str, object]]:
    """A private copy of a ``{"Button": {...}, "Card": {...}}`` mapping, as looks and area styles are written."""
    _mapping(styles, "styles")
    out = {}
    for component, style in styles.items():
        schema = SCHEMAS.get(component)
        if schema is None:
            close = get_close_matches(str(component), sorted(SCHEMAS), n=1)
            hint = f" Did you mean {close[0]!r}?" if close else ""
            raise ValueError(f"{component!r} is not a component that takes a style.{hint} "
                             f"Available: {', '.join(sorted(SCHEMAS))}")
        out[component] = schema.validate(style)
    return out


def _looks() -> Mapping[str, Mapping[str, dict]]:
    manager = ThemeManager.instance()
    return manager._looks if manager is not None else {}


def _unknown_look(name: object) -> ValueError:
    names = sorted(_looks())
    close = get_close_matches(str(name), names, n=1)
    hint = f" Did you mean {close[0]!r}?" if close else ""
    available = ", ".join(names) if names else "none. Add one with ThemeManager.register_look()"
    return ValueError(f"No look named {name!r}.{hint} Available: {available}")


def set_area_style(widget: QWidget, style: str | Mapping[str, object] | None) -> None:
    """Style every supporting component inside ``widget``.

    ``style`` is the name of a registered look, a mapping such as ``{"Button": {"radius": 999}}``, or None to clear.
    A component's own ``look=`` and ``style=`` win over the area, and an inner area wins over an outer one. ``widget``
    itself is not styled, and windows opened from inside it are not either.
    """
    if style is None:
        area = None
    elif isinstance(style, str):
        if style not in _looks():
            raise _unknown_look(style)
        area = style
    else:
        area = validate_components(style)
    widget._vgf_area = area  # type: ignore[attr-defined]
    for child in widget.findChildren(QWidget):
        sync = getattr(child, "_sync_style", None)
        if sync is not None:
            sync()


def _inherited_layers(widget: QWidget, component: str, look: str | None) -> list[dict]:
    """Style layers from the areas around ``widget`` and from its look, weakest first."""
    looks = _looks()
    layers = []
    current = widget
    while not current.isWindow():
        current = current.parentWidget()
        if current is None:
            break
        area = getattr(current, "_vgf_area", None)
        if isinstance(area, str):  # looked up each time, so a re-registered look reaches the area
            area = looks.get(area)
        if area and area.get(component):
            layers.append(area[component])
    layers.reverse()
    if look is not None and looks.get(look, {}).get(component):
        layers.append(looks[look][component])
    return layers


class StyledComponent:
    """Mixin for components that take ``style=`` and ``look=``. The widget keeps its WidgetStyle in ``_overrides``."""

    _overrides: WidgetStyle
    _style_ready = False

    def style_overrides(self) -> dict[str, object]:
        """A copy of this widget's own style overrides."""
        return self._overrides.raw()

    def set_style_overrides(self, style: Mapping[str, object] | None) -> None:
        """Replace this widget's own style overrides. ``None`` removes them."""
        self._overrides.replace(style)
        self._restyle()

    def look(self) -> str | None:
        """The name of this widget's look, if it has one."""
        return self._overrides.look

    def set_look(self, name: str | None) -> None:
        """Use a look registered with ``ThemeManager.register_look``. ``None`` removes it."""
        self._overrides.set_look(name)
        self._overrides.refresh(self)
        self._restyle()

    def _restyle(self) -> None:
        self._apply_theme(current_theme())
        repolish(self)
        self.updateGeometry()
        self.update()

    def _sync_style(self) -> None:
        """Pick up area styles after this widget was shown or moved, or an area around it changed."""
        if self._style_ready and self._overrides.refresh(self):
            self._restyle()

    def showEvent(self, event) -> None:
        self._sync_style()
        super().showEvent(event)

    def changeEvent(self, event) -> None:
        super().changeEvent(event)
        if event.type() == QEvent.Type.ParentChange:
            self._sync_style()


class WidgetStyle:
    """One widget's style layers, resolved once per theme snapshot and cached."""

    def __init__(self, schema: StyleSchema, style: Mapping[str, object] | None, look: str | None = None) -> None:
        self._schema = schema
        self._raw = schema.validate(style)
        self._inherited: list[dict] = []
        self.look: str | None = None
        self.set_look(look)
        self._theme: ThemeSnapshot | None = None
        self._resolved: dict[str | None, Mapping[str, object]] = {}

    def __bool__(self) -> bool:
        return bool(self._raw or self._inherited)

    def set_look(self, name: str | None) -> None:
        if name is not None:
            look = _looks().get(name)
            if look is None:
                raise _unknown_look(name)
            if self._schema.component not in look:
                raise ValueError(f"Look {name!r} has no style for {self._schema.component}. "
                                 f"It styles: {', '.join(sorted(look))}")
        self.look = name

    def refresh(self, widget: QWidget, ambient: list[dict] | None = None) -> bool:
        """Read the look and the areas around ``widget`` again. True if they changed.

        ``ambient`` layers come from the surface the widget sits on, and are weaker than everything else.
        """
        layers = [*(ambient or ()), *_inherited_layers(widget, self._schema.component, self.look)]
        if layers == self._inherited:
            return False
        self._inherited = layers
        self._theme = None
        return True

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
        out: dict[str, object] = {}
        for layer in (*self._inherited, self._raw):
            resting = self._resolve_layer(layer, theme, None)
            # A stronger layer that sets a colour takes it over completely: a weaker layer's state colours for it,
            # and whatever a weaker layer derived from it, were chosen for the colour being replaced.
            for key in resting.keys() & _COLORS:
                if state is not None:
                    out.pop(key, None)
                for derived in self._schema.derives.get(key, ()):
                    if state is not None or derived not in resting:
                        out.pop(derived, None)
            out.update(resting if state is None else self._resolve_layer(layer, theme, state))
        return MappingProxyType(out)

    @staticmethod
    def _resolve_layer(layer: Mapping, theme: ThemeSnapshot, state: str | None) -> dict[str, object]:
        sources = [layer]
        if theme.is_dark:
            sources.append(layer.get("modes", {}).get("dark", {}))
        out: dict[str, object] = {}
        for source in sources:
            block = source if state is None else source.get("states", {}).get(state, {})
            for key, value in block.items():
                if key in ("states", "modes") or (key in _COLORS and colors_locked(theme)):
                    continue
                out[key] = _resolve_value(key, value, theme, key)
        return out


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


def text_colors_for(own: Mapping[str, object], theme: ThemeSnapshot) -> tuple[str, str] | str | None:
    """Main and secondary text colours on a surface with these resolved style values.

    "inherit" if the surface is see-through, None if the theme's text colours are right for it.
    """
    background = own.get("background")
    main = own.get("foreground")
    if main is None:
        if background is None:
            return None
        if not rgba(str(background))[3]:
            return "inherit"
        main = readable_on(str(background), theme)
        if main == theme.color("text"):
            return None
    r, g, b, alpha = rgba(str(main))
    return str(main), f"#{r:02x}{g:02x}{b:02x}{round(alpha * 0.78):02x}"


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
