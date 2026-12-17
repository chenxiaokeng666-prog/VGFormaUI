"""PasswordInput: a TextInput that hides what is typed, with a button to show it."""
from __future__ import annotations

from PySide6.QtCore import QEvent, Qt, Signal
from PySide6.QtGui import QHideEvent, QResizeEvent
from PySide6.QtWidgets import QLineEdit, QWidget

from vgforma_ui.components._styleable import styleable, tokens
from vgforma_ui.components.icons import IconButton, themed_icon
from vgforma_ui.components.text_input import TextInput
from vgforma_ui.theme.manager import current_theme
from vgforma_ui.theme.tokens import ThemeSnapshot


@styleable
class PasswordInput(TextInput):
    """A password or secret field.

        key = PasswordInput(placeholder="Secret access key")
        FormField("Secret key", key)

    The eye button shows the text. The field hides it again when it is disabled or goes off screen.
    """

    revealed_changed = Signal(bool)

    def __init__(
        self,
        text: str = "",
        parent: QWidget | None = None,
        *,
        placeholder: str = "",
        size: str = "md",
        revealable: bool = True,
    ) -> None:
        self._revealed = False
        self._revealable = bool(revealable)
        self.reveal_button: IconButton | None = None
        super().__init__(text, parent, placeholder=placeholder, size=size)
        self.setEchoMode(QLineEdit.EchoMode.Password)
        self.reveal_button = IconButton("eye", self.tr("Show password"), self)
        self.reveal_button.setCursor(Qt.CursorShape.ArrowCursor)
        # Tab reaches it; a click leaves the caret in the field.
        self.reveal_button.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        self.reveal_button.defaultAction().triggered.connect(lambda: self.set_revealed(not self._revealed))
        self.reveal_button.setVisible(self._revealable)
        self._apply_theme(current_theme())

    def is_revealed(self) -> bool:
        return self._revealed

    def set_revealed(self, revealed: bool) -> None:
        revealed = bool(revealed) and self._revealable and self.isEnabled()
        if revealed == self._revealed:
            return
        self._revealed = revealed
        self.setEchoMode(QLineEdit.EchoMode.Normal if revealed else QLineEdit.EchoMode.Password)
        self._sync_button()
        self.revealed_changed.emit(revealed)

    def is_revealable(self) -> bool:
        return self._revealable

    def set_revealable(self, revealable: bool) -> None:
        self._revealable = bool(revealable)
        if not self._revealable:
            self.set_revealed(False)
        self.reveal_button.setVisible(self._revealable)
        self._arrange()

    def _sync_button(self) -> None:
        button = self.reveal_button
        name = self.tr("Hide password") if self._revealed else self.tr("Show password")
        button._name = "eye-off" if self._revealed else "eye"
        action = button.defaultAction()
        action.setText(name)
        action.setToolTip(name)
        action.setIcon(themed_icon(button._name, role="icon_button.icon"))
        button.setAccessibleName(name)
        button._style_changed(current_theme())

    def _arrange(self) -> None:
        button = self.reveal_button
        if button is None:
            return
        t = tokens(self, "input")
        edge = t.metric("focus_width")
        height = self.height() if self.isVisible() else t.metric(f"height_{self._size}")
        side = max(0, height - 2 * edge)
        rtl = self.layoutDirection() == Qt.LayoutDirection.RightToLeft
        button.setFixedSize(side, side)
        button.move(edge if rtl else self.width() - edge - side, (height - side) // 2)
        room = side + edge if self._revealable else 0
        self.setTextMargins(room if rtl else 0, 0, 0 if rtl else room, 0)

    def _apply_theme(self, theme: ThemeSnapshot) -> None:
        super()._apply_theme(theme)
        button = self.reveal_button
        if button is None:
            return
        # On a restyled field the eye takes the field's text colour, so it stays visible on a dark background.
        if self.__dict__.get("_overrides"):
            wanted = {"foreground": tokens(self, "input", theme).color("foreground")}
            if button.style_overrides() != wanted:
                button.set_style_overrides(wanted)
        elif button.style_overrides():
            button.set_style_overrides(None)
        self._arrange()

    def resizeEvent(self, event: QResizeEvent) -> None:
        super().resizeEvent(event)
        self._arrange()

    def hideEvent(self, event: QHideEvent) -> None:
        self.set_revealed(False)
        super().hideEvent(event)

    def changeEvent(self, event: QEvent) -> None:
        super().changeEvent(event)
        kind = event.type()
        if kind == QEvent.Type.EnabledChange and not self.isEnabled():
            self.set_revealed(False)
        elif kind == QEvent.Type.LayoutDirectionChange:
            self._arrange()
        elif kind == QEvent.Type.StyleChange and getattr(self, "reveal_button", None) is not None:
            self._arrange()
