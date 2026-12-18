"""Design tokens: the names every theme must define, and the resolved, read-only snapshot components use."""
from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from types import MappingProxyType
from typing import Literal

from vgforma_ui.theme.controls import ControlKind, ControlTokens, resolve_controls

Mode = Literal["light", "dark"]
ModeSetting = Literal["light", "dark", "system"]
Size = Literal["sm", "md", "lg"]

#: Semantic colour roles. Every resolved theme mode defines all of them.
COLOR_KEYS: tuple[str, ...] = (
    "canvas",          # window / page background
    "surface",         # cards, inputs, lists
    "elevated",        # hover rows, raised areas
    "border",          # decorative dividers and card edges (no contrast rule)
    "control_border",  # edges of inputs and outline buttons (3:1 against surface)
    "text",
    "muted_text",
    "accent",
    "accent_text",
    "accent_hover",
    "accent_pressed",
    "focus",
    "danger",
    "danger_text",
    "danger_hover",
    "warning",
    "success",
    "info",
    "selection",
    "selection_text",
    "disabled_bg",
    "disabled_text",
    "overlay",
)

#: Metric groups and the keys each group may hold. Values are logical pixels (or milliseconds for motion).
METRIC_KEYS: Mapping[str, tuple[str, ...]] = MappingProxyType({
    "spacing": ("0", "1", "2", "3", "4", "5", "6", "8", "10", "12", "16"),
    "font_size": ("xs", "sm", "base", "lg", "xl", "2xl", "3xl"),
    "radius": ("none", "sm", "md", "lg", "xl", "pill"),
    "control_height": ("sm", "md", "lg"),
    "border": ("standard", "emphasis"),
    "motion": ("fast", "normal", "slow"),
})

#: Allowed (inclusive) bounds per metric group.
METRIC_BOUNDS: Mapping[str, tuple[int, int]] = MappingProxyType({
    "spacing": (0, 256),
    "font_size": (8, 96),
    "radius": (0, 999),
    "control_height": (16, 96),
    "border": (0, 8),
    "motion": (0, 2000),
})

SIZES: tuple[str, ...] = ("sm", "md", "lg")


def _freeze(groups: Mapping[str, Mapping[str, int]]) -> Mapping[str, Mapping[str, int]]:
    return MappingProxyType({g: MappingProxyType(dict(v)) for g, v in groups.items()})


@dataclass(frozen=True)
class ThemeSnapshot:
    """One fully resolved theme in one mode. Immutable; a new snapshot is made for every change."""

    theme_id: str
    mode: Mode
    colors: Mapping[str, str]
    metrics: Mapping[str, Mapping[str, int]]
    revision: int = 0
    reduced_motion: bool = False
    font_family: str = ""
    mono_family: str = ""
    extra: Mapping[str, object] = field(default_factory=lambda: MappingProxyType({}))
    control_style: str = "standard"
    components: Mapping[str, Mapping[str, str | int | tuple[str, ...]]] = field(default_factory=dict)
    density: str = "normal"
    button_weight: int = 600
    easing: str = "OutCubic"
    #: True while the operating system's high-contrast colours replace the theme's colours.
    high_contrast: bool = False
    tabular_numbers: bool = False
    line_heights: Mapping[str, int] = field(default_factory=lambda: MappingProxyType({
        "display": 115, "title": 120, "heading": 125, "body": 145,
        "caption": 135, "muted": 145, "error": 140, "code": 145,
    }))
    _controls: Mapping[str, ControlTokens] = field(init=False, repr=False, compare=False)

    def __post_init__(self) -> None:
        object.__setattr__(self, "colors", MappingProxyType(dict(self.colors)))
        object.__setattr__(self, "metrics", _freeze(self.metrics))
        object.__setattr__(self, "extra", MappingProxyType(dict(self.extra)))
        object.__setattr__(self, "line_heights", MappingProxyType(dict(self.line_heights)))
        object.__setattr__(self, "components", MappingProxyType({
            key: MappingProxyType(dict(values)) for key, values in self.components.items()
        }))
        object.__setattr__(self, "_controls", resolve_controls(self))

    def control(self, kind: ControlKind | str) -> ControlTokens:
        """Return the fully resolved colors and metrics for one control."""
        return self._controls[kind]

    # Short accessors so components read tokens, never literals.
    def color(self, key: str) -> str:
        return self.colors[key]

    def space(self, step: int | str) -> int:
        return self.metrics["spacing"][str(step)]

    def radius(self, key: str = "md") -> int:
        return self.metrics["radius"][key]

    def font_size(self, key: str = "base") -> int:
        return self.metrics["font_size"][key]

    def control_height(self, size: str = "md") -> int:
        return self.metrics["control_height"][size]

    def border(self, key: str = "standard") -> int:
        return self.metrics["border"][key]

    def line_height(self, role: str = "body") -> int:
        return self.line_heights.get(role, 145)

    def motion(self, key: str = "normal") -> int:
        return 0 if self.reduced_motion else self.metrics["motion"][key]

    @property
    def is_dark(self) -> bool:
        return self.mode == "dark"
