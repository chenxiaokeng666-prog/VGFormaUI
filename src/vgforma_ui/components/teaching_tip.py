"""TeachingTip: anchored onboarding callout bubble built on PopupSurface."""
from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QHBoxLayout, QWidget

from vgforma_ui.components._popup import PopupSurface
from vgforma_ui.components.button import Button
from vgforma_ui.components.icons import Icon, IconButton
from vgforma_ui.components.text import Text


class TeachingTip(PopupSurface):
    """Anchored callout bubble for onboarding tips and feature hints.

        tip = TeachingTip("Quick filters", "Click a chip to narrow results.", action_text="Got it")
        tip.show_near(filter_button)
    """

    action_clicked = Signal()

    def __init__(
        self,
        title: str,
        message: str,
        parent: QWidget | None = None,
        *,
        icon: str | None = "info",
        action_text: str = "",
        dismissible: bool = True,
    ) -> None:
        if not title.strip():
            raise ValueError("TeachingTip requires a title")
        super().__init__(parent)
        self.setMaximumWidth(340)
        layout = self.content_layout()
        layout.setSpacing(8)

        header = QHBoxLayout()
        header.setContentsMargins(0, 0, 0, 0)
        header.setSpacing(8)
        if icon:
            header.addWidget(Icon(icon, tone="accent", parent=self))
        header.addWidget(Text(title, variant="heading", parent=self), 1)
        if dismissible:
            close_btn = IconButton("close", self.tr("Close"), self)
            close_btn.clicked.connect(self.close)
            header.addWidget(close_btn)
        layout.addLayout(header)

        if message:
            layout.addWidget(Text(message, variant="body", parent=self))

        self._action: Button | None = None
        if action_text:
            actions = QHBoxLayout()
            actions.setContentsMargins(0, 0, 0, 0)
            actions.addStretch(1)
            self._action = Button(action_text, variant="primary", size="sm", parent=self)
            self._action.clicked.connect(self._on_action)
            actions.addWidget(self._action)
            layout.addLayout(actions)

    def show_near(self, anchor: QWidget) -> None:
        self.open_for(anchor)

    def _on_action(self) -> None:
        self.action_clicked.emit()
        self.close()
