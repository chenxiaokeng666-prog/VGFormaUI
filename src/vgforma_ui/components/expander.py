"""Expander: general-purpose collapsible container beyond settings."""
from __future__ import annotations

from collections.abc import Mapping

from PySide6.QtWidgets import QVBoxLayout, QWidget

from vgforma_ui.components.settings import SettingsExpander


class Expander(SettingsExpander):
    """Collapsible card or plain section holding any content widget.

        expander = Expander("Details", body_widget, expanded=False)
        expander.expanded_changed.connect(on_toggle)
    """

    def __init__(
        self,
        title: str,
        content: QWidget,
        parent: QWidget | None = None,
        *,
        expanded: bool = False,
        card: bool = True,
        padding: int = 12,
        style: Mapping[str, object] | None = None,
        look: str | None = None,
    ) -> None:
        wrapper = content
        if padding > 0:
            host = QWidget()
            box = QVBoxLayout(host)
            box.setContentsMargins(padding, padding, padding, padding)
            box.setSpacing(0)
            box.addWidget(content)
            wrapper = host
        super().__init__(title, wrapper, parent, expanded=expanded, card=card, style=style, look=look)
        self._body = content

    def content(self) -> QWidget:
        return self._body
