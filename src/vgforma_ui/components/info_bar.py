"""InfoBar: an inline message about the state of the page."""
from __future__ import annotations

from PySide6.QtGui import QColor
from PySide6.QtWidgets import QSizePolicy, QWidget

from vgforma_ui.components._base import check_choice
from vgforma_ui.components._notice import TONES, _check_title, _Notice
from vgforma_ui.components._styleable import styleable
from vgforma_ui.components._styleable import tokens as control_tokens
from vgforma_ui.theme.colors import to_qcolor


def _with_opacity(color: str, percent: int) -> QColor:
    result = to_qcolor(color)
    result.setAlphaF(result.alphaF() * percent / 100)
    return result


@styleable
class InfoBar(_Notice):
    """A message that belongs to the page and stays until it is dismissed.

    ``action`` adds a button; activating it emits ``action_triggered`` and leaves the bar in place. ``dismiss()`` and
    the close button hide the bar and emit ``dismissed``. ``show()`` brings it back.
    """

    _kind = "info_bar"

    def __init__(self, title: str, parent: QWidget | None = None, *, message: str = "", tone: str = "info",
                 action: str = "", closable: bool = True) -> None:
        super().__init__(title, parent, message, tone, action, closable)
        self.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)

    def set_title(self, text: str) -> None:
        if _check_title(text) != self._title.text():
            self._title.setText(text)
            self._changed()

    def set_message(self, text: str) -> None:
        if text != self._message.text():
            self._message.setText(text)
            self._message.setVisible(bool(text))
            self._changed()

    def set_tone(self, tone: str) -> None:
        if check_choice("tone", tone, TONES) != self._tone:
            self._tone = tone
            self._icon.set_tone(tone)
            self.update()
            self._changed()

    def set_action(self, text: str) -> None:
        if text != self._action.text():
            if not text:
                self._release_focus()
            self._action.setText(text)
            self._action.setVisible(bool(text))
            self.updateGeometry()

    def closable(self) -> bool:
        return not self._close.isHidden()

    def set_closable(self, closable: bool) -> None:
        if closable != self.closable():
            if not closable:
                self._release_focus()
            self._close.setVisible(closable)

    def _changed(self) -> None:
        self._describe()
        self.updateGeometry()
        if self.isVisible():
            self._announce()

    def dismiss(self) -> None:
        if self.isHidden():
            return
        self._release_focus()
        self.hide()
        self.dismissed.emit()

    def _fill_colors(self) -> tuple[QColor, ...]:
        t = control_tokens(self, "info_bar")
        tint = _with_opacity(t.color(self._tone), t.metric("tint_opacity"))
        return (to_qcolor(t.color("background")), tint)

    def _border_color(self) -> QColor:
        t = control_tokens(self, "info_bar")
        return _with_opacity(t.color(self._tone), t.metric("border_opacity"))
