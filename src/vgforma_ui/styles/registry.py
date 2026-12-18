"""Application-owned extension registries. No global registration or executable theme data."""
from __future__ import annotations

import re
from collections.abc import Callable, Mapping

from vgforma_ui.theme.colors import is_hex_color, to_qss
from vgforma_ui.theme.extensions import ThemeError
from vgforma_ui.theme.tokens import ThemeSnapshot

Recipe = Callable[[ThemeSnapshot], Mapping[str, str | int]]
_NAME = re.compile(r"[a-z][a-z0-9_-]{0,47}")
_PATH = re.compile(r"[Mm][MmZzLlHhVvCcSsQqTtAa0-9., +eE-]{1,8191}")
_COLORS = {"color", "background-color", "border-color", "selection-background-color", "selection-color"}
_PIXELS = {"border-radius", "border-width", "padding", "font-size", "min-height", "min-width", "margin"}
_KEYWORDS = {"font-weight": ("normal", "bold", "100", "200", "300", "400", "500", "600", "700", "800", "900"),
             "text-align": ("left", "right", "center")}
_BUILTIN_KINDS = {
    "button", "card", "choice", "combo", "disclosure", "empty-state", "icon-button",
    "info-bar", "input", "link-button", "list", "grid", "menu", "navigation-rail",
    "navigation-sidebar", "popup", "progress", "radio-group", "route", "scrollbar",
    "search", "segmented", "separator", "slider", "status-bar", "switch", "text",
    "text-area", "tooltip",
}


def validate_name(name: str) -> None:
    if not isinstance(name, str) or not _NAME.fullmatch(name):
        raise ValueError("expected a lowercase extension name")


def validate_paths(namespace: str, paths: Mapping[str, str]) -> dict[str, str]:
    validate_name(namespace)
    if not paths:
        raise ValueError("expected at least one icon")
    result = {}
    for name, path in paths.items():
        validate_name(name)
        if not isinstance(path, str) or not _PATH.fullmatch(path):
            raise ValueError("expected SVG path data in a 24-unit view box")
        result[f"{namespace}:{name}"] = path
    return result


def recipe_sheet(snapshot: ThemeSnapshot, recipes: Mapping[str, Recipe]) -> str:
    rules = []
    for name, builder in recipes.items():
        props = builder(snapshot)
        if not isinstance(props, Mapping):
            raise ThemeError("expected a property mapping", f"$recipes.{name}")
        declarations = []
        for key, value in props.items():
            if key in _COLORS and isinstance(value, str) and is_hex_color(value):
                literal = to_qss(value)
            elif key in _PIXELS and type(value) is int and 0 <= value <= 999:
                literal = f"{value}px"
            elif key in _KEYWORDS and str(value) in _KEYWORDS[key]:
                literal = str(value)
            else:
                raise ThemeError("unsupported property or invalid value", f"$recipes.{name}.{key}")
            declarations.append(f"{key}: {literal}")
        if "border-width" in props:
            declarations.append("border-style: solid")
        vgf_kind = name if name in _BUILTIN_KINDS else f"app-{name}"
        rules.append(f'QWidget[vgf="{vgf_kind}"] {{ {"; ".join(declarations)}; }}')
    return "\n".join(rules)
