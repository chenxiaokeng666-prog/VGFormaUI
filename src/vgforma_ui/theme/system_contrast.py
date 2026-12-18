"""The operating system's high-contrast setting, and how its colours map to the library's colour roles. Internal."""
from __future__ import annotations

import ctypes
import sys
from collections.abc import Mapping
from dataclasses import dataclass

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication

from vgforma_ui.theme.colors import contrast_ratio, rgba
from vgforma_ui.theme.tokens import Mode


@dataclass(frozen=True)
class SystemColors:
    window: str
    text: str
    highlight: str
    highlight_text: str
    gray_text: str
    hot_light: str


def is_active(app: QApplication) -> bool:
    accessibility = getattr(app.styleHints(), "accessibility", None)
    if accessibility is None:
        return False
    return accessibility().contrastPreference() == Qt.ContrastPreference.HighContrast


def read_colors(app: QApplication) -> SystemColors | None:
    """The user's system colours, or None where they cannot be read."""
    if sys.platform != "win32" or app.platformName() != "windows":
        return None
    user32 = ctypes.WinDLL("user32")

    def color(index: int) -> str:
        value = int(user32.GetSysColor(index))  # COLORREF: 0x00BBGGRR
        return f"#{value & 0xFF:02X}{value >> 8 & 0xFF:02X}{value >> 16 & 0xFF:02X}"

    return SystemColors(window=color(5), text=color(8), highlight=color(13), highlight_text=color(14),
                        gray_text=color(17), hot_light=color(26))


def read_system_accent(app: QApplication) -> str | None:
    """The Windows user accent colour as #RRGGBB, or None when unavailable."""
    if sys.platform != "win32" or app.platformName() != "windows":
        return None
    try:
        import winreg

        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\DWM") as key:
            value, _ = winreg.QueryValueEx(key, "AccentColor")
        v = int(value)
        return f"#{v & 0xFF:02X}{(v >> 8) & 0xFF:02X}{(v >> 16) & 0xFF:02X}"
    except OSError:
        return None


def mode_of(system: SystemColors) -> Mode:
    black, white = contrast_ratio(system.window, "#000000"), contrast_ratio(system.window, "#FFFFFF")
    return "dark" if white > black else "light"


def _mix(top: str, under: str, amount: float) -> str:
    a, b = rgba(top)[:3], rgba(under)[:3]
    return "#{:02X}{:02X}{:02X}".format(*(round(x * amount + y * (1 - amount)) for x, y in zip(a, b, strict=True)))


def _fill_under_text(system: SystemColors, strongest: int) -> str:
    """The highlight mixed into the window colour, as strong as it can be while text on it stays readable."""
    for percent in range(strongest, 0, -5):
        fill = _mix(system.highlight, system.window, percent / 100)
        if contrast_ratio(system.text, fill) >= 4.5:
            return fill
    return system.window


def color_roles(system: SystemColors) -> Mapping[str, str]:
    window, text = system.window, system.text
    accent = next((c for c in (system.highlight, system.hot_light) if contrast_ratio(c, window) >= 4.5), text)

    def on(fill: str) -> str:
        choices = (system.highlight_text, window, text, "#FFFFFF", "#000000")
        return next(c for c in choices if contrast_ratio(c, fill) >= 4.5)

    return {
        "canvas": window, "surface": window, "elevated": _fill_under_text(system, 15),
        "border": text, "control_border": text, "text": text, "muted_text": text,
        "accent": accent, "accent_text": on(accent), "accent_hover": accent, "accent_pressed": accent, "focus": accent,
        "danger": text, "danger_text": window, "danger_hover": text,
        "warning": text, "success": text, "info": text,
        "selection": _fill_under_text(system, 40), "selection_text": text,
        "disabled_bg": window, "disabled_text": system.gray_text,
        "overlay": window + "CC",
    }
