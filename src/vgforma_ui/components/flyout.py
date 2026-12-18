"""Flyout: anchored non-modal floating surface built on PopupSurface."""
from __future__ import annotations

from PySide6.QtCore import QPoint
from PySide6.QtWidgets import QWidget

from vgforma_ui.components._popup import PopupSurface
from vgforma_ui.components.text import Text


class Flyout(PopupSurface):
    """Non-modal floating panel anchored to a widget or global point.

        flyout = Flyout(panel, title="Filter options")
        flyout.show_near(button)
    """

    def __init__(
        self,
        content: QWidget,
        parent: QWidget | None = None,
        *,
        title: str = "",
    ) -> None:
        super().__init__(parent)
        self._content = content
        layout = self.content_layout()
        layout.setSpacing(8)
        if title:
            layout.addWidget(Text(title, variant="heading", parent=self))
        layout.addWidget(content)

    def content(self) -> QWidget:
        return self._content

    def show_near(self, anchor: QWidget) -> None:
        """Open the flyout aligned next to ``anchor``."""
        self.open_for(anchor)

    def show_at(self, point: QPoint, owner: QWidget) -> None:
        """Open the flyout at a global screen position."""
        self.open_at(point, owner)
