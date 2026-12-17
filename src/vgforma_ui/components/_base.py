"""Shared helpers for components. Internal: not part of the public API."""
from __future__ import annotations

from collections.abc import Iterable

from PySide6.QtWidgets import QAbstractScrollArea, QWidget

from vgforma_ui.theme.manager import current_theme, on_theme_changed
from vgforma_ui.theme.tokens import ThemeSnapshot


def repolish(widget: QWidget) -> None:
    """Re-apply the style sheet after a dynamic property changed. Never call from paint or resize."""
    style = widget.style()
    style.unpolish(widget)
    style.polish(widget)
    widget.update()


def check_choice(name: str, value: str, allowed: Iterable[str]) -> str:
    allowed = tuple(allowed)
    if value not in allowed:
        raise ValueError(f"{name} must be one of {', '.join(allowed)}; got {value!r}")
    return value


def themed(widget: QWidget) -> ThemeSnapshot:
    """Connect ``widget._apply_theme(snapshot)`` to theme changes and return the current snapshot."""
    on_theme_changed(widget, widget._apply_theme)  # type: ignore[attr-defined]
    return current_theme()


def set_props(widget: QWidget, **props: str) -> bool:
    """Set string dynamic properties; returns True when anything changed.

    Refuses names of built-in Qt properties (``size``, ``font``, ...): setting a string there silently fails and
    the style sheet rule never matches.
    """
    changed = False
    meta = widget.metaObject()
    for key, value in props.items():
        if meta.indexOfProperty(key) >= 0:
            raise ValueError(f"{key!r} is a built-in Qt property of {meta.className()}; use a vgf_ prefixed name")
        if widget.property(key) != value:
            widget.setProperty(key, value)
            changed = True
    return changed


def mark_scrollbars(area: QAbstractScrollArea) -> None:
    """Style scrollbars owned by a library view."""
    for bar in (area.verticalScrollBar(), area.horizontalScrollBar()):
        if set_props(bar, vgf="scrollbar"):
            repolish(bar)
