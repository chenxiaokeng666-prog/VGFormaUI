"""Typed extension values for schema v2. JSON never contains executable recipes or selectors."""
from __future__ import annotations

import re
from collections.abc import Mapping
from typing import Any

from vgforma_ui.theme.colors import is_hex_color
from vgforma_ui.theme.controls import (
    BUTTON_COLORS,
    BUTTON_METRICS,
    CONTROL_COLORS,
    CONTROL_METRIC_BOUNDS,
    CONTROL_METRICS,
    metric_group,
)
from vgforma_ui.theme.tokens import COLOR_KEYS, METRIC_BOUNDS

DENSITIES = {"compact": 0.8, "normal": 1.0, "comfortable": 1.15}
EXTENSION_KEYS = {"components", "extra", "density", "typography", "easing"}
_NAME = re.compile(r"[a-z][a-z0-9_-]{0,47}")
_FIELDS = {
    "button": set(BUTTON_COLORS) | set(BUTTON_METRICS),
    **{kind: set(colors) | set(CONTROL_METRICS[kind]) for kind, colors in CONTROL_COLORS.items()},
}


class ThemeError(ValueError):
    """A malformed theme with a JSON path."""

    def __init__(self, message: str, path: str = "$") -> None:
        super().__init__(f"{path}: {message}")
        self.path = path
        self.reason = message


def _items(value: object, path: str) -> dict:
    if not isinstance(value, dict):
        raise ThemeError("expected an object", path)
    for key in value:
        if not isinstance(key, str) or not _NAME.fullmatch(key):
            raise ThemeError("invalid token name", f"{path}.{key}")
    return value


def _color(value: object, path: str, *, custom: bool = False) -> None:
    if isinstance(value, str):
        if is_hex_color(value) or (value.startswith("@") and value[1:] in COLOR_KEYS):
            return
        if custom and value.startswith("@extra.") and _NAME.fullmatch(value[7:]):
            return
    raise ThemeError("expected a hex colour or colour reference", path)


def validate_extensions(doc: Mapping[str, Any]) -> None:
    if doc.get("easing", "OutCubic") not in ("Linear", "OutCubic", "InOutCubic", "OutQuad"):
        raise ThemeError("unsupported easing curve", "$.easing")
    if doc.get("density", "normal") not in tuple(DENSITIES):
        raise ThemeError("unknown density", "$.density")
    for key, value in _items(doc.get("typography", {}), "$.typography").items():
        if key in ("family", "mono_family"):
            if not isinstance(value, str) or not re.fullmatch(r"[\w .-]{1,80}", value) or not value.strip():
                raise ThemeError("expected a font family", f"$.typography.{key}")
        elif key == "button_weight":
            if type(value) is not int or not 100 <= value <= 900:
                raise ThemeError("expected 100 through 900", "$.typography.button_weight")
        elif key == "tabular_numbers":
            if type(value) is not bool:
                raise ThemeError("expected a boolean", "$.typography.tabular_numbers")
        elif key == "line_heights":
            for role, lh in _items(value, "$.typography.line_heights").items():
                if type(lh) is not int or not 100 <= lh <= 250:
                    raise ThemeError("expected 100 through 250", f"$.typography.line_heights.{role}")
        else:
            raise ThemeError("unknown typography field", f"$.typography.{key}")
    for name, value in _items(doc.get("extra", {}), "$.extra").items():
        path = f"$.extra.{name}"
        if isinstance(value, list):
            if not 2 <= len(value) <= 8:
                raise ThemeError("expected 2 to 8 gradient stops", path)
            for i, stop in enumerate(value):
                _color(stop, f"{path}[{i}]")
        else:
            _color(value, path)
    for kind, body in _items(doc.get("components", {}), "$.components").items():
        path = f"$.components.{kind}"
        if kind not in _FIELDS:
            raise ThemeError("unknown component", path)
        groups = _items(body, path) if kind == "button" else {"": body}
        for name, fields in groups.items():
            base = f"{path}.{name}" if name else path
            for key, value in _items(fields, base).items():
                if key not in _FIELDS[kind]:
                    raise ThemeError("unknown component field", f"{base}.{key}")
                metric = (BUTTON_METRICS if kind == "button" else CONTROL_METRICS[kind]).get(key)
                if metric is not None or key == "radius":
                    group = metric_group(metric) if metric is not None else "radius"
                    bounds = (100, 900) if key == "font_weight" else METRIC_BOUNDS[group]
                    low, high = CONTROL_METRIC_BOUNDS.get((kind, key), bounds)
                    if type(value) is not int or not low <= value <= high:
                        raise ThemeError(f"expected an integer from {low} to {high}", f"{base}.{key}")
                else:
                    _color(value, f"{base}.{key}", custom=True)


def resolve_extensions(
    layers: list[Mapping[str, Any]], colors: Mapping[str, str],
    metrics: dict[str, dict[str, int]], density: str | None,
) -> dict[str, Any]:
    raw, fields, typography = {}, {}, {}
    default_density = "normal"
    easing = "OutCubic"
    for layer in layers:
        easing = layer.get("easing", easing)
        default_density = layer.get("density", default_density)
        raw.update(layer.get("extra", {}))
        typography.update(layer.get("typography", {}))
        for kind, body in layer.get("components", {}).items():
            groups = body if kind == "button" else {"": body}
            for name, values in groups.items():
                prefix = f"{kind}.{name}" if name else kind
                fields.setdefault(prefix, {}).update(values)

    def resolve(value: str) -> str:
        return colors[value[1:]] if value.startswith("@") else value

    extra = {key: tuple(map(resolve, val)) if isinstance(val, list) else resolve(val)
             for key, val in raw.items()}
    for prefix, values in fields.items():
        for key, value in values.items():
            if isinstance(value, int):
                continue
            if value.startswith("@extra."):
                value = extra.get(value[7:])
                if prefix == "card" and key in ("background", "raised") and isinstance(value, tuple):
                    values[key] = value
                    continue
                if not isinstance(value, str):
                    raise ThemeError("expected an extra colour", f"$.components.{prefix}.{key}")
                values[key] = value
            else:
                values[key] = resolve(value)
    density = default_density if density is None else density
    if density not in tuple(DENSITIES):
        raise ThemeError("unknown density", "$.density")
    factor = DENSITIES[density]
    if factor != 1:
        for group in ("control_height", "spacing"):
            for name, value in metrics[group].items():
                floor = metrics["font_size"]["base"] + 8 if group == "control_height" else 0
                maximum = METRIC_BOUNDS[group][1]
                metrics[group][name] = min(maximum, max(floor, round(value * factor)))
    default_lh = {
        "display": 115, "title": 120, "heading": 125, "body": 145,
        "caption": 135, "muted": 145, "error": 140, "code": 145,
    }
    if isinstance(typography.get("line_heights"), Mapping):
        default_lh.update(typography["line_heights"])
    return dict(extra=extra, components=fields, density=density, easing=easing,
                font_family=typography.get("family", ""), mono_family=typography.get("mono_family", ""),
                button_weight=typography.get("button_weight", 600),
                tabular_numbers=typography.get("tabular_numbers", False),
                line_heights=default_lh)
