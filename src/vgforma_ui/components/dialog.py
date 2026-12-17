"""ContentDialog and ConfirmDialog: themed modal dialogs on QDialog."""
from __future__ import annotations

from functools import partial

from PySide6.QtCore import QEvent, QObject, QPoint, QRect, QRectF, Qt, Signal
from PySide6.QtGui import QHideEvent, QKeyEvent, QPainter, QPaintEvent, QPen, QShowEvent
from PySide6.QtWidgets import QDialog, QFrame, QHBoxLayout, QScrollArea, QVBoxLayout, QWidget
from shiboken6 import isValid

from vgforma_ui.components._base import mark_scrollbars, themed
from vgforma_ui.components._styleable import styleable
from vgforma_ui.components._styleable import tokens as control_tokens
from vgforma_ui.components.button import Button
from vgforma_ui.components.card import FormField
from vgforma_ui.components.text import Text
from vgforma_ui.components.text_input import TextInput
from vgforma_ui.theme.colors import to_qcolor
from vgforma_ui.theme.tokens import ThemeSnapshot

_SECONDARY = 2  # QDialog result code; 0 and 1 are Rejected and Accepted


def _required(name: str, value: str) -> str:
    if not value.strip():
        raise ValueError(f"{name} must not be empty")
    return value


class _Scrim(QWidget):
    """Dims a window while a dialog is open over it. Input is already blocked by the dialog's modality."""

    def __init__(self, window: QWidget) -> None:
        super().__init__(window)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)

    def paintEvent(self, event: QPaintEvent) -> None:
        with QPainter(self) as painter:
            painter.fillRect(self.rect(), to_qcolor(control_tokens(self, "dialog").color("scrim")))


@styleable
class ContentDialog(QDialog):
    """A modal dialog with a title, a message, optional content and up to three buttons.

        dialog = ContentDialog("Rename collection", window, primary_text="Rename")
        dialog.set_content(FormField("Name", name_input))
        dialog.accepted.connect(rename)
        dialog.open()

    Use ``open()`` and the signals. ``exec()`` also works. After it closes, :meth:`choice` says which way.
    """

    secondary_triggered = Signal()

    def __init__(self, title: str, parent: QWidget | None = None, *, message: str = "", primary_text: str = "OK",
                 secondary_text: str = "", cancel_text: str | None = None) -> None:
        _required("title", title)
        _required("primary_text", primary_text)
        super().__init__(parent, Qt.WindowType.Dialog | Qt.WindowType.FramelessWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setWindowModality(Qt.WindowModality.WindowModal if parent is not None
                               else Qt.WindowModality.ApplicationModal)
        self.setWindowTitle(title)
        self.setAccessibleName(title)
        self.setAccessibleDescription(message)
        self._choice = ""
        self._scrim: _Scrim | None = None
        self._watched: QWidget | None = None
        self._content: QWidget | None = None
        self._placing = False

        self._title = Text(title, variant="heading")
        self._message = Text(message)
        self._message.setVisible(bool(message))
        self._body = QWidget()
        self._body_layout = QVBoxLayout(self._body)
        self._body_layout.setContentsMargins(0, 0, 0, 0)
        self._body_layout.addWidget(self._message)
        self._body_layout.addStretch(1)
        self._scroll = QScrollArea()
        self._scroll.setFrameShape(QFrame.Shape.NoFrame)
        self._scroll.setWidgetResizable(True)
        self._scroll.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self._scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        mark_scrollbars(self._scroll)
        self._scroll.setWidget(self._body)
        self._scroll.viewport().setAutoFillBackground(False)
        self._body.setAutoFillBackground(False)

        self._primary = Button(primary_text)
        self._primary.clicked.connect(self.accept)
        self._secondary = Button(secondary_text, variant="outline")
        self._secondary.clicked.connect(self._choose_secondary)
        self._secondary.setVisible(bool(secondary_text))
        cancel = self.tr("Cancel") if cancel_text is None else cancel_text
        self._cancel = Button(cancel, variant="outline")
        self._cancel.clicked.connect(self.reject)
        self._cancel.setVisible(bool(cancel))
        self._primary.setDefault(True)

        self._buttons = QHBoxLayout()
        self._buttons.addStretch(1)
        for button in (self._primary, self._secondary, self._cancel):
            self._buttons.addWidget(button)

        layout = QVBoxLayout(self)
        layout.addWidget(self._title)
        layout.addWidget(self._scroll)
        layout.addLayout(self._buttons)
        self._body.installEventFilter(self)
        self._apply_theme(themed(self))

    def title(self) -> str:
        return self._title.text()

    def message(self) -> str:
        return self._message.text()

    def set_message(self, text: str) -> None:
        if text != self._message.text():
            self._message.setText(text)
            self._message.setVisible(bool(text))
            self.setAccessibleDescription(text)

    def content(self) -> QWidget | None:
        return self._content

    def set_content(self, widget: QWidget | None) -> None:
        """Show ``widget`` under the message. The dialog owns it; a previous content widget is deleted."""
        if widget is self._content:
            return
        if self._content is not None:
            self._body_layout.removeWidget(self._content)
            self._content.hide()
            self._content.deleteLater()
        self._content = widget
        if widget is not None:
            self._body_layout.insertWidget(1, widget)

    def is_primary_enabled(self) -> bool:
        return self._primary.isEnabled()

    def set_primary_enabled(self, enabled: bool) -> None:
        self._primary.setEnabled(enabled)

    def choice(self) -> str:
        """``"primary"``, ``"secondary"`` or ``"cancel"`` once closed, and ``""`` before that."""
        return self._choice

    def accept(self) -> None:
        if self._primary.isEnabled():
            super().accept()

    def done(self, result: int) -> None:
        self._choice = {QDialog.DialogCode.Accepted.value: "primary", _SECONDARY: "secondary"}.get(result, "cancel")
        super().done(result)

    def _choose_secondary(self) -> None:
        self.secondary_triggered.emit()
        self.done(_SECONDARY)

    def _initial_focus(self) -> QWidget:
        if self._content is not None:
            widget = self._content
            candidates = [widget, *widget.findChildren(QWidget)]
            for candidate in candidates:
                if (candidate.focusPolicy() & Qt.FocusPolicy.TabFocus and candidate.isEnabled()
                        and candidate.isVisibleTo(self)):
                    return candidate
        return self._primary if self._primary.isEnabled() else self._cancel

    def _place(self) -> None:
        if self._placing:
            return
        self._placing = True
        try:
            t = control_tokens(self, "dialog")
            margin, pad, gap = t.metric("margin"), t.metric("padding"), t.metric("gap")
            parent = self.parentWidget()
            if parent is not None:
                window = parent.window()
                area = QRect(window.mapToGlobal(QPoint(0, 0)), window.size())
            else:
                area = self.screen().availableGeometry()
            width = max(1, min(t.metric("width"), area.width() - 2 * margin))
            inner = max(1, width - 2 * pad)
            title_height = self._title.heightForWidth(inner)
            buttons_height = self._buttons.sizeHint().height()
            body = self._body_layout
            body.activate()
            wanted = body.totalHeightForWidth(inner) if body.hasHeightForWidth() else body.totalSizeHint().height()
            has_body = self._content is not None or bool(self._message.text())
            chrome = 2 * pad + title_height + buttons_height + gap * (2 if has_body else 1)
            body_height = min(wanted, max(0, area.height() - 2 * margin - chrome)) if has_body else 0
            self._scroll.setVisible(has_body)
            self._scroll.setFixedHeight(body_height)
            height = chrome + body_height
            self.setFixedSize(width, height)
            self.move(area.x() + (area.width() - width) // 2, area.y() + (area.height() - height) // 2)
        finally:
            self._placing = False

    def showEvent(self, event: QShowEvent) -> None:
        if not event.spontaneous():
            self._choice = ""
            self._place()
            parent = self.parentWidget()
            if parent is not None:
                self._watched = parent.window()
                self._watched.installEventFilter(self)
                self._scrim = _Scrim(self._watched)
                self._scrim.setGeometry(self._watched.rect())
                self._scrim.show()
                self._scrim.raise_()
            self._initial_focus().setFocus(Qt.FocusReason.ActiveWindowFocusReason)
        super().showEvent(event)
        if not event.spontaneous():
            # QDialog centres itself on show; put it back where the layout says.
            self._place()

    def hideEvent(self, event: QHideEvent) -> None:
        super().hideEvent(event)
        if event.spontaneous():
            return
        if self._watched is not None and isValid(self._watched):
            self._watched.removeEventFilter(self)
        self._watched = None
        if self._scrim is not None and isValid(self._scrim):
            self._scrim.hide()
            self._scrim.deleteLater()
        self._scrim = None

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        kind = event.type()
        if watched is self._watched and kind in (QEvent.Type.Resize, QEvent.Type.Move):
            if self._scrim is not None:
                self._scrim.setGeometry(self._watched.rect())
            self._place()
        elif watched is self._body and kind == QEvent.Type.LayoutRequest and self.isVisible():
            self._place()
        return super().eventFilter(watched, event)

    def _apply_theme(self, theme: ThemeSnapshot) -> None:
        t = control_tokens(self, "dialog", theme)
        pad = t.metric("padding")
        self.layout().setContentsMargins(pad, pad, pad, pad)
        self.layout().setSpacing(t.metric("gap"))
        self._body_layout.setSpacing(t.metric("gap"))
        self._buttons.setSpacing(theme.space(2))
        if self.isVisible():
            self._place()
            if self._scrim is not None:
                self._scrim.update()
        self.update()

    def paintEvent(self, event: QPaintEvent) -> None:
        t = control_tokens(self, "dialog")
        border, radius = t.metric("border_width"), t.metric("radius")
        half = border / 2
        with QPainter(self) as painter:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            painter.setPen(QPen(to_qcolor(t.color("border")), border) if border else Qt.PenStyle.NoPen)
            painter.setBrush(to_qcolor(t.color("background")))
            painter.drawRoundedRect(QRectF(self.rect()).adjusted(half, half, -half, -half), radius, radius)


@partial(styleable, name="ContentDialog")
class ConfirmDialog(ContentDialog):
    """Asks before an action that is hard to undo.

        confirm = ConfirmDialog("Delete this collection?", window, confirm_text="Delete", danger=True,
                                message="The photos stay on your disk.")
        confirm.accepted.connect(delete_collection)
        confirm.open()

    ``danger`` opens with Cancel focused, so a stray Enter does nothing harmful. ``type_to_confirm`` also requires the
    user to type that text first; until they have, ``accept()`` does nothing.
    """

    def __init__(self, title: str, parent: QWidget | None = None, *, confirm_text: str, message: str = "",
                 cancel_text: str | None = None, danger: bool = False, type_to_confirm: str = "") -> None:
        _required("confirm_text", confirm_text)
        if type_to_confirm and type_to_confirm != type_to_confirm.strip():
            raise ValueError("type_to_confirm must not start or end with spaces")
        if cancel_text is not None:
            _required("cancel_text", cancel_text)
        super().__init__(title, parent, message=message, primary_text=confirm_text, cancel_text=cancel_text)
        self._danger = danger
        self._phrase = type_to_confirm
        self._field: TextInput | None = None
        if danger:
            self._primary.set_variant("danger")
            self._primary.setDefault(False)
            self._cancel.setDefault(True)
        if type_to_confirm:
            self._field = TextInput()
            self._field.textChanged.connect(self._check_phrase)
            self._field.installEventFilter(self)
            self.set_content(FormField(self.tr("Type {} to confirm").format(type_to_confirm), self._field))
            self._check_phrase()

    def is_danger(self) -> bool:
        return self._danger

    def type_to_confirm(self) -> str:
        return self._phrase

    def set_primary_enabled(self, enabled: bool) -> None:
        super().set_primary_enabled(enabled and self._phrase_matches())

    def set_content(self, widget: QWidget | None) -> None:
        if getattr(self, "_field", None) is not None and self._content is not None:
            raise RuntimeError("A typed confirmation already uses the content area")
        super().set_content(widget)

    def _phrase_matches(self) -> bool:
        return self._field is None or self._field.text().strip() == self._phrase

    def _check_phrase(self) -> None:
        self._primary.setEnabled(self._phrase_matches())

    def accept(self) -> None:
        if self._phrase_matches():
            super().accept()

    def _initial_focus(self) -> QWidget:
        if self._field is not None:
            return self._field
        return self._cancel if self._danger else self._primary

    def showEvent(self, event: QShowEvent) -> None:
        if not event.spontaneous() and self._field is not None:
            self._field.clear()
        super().showEvent(event)

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        field = getattr(self, "_field", None)
        if (field is not None and watched is field and event.type() == QEvent.Type.KeyPress
                and isinstance(event, QKeyEvent) and event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter)):
            if not event.isAutoRepeat():
                self.accept()
            return True
        return super().eventFilter(watched, event)
