"""Busy and cancellation feedback local to a panel."""
from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QAccessible, QAccessibleAnnouncementEvent, QKeySequence, QResizeEvent, QShortcut
from PySide6.QtWidgets import QApplication, QFrame, QHBoxLayout, QScrollArea, QVBoxLayout, QWidget
from shiboken6 import isValid

from vgforma_ui.components._base import set_props, themed
from vgforma_ui.components.button import Button
from vgforma_ui.components.card import Card
from vgforma_ui.components.icons import Icon
from vgforma_ui.components.progress import ProgressBar
from vgforma_ui.components.text import Text
from vgforma_ui.layouts.boxes import Column, Row, Spacer
from vgforma_ui.theme.tokens import ThemeSnapshot


class LoadingOverlay(QWidget):
    """Wrap a panel and disable its content until the caller finishes the operation.

    Use on the GUI thread. A cancellation request leaves the panel busy until the
    caller acknowledges completion or cancellation by calling finish().
    """

    cancel_requested = Signal()

    def __init__(
        self, content: QWidget, parent: QWidget | None = None, *, icon: str | None = None,
    ) -> None:
        super().__init__(parent)
        self._busy = False
        self._cancelling = False
        self._was_disabled = False
        self._restore_focus: QWidget | None = None
        self._content = content
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(content)

        self._cover = QWidget(self)
        set_props(self._cover, vgf="loading-overlay")
        self._cover.setAttribute(Qt.WidgetAttribute.WA_StyledBackground)
        self._cover.setFocusPolicy(Qt.FocusPolicy.ClickFocus)
        cover_layout = QVBoxLayout(self._cover)
        cover_layout.setContentsMargins(0, 0, 0, 0)
        scroll = QScrollArea(self._cover)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setWidgetResizable(True)
        scroll.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        set_props(scroll, vgf="loading-scroll")
        self._scroller = scroll
        cover_layout.addWidget(scroll)
        body = QWidget()
        scroll.setWidget(body)
        body.setAutoFillBackground(False)
        scroll.viewport().setAutoFillBackground(False)
        self._cover_layout = QVBoxLayout(body)
        self._heading = Text("", variant="heading")
        self._detail = Text("", variant="muted")
        self._status = Text(self.tr("Cancelling…"), variant="muted")
        status_policy = self._status.sizePolicy()
        status_policy.setRetainSizeWhenHidden(True)
        self._status.setSizePolicy(status_policy)
        self._bar = ProgressBar(show_text=True)
        self._cancel = Button(self.tr("Cancel"), variant="secondary")
        self._cancel.clicked.connect(self.request_cancel)
        self._cancel_shortcut = QShortcut(QKeySequence(Qt.Key.Key_Escape), self._cover)
        self._cancel_shortcut.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
        self._cancel_shortcut.activated.connect(self.request_cancel)
        title = Column(self._heading, self._detail, gap=1)
        if icon is not None:
            badge = QFrame()
            set_props(badge, vgf="loading-icon")
            badge_layout = QVBoxLayout(badge)
            badge_layout.setContentsMargins(0, 0, 0, 0)
            badge_layout.addWidget(Icon(icon, role="selection_text"), alignment=Qt.AlignmentFlag.AlignCenter)
            self._badge = badge
            header = Row(badge, title, gap=3, align="center")
            header.box().setStretch(1, 1)
        else:
            self._badge = None
            header = title
        self._actions = Row(self._status, Spacer(), self._cancel, gap=2, align="center")
        self._panel = Card(header, self._bar, self._actions, elevation="raised")
        set_props(self._panel, vgf_loading_panel="true")
        row = QHBoxLayout()
        row.addStretch(1)
        row.addWidget(self._panel, 5)
        row.addStretch(1)
        self._cover_layout.addStretch()
        self._cover_layout.addLayout(row)
        self._cover_layout.addStretch()
        self._cover.hide()
        self._apply_theme(themed(self))

    def is_busy(self) -> bool:
        return self._busy

    def is_cancelling(self) -> bool:
        return self._cancelling

    def begin(self, message: str, *, detail: str = "", cancellable: bool = False) -> None:
        if self._busy:
            raise RuntimeError("LoadingOverlay already has an active operation")
        self._busy = True
        self._cancelling = False
        self._was_disabled = self._content.testAttribute(Qt.WidgetAttribute.WA_ForceDisabled)
        focus = QApplication.focusWidget()
        in_content = focus is self._content or (focus is not None and self._content.isAncestorOf(focus))
        self._restore_focus = focus if in_content else None
        self.set_message(message, detail=detail)
        self.set_progress(None)
        self._status.hide()
        self._actions.setVisible(cancellable)
        self._cancel.setVisible(cancellable)
        self._cancel.setEnabled(cancellable)
        self._cancel_shortcut.setEnabled(cancellable)
        self._cover.setGeometry(self.rect())
        self._cover.show()
        self._cover.raise_()
        self._scroller.verticalScrollBar().setValue(0)
        self._scroller.horizontalScrollBar().setValue(0)
        if in_content:
            target = self._cancel if cancellable else self._cover
            target.setFocus(Qt.FocusReason.OtherFocusReason)
            if cancellable:
                self._scroller.ensureWidgetVisible(self._cancel, 0, 0)
        self._content.setEnabled(False)
        self._announce(message)

    def set_message(self, message: str, *, detail: str = "") -> None:
        changed_step = message != self._heading.text()
        self._heading.setText(message)
        self._detail.setText(detail)
        self._detail.setVisible(bool(detail))
        self._cover.setAccessibleName(message)
        self._bar.setAccessibleDescription(message)
        if changed_step:
            self._announce(message)

    def set_progress(self, value: int | None, *, maximum: int = 100) -> None:
        if value is None:
            self._bar.setRange(0, 0)
            return
        if not 0 < maximum <= 2_147_483_647 or not 0 <= value <= maximum:
            raise ValueError("Progress requires 0 <= value <= maximum and a positive maximum")
        self._bar.setRange(0, maximum)
        self._bar.setValue(value)

    def request_cancel(self) -> None:
        if not self._busy or self._cancelling or not self._cancel.isEnabled():
            return
        self._cancelling = True
        if self._cancel.hasFocus():
            self._cover.setFocus(Qt.FocusReason.OtherFocusReason)
        self._cancel.setEnabled(False)
        self._cancel_shortcut.setEnabled(False)
        self._status.show()
        self._announce(self._status.text())
        self.cancel_requested.emit()

    def finish(self) -> None:
        if not self._busy:
            return
        focus = QApplication.focusWidget()
        in_cover = focus is self._cover or (focus is not None and self._cover.isAncestorOf(focus))
        self._busy = self._cancelling = False
        self._cancel_shortcut.setEnabled(False)
        self._content.setEnabled(not self._was_disabled)
        restore, self._restore_focus = self._restore_focus, None
        if (in_cover or focus is None) and restore is not None and isValid(restore):
            in_content = restore is self._content or self._content.isAncestorOf(restore)
            if in_content and restore.isEnabled() and restore.isVisible():
                restore.setFocus(Qt.FocusReason.OtherFocusReason)
        self._cover.hide()

    def resizeEvent(self, event: QResizeEvent) -> None:
        self._cover.setGeometry(self.rect())
        super().resizeEvent(event)

    def _announce(self, message: str) -> None:
        if message and self._cover.isVisible():
            QAccessible.updateAccessibility(QAccessibleAnnouncementEvent(self._cover, message))

    def _apply_theme(self, theme: ThemeSnapshot) -> None:
        margin = theme.space(3)
        self._cover_layout.setContentsMargins(margin, margin, margin, margin)
        self._panel.setMaximumWidth(theme.font_size("base") * 32)
        self._panel.body_layout().setSpacing(theme.space(3))
        if self._badge is not None:
            edge = max(theme.control_height("md"), theme.font_size("xl"))
            self._badge.setFixedSize(edge, edge)
