"""Shared control state helpers: error, read-only and selected."""
from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QWidget

from vgforma_ui.components._base import repolish, set_props


class ErrorStateMixin:
    """Shared ``error()`` / ``set_error()`` API with accessible description and ``invalid`` QSS property."""

    error_changed: Signal
    _error: str
    _description: str

    def _init_error_state(self) -> None:
        self._error = ""
        self._description = ""

    def error(self) -> str:
        return self._error

    def set_error(self: QWidget, message: str | None) -> None:  # type: ignore[misc]
        message = message or ""
        if message == self._error:
            return
        if not self._error:
            self._description = self.accessibleDescription()
        self._error = message
        self.setAccessibleDescription(message or self._description)
        if set_props(self, invalid="true" if message else "false"):
            repolish(self)
        self.error_changed.emit(message)


class SelectedStateMixin:
    """Shared ``is_selected()`` / ``set_selected()`` API for checkable controls."""

    def is_selected(self) -> bool:
        return bool(self.isChecked())  # type: ignore[attr-defined]

    def set_selected(self, selected: bool) -> None:
        if hasattr(self, "setCheckable") and not self.isCheckable():  # type: ignore[attr-defined]
            self.setCheckable(True)  # type: ignore[attr-defined]
        self.setChecked(bool(selected))  # type: ignore[attr-defined]
