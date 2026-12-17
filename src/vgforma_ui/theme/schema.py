"""Theme documents (JSON, schemas v1 and v2): validation, inheritance and resolution.

A document looks like::

    {"schema_version": 1, "id": "brand", "extends": "minimal",
     "modes": {"light": {"color": {"accent": "#1D6F63"}}, "dark": {...}},
     "metrics": {"radius": {"md": 8}}}

A colour may be an alias of another role in the same mode: ``"focus": "@accent"``.
Errors raise :class:`ThemeError` with a JSON path, and never leave a half-applied theme.
"""
from __future__ import annotations

import json
import re
from collections.abc import Callable, Mapping
from importlib import resources
from typing import Any

from vgforma_ui.theme.colors import is_hex_color
from vgforma_ui.theme.extensions import EXTENSION_KEYS, ThemeError, resolve_extensions, validate_extensions
from vgforma_ui.theme.tokens import COLOR_KEYS, METRIC_BOUNDS, METRIC_KEYS, Mode

SCHEMA_VERSION = 2
MAX_DOCUMENT_BYTES = 64 * 1024
MAX_EXTENDS_DEPTH = 8
PRESETS: tuple[str, ...] = ("minimal", "enterprise", "mist", "high-contrast")

_SLUG = re.compile(r"^[a-z][a-z0-9-]{0,47}$")
_TOP_KEYS = {"schema_version", "id", "name", "extends", "modes", "metrics", "control_style"}
_MODES: tuple[Mode, ...] = ("light", "dark")


def load_preset(theme_id: str) -> dict[str, Any]:
    """Read a built-in theme document shipped inside the package."""
    if theme_id not in PRESETS:
        raise ThemeError(f"unknown preset {theme_id!r}; built-in presets: {', '.join(PRESETS)}", "$.extends")
    text = resources.files("vgforma_ui.resources.themes").joinpath(f"{theme_id}.json").read_text(encoding="utf-8")
    return json.loads(text)


def parse_document(text: str | bytes) -> dict[str, Any]:
    """Parse JSON text into a validated document (size-limited)."""
    raw = text.encode("utf-8") if isinstance(text, str) else text
    if len(raw) > MAX_DOCUMENT_BYTES:
        raise ThemeError(f"document is larger than {MAX_DOCUMENT_BYTES // 1024} KiB")
    try:
        doc = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ThemeError(f"invalid JSON ({exc.msg} at line {exc.lineno})") from None
    validate_document(doc)
    return doc


def validate_document(doc: object) -> None:
    """Check the structure and every literal value. Does not follow ``extends``."""
    if not isinstance(doc, dict):
        raise ThemeError("a theme must be a JSON object")
    version = doc.get("schema_version")
    if type(version) is not int or version not in (1, SCHEMA_VERSION):
        raise ThemeError("schema_version must be 1 or 2", "$.schema_version")
    if version == 2:
        validate_extensions(doc)
    for key in doc:
        if key not in _TOP_KEYS and not (version == 2 and key in EXTENSION_KEYS):
            raise ThemeError(f"unknown key {key!r}", f"$.{key}")
    theme_id = doc.get("id")
    if not isinstance(theme_id, str) or not _SLUG.match(theme_id):
        raise ThemeError("id must be a lowercase slug (a-z, 0-9, '-'; max 48 chars)", "$.id")
    if "name" in doc and not isinstance(doc["name"], str):
        raise ThemeError("name must be a string", "$.name")
    if "extends" in doc and (not isinstance(doc["extends"], str) or not _SLUG.match(doc["extends"])):
        raise ThemeError("extends must be a theme id", "$.extends")

    if doc.get("control_style", "standard") not in ("standard", "subtle"):
        raise ThemeError("expected standard or subtle", "$.control_style")

    modes = doc.get("modes", {})
    if not isinstance(modes, dict):
        raise ThemeError("modes must be an object", "$.modes")
    for mode, body in modes.items():
        mpath = f"$.modes.{mode}"
        if mode not in _MODES:
            raise ThemeError("mode must be 'light' or 'dark'", mpath)
        if not isinstance(body, dict) or set(body) - {"color"}:
            raise ThemeError("a mode holds only a 'color' object", mpath)
        colors = body.get("color", {})
        if not isinstance(colors, dict):
            raise ThemeError("color must be an object", f"{mpath}.color")
        for key, value in colors.items():
            cpath = f"{mpath}.color.{key}"
            if key not in COLOR_KEYS:
                raise ThemeError(f"unknown colour role {key!r}", cpath)
            if isinstance(value, str) and value.startswith("@"):
                if value[1:] not in COLOR_KEYS:
                    raise ThemeError(f"alias {value!r} names no colour role", cpath)
            elif not is_hex_color(value):
                raise ThemeError("colour must be #RRGGBB, #RRGGBBAA or @role", cpath)

    metrics = doc.get("metrics", {})
    if not isinstance(metrics, dict):
        raise ThemeError("metrics must be an object", "$.metrics")
    for group, values in metrics.items():
        gpath = f"$.metrics.{group}"
        if group not in METRIC_KEYS:
            raise ThemeError(f"unknown metric group {group!r}", gpath)
        if not isinstance(values, dict):
            raise ThemeError("a metric group must be an object", gpath)
        lo, hi = METRIC_BOUNDS[group]
        for key, value in values.items():
            vpath = f"{gpath}.{key}"
            if key not in METRIC_KEYS[group]:
                raise ThemeError(f"unknown key {key!r} in {group}", vpath)
            if isinstance(value, bool) or not isinstance(value, int) or not lo <= value <= hi:
                raise ThemeError(f"must be a whole number from {lo} to {hi}", vpath)


Loader = Callable[[str], Mapping[str, Any]]


def _chain(doc: Mapping[str, Any], loader: Loader) -> list[Mapping[str, Any]]:
    """The document followed by its ancestors, nearest first. Detects cycles."""
    chain = [doc]
    seen = {doc["id"]}
    current = doc
    while "extends" in current:
        parent_id = current["extends"]
        if parent_id in seen:
            raise ThemeError(f"inheritance cycle through {parent_id!r}", "$.extends")
        if len(chain) > MAX_EXTENDS_DEPTH:
            raise ThemeError(f"more than {MAX_EXTENDS_DEPTH} levels of extends", "$.extends")
        parent = loader(parent_id)
        validate_document(parent)
        seen.add(parent_id)
        chain.append(parent)
        current = parent
    return chain


def _resolve_aliases(raw: dict[str, str], mode: str) -> dict[str, str]:
    out: dict[str, str] = {}

    def value_of(key: str, trail: tuple[str, ...]) -> str:
        if key in out:
            return out[key]
        if key not in raw:
            raise ThemeError("required colour role is missing", f"$.modes.{mode}.color.{key}")
        v = raw[key]
        if v.startswith("@"):
            target = v[1:]
            if target in trail:
                raise ThemeError(f"alias cycle: {' -> '.join((*trail, target))}", f"$.modes.{mode}.color.{key}")
            v = value_of(target, (*trail, target))
        out[key] = v
        return v

    for key in COLOR_KEYS:
        value_of(key, (key,))
    return out


def resolve(
    doc: Mapping[str, Any],
    mode: Mode,
    *,
    loader: Loader = load_preset,
    overrides: Mapping[str, object] | None = None,
) -> tuple[dict[str, str], dict[str, dict[str, int]]]:
    """Merge a document with its ancestors for one mode. Returns (colours, metrics), both complete."""
    colors, metrics, _ = resolve_with_style(doc, mode, loader=loader, overrides=overrides)
    return colors, metrics


def resolve_with_style(
    doc: Mapping[str, Any],
    mode: Mode,
    *,
    loader: Loader = load_preset,
    overrides: Mapping[str, object] | None = None,
) -> tuple[dict[str, str], dict[str, dict[str, int]], str]:
    colors, metrics, style, _ = resolve_all(doc, mode, loader=loader, overrides=overrides)
    return colors, metrics, style


def resolve_all(doc: Mapping[str, Any], mode: Mode, *, loader: Loader = load_preset,
                overrides: Mapping[str, object] | None = None, density: str | None = None):
    """Resolve the complete document in one inheritance walk."""
    validate_document(doc)
    style = "standard"
    raw_colors: dict[str, str] = {}
    metrics: dict[str, dict[str, int]] = {g: {} for g in METRIC_KEYS}
    layers = _chain(doc, loader)[::-1]
    for layer in layers:
        style = layer.get("control_style", style)
        raw_colors.update(layer.get("modes", {}).get(mode, {}).get("color", {}))
        for group, values in layer.get("metrics", {}).items():
            metrics[group].update(values)

    for key, value in (overrides or {}).items():
        group, _, name = key.partition(".")
        if group == "color":
            raw_colors[name] = value  # type: ignore[assignment]
        else:
            metrics[group][name] = value  # type: ignore[assignment]

    colors = _resolve_aliases(raw_colors, mode)
    for group, keys in METRIC_KEYS.items():
        for key in keys:
            if key not in metrics[group]:
                raise ThemeError("required metric is missing", f"$.metrics.{group}.{key}")
    options = resolve_extensions(layers, colors, metrics, density)
    return colors, metrics, style, options


def validate_overrides(overrides: Mapping[str, object]) -> None:
    """Overrides use dotted keys: ``color.accent``, ``radius.md``, ``spacing.4``."""
    for key, value in overrides.items():
        path = f"$overrides.{key}"
        group, _, name = key.partition(".")
        if group == "color":
            if name not in COLOR_KEYS:
                raise ThemeError(f"unknown colour role {name!r}", path)
            if not (is_hex_color(value) or (isinstance(value, str) and value[1:] in COLOR_KEYS and value[:1] == "@")):
                raise ThemeError("colour must be #RRGGBB, #RRGGBBAA or @role", path)
        elif group in METRIC_KEYS:
            if name not in METRIC_KEYS[group]:
                raise ThemeError(f"unknown key {name!r} in {group}", path)
            lo, hi = METRIC_BOUNDS[group]
            if isinstance(value, bool) or not isinstance(value, int) or not lo <= value <= hi:
                raise ThemeError(f"must be a whole number from {lo} to {hi}", path)
        else:
            raise ThemeError("override keys look like 'color.accent' or 'radius.md'", path)
