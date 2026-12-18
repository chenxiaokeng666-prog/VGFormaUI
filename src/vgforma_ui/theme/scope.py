"""Per-window theme scopes (2.9): apply an independent ThemeSnapshot to one window."""
from __future__ import annotations

from collections.abc import Mapping
from copy import deepcopy
from typing import Any

from PySide6.QtCore import QObject, Signal
from PySide6.QtWidgets import QWidget

from vgforma_ui.styles.qss import build_stylesheet
from vgforma_ui.theme.accents import ACCENTS, accent_colors, accent_colors_for_hex
from vgforma_ui.theme.extensions import resolve_extensions
from vgforma_ui.theme.manager import current_theme
from vgforma_ui.theme.schema import load_preset, resolve, validate_document, validate_overrides
from vgforma_ui.theme.tokens import Mode, ThemeSnapshot


class ThemeScope(QObject):
    """Scopes a theme preset, mode, accent, or overrides to a single top-level window.

    Updates ``window.setStyleSheet(...)`` with a scoped block without altering the app-wide ``ThemeManager``.
    """

    theme_changed = Signal(object)

    def __init__(
        self,
        window: QWidget,
        *,
        preset: str | None = None,
        mode: Mode | None = None,
        accent: str | None = None,
        overrides: Mapping[str, object] | None = None,
        density: str | None = None,
    ) -> None:
        super().__init__(window)
        self._window = window
        base = current_theme()
        self._preset = preset or base.theme_id
        self._document: dict[str, Any] = load_preset(self._preset)
        validate_document(self._document)
        self._mode: Mode = mode or base.mode
        self._accent = accent
        self._overrides: dict[str, object] = dict(overrides or {})
        self._density = density
        self._revision = 0
        self._owned_sheet = ""
        self._snapshot = self._resolve_snapshot()
        self._apply()

    @property
    def snapshot(self) -> ThemeSnapshot:
        return self._snapshot

    def set_preset(self, name: str) -> None:
        doc = load_preset(name)
        validate_document(doc)
        self._preset = name
        self._document = doc
        self._commit()

    def set_mode(self, mode: Mode) -> None:
        if mode not in ("light", "dark"):
            raise ValueError("ThemeScope mode must be 'light' or 'dark'")
        self._mode = mode
        self._commit()

    def set_accent(self, accent: str | None) -> None:
        self._accent = accent
        self._commit()

    def set_overrides(self, overrides: Mapping[str, object] | None) -> None:
        self._overrides = dict(overrides or {})
        self._commit()

    def set_density(self, density: str | None) -> None:
        self._density = density
        self._commit()

    def _resolve_snapshot(self) -> ThemeSnapshot:
        over = deepcopy(self._overrides)
        if self._accent is not None:
            if self._accent in ACCENTS:
                over.update({f"color.{k}": v for k, v in accent_colors(self._accent, self._mode).items()})
            else:
                over.update({f"color.{k}": v for k, v in accent_colors_for_hex(self._accent, self._mode).items()})
        if over:
            validate_overrides(over)
        colors, metrics = resolve(self._document, self._mode, overrides=over)
        extra = resolve_extensions([self._document], colors, metrics, self._density)
        self._revision += 1
        return ThemeSnapshot(
            theme_id=self._document.get("id", self._preset),
            mode=self._mode,
            colors=colors,
            metrics=metrics,
            revision=self._revision,
            **extra,
        )

    def _apply(self) -> None:
        sheet = build_stylesheet(self._snapshot)
        if sheet != self._owned_sheet:
            self._owned_sheet = sheet
            self._window.setStyleSheet(sheet)

    def _commit(self) -> None:
        self._snapshot = self._resolve_snapshot()
        self._apply()
        self.theme_changed.emit(self._snapshot)
