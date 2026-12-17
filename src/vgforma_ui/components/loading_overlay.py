"""Busy and cancellation feedback local to a panel."""
from __future__ import annotations

from collections.abc import Sequence

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QAccessible, QAccessibleAnnouncementEvent, QKeySequence, QResizeEvent, QShortcut
from PySide6.QtWidgets import QApplication, QFrame, QHBoxLayout, QScrollArea, QStackedWidget, QVBoxLayout, QWidget
from shiboken6 import isValid

from vgforma_ui.components._base import repolish, set_props, themed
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
        show_delay_ms: int = 180,
    ) -> None:
        if not 0 <= show_delay_ms <= 2_147_483_647:
            raise ValueError("Invalid loading overlay delay")
        super().__init__(parent)
        self._show_timer = QTimer(self)
        self._show_timer.setSingleShot(True)
        self._show_timer.setTimerType(Qt.TimerType.PreciseTimer)
        self._show_timer.setInterval(show_delay_ms)
        self._show_timer.timeout.connect(self._reveal)
        self._announce_timer = QTimer(self)
        self._announce_timer.setSingleShot(True)
        self._announce_timer.setInterval(900)
        self._announce_timer.timeout.connect(self._flush_announcement)
        self._pending_announcement = ""
        self._last_announcement = ""
        self._steps: tuple[str, ...] = ()
        self._step_rows: list[tuple[Row, QStackedWidget, Text]] = []
        self._step_index = 0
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
        self._cover.setAccessibleName(self.tr("Task in progress"))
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
        self._step_list = Column(gap=0)
        self._step_list.hide()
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
            badge_layout.addWidget(Icon(icon, role="accent_text"), alignment=Qt.AlignmentFlag.AlignCenter)
            self._badge = badge
            header = Row(badge, title, gap=3, align="center")
            header.box().setStretch(1, 1)
        else:
            self._badge = None
            header = title
        self._actions = Row(self._status, Spacer(), self._cancel, gap=2, align="center")
        self._panel = Card(header, self._step_list, self._bar, self._actions, elevation="raised")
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

    def begin(
        self, message: str, *, detail: str = "", cancellable: bool = False, steps: Sequence[str] = (),
    ) -> None:
        """Block panel input immediately and reveal the overlay after the configured delay."""
        if self._busy:
            raise RuntimeError("LoadingOverlay already has an active operation")
        if isinstance(steps, str):
            raise TypeError("steps must be a sequence of labels")
        labels = tuple(steps)
        if any(not step.strip() for step in labels):
            raise ValueError("Step labels must be nonempty")
        self._busy = True
        self._cancelling = False
        self._was_disabled = self._content.testAttribute(Qt.WidgetAttribute.WA_ForceDisabled)
        focus = QApplication.focusWidget()
        in_content = focus is self._content or (focus is not None and self._content.isAncestorOf(focus))
        self._restore_focus = focus if in_content else None
        self._last_announcement = ""
        self._set_steps(labels)
        self.set_message(message, detail=detail)
        self.set_progress(None)
        self._status.hide()
        self._actions.setVisible(cancellable)
        self._cancel.setVisible(cancellable)
        self._cancel.setEnabled(cancellable)
        self._cancel_shortcut.setEnabled(False)
        if in_content:
            self.setFocus(Qt.FocusReason.OtherFocusReason)
        self._content.setEnabled(False)
        if self._show_timer.interval() == 0:
            self._reveal()
        else:
            self._show_timer.start()

    def _reveal(self) -> None:
        if not self._busy:
            return
        retained_focus = self.hasFocus()
        self._cover.setGeometry(self.rect())
        self._cover.show()
        self._cover.raise_()
        self._scroller.verticalScrollBar().setValue(0)
        self._scroller.horizontalScrollBar().setValue(0)
        cancellable = not self._cancel.isHidden() and self._cancel.isEnabled()
        self._cancel_shortcut.setEnabled(cancellable)
        if retained_focus:
            target = self._cancel if cancellable else self._cover
            target.setFocus(Qt.FocusReason.OtherFocusReason)
            if cancellable:
                self._scroller.ensureWidgetVisible(self._cancel, 0, 0)
        message = self._status.text() if self._cancelling else self._heading.text()
        if self._step_index and not self._cancelling:
            message = f"{message}. {self._step_announcement()}"
        self._announce_now(message)

    def set_message(self, message: str, *, detail: str = "") -> None:
        changed_step = message != self._heading.text()
        self._heading.setText(message)
        self._detail.setText(detail)
        self._detail.setVisible(bool(detail))
        if changed_step:
            self._queue_announcement(message)

    def _set_steps(self, steps: tuple[str, ...]) -> None:
        for row, _, _ in self._step_rows:
            self._step_list.box().removeWidget(row)
            row.hide()
            row.deleteLater()
        self._steps = steps
        self._step_index = 1 if steps else 0
        self._step_rows.clear()
        for index, step in enumerate(steps, start=1):
            marker = QStackedWidget()
            marker.addWidget(Icon("check", role="success"))
            marker.addWidget(Icon("forward", role="accent"))
            ordinal = Text(self.locale().toString(index), variant="muted", wrap=False)
            ordinal.setAlignment(Qt.AlignmentFlag.AlignCenter)
            marker.addWidget(ordinal)
            label = Text(step, variant="muted")
            row = Row(marker, label, gap=2, align="center")
            row.box().setStretch(1, 1)
            self._step_rows.append((row, marker, label))
            self._step_list.add(row)
        self._step_list.setVisible(bool(steps))
        self._update_step_rows()

    def set_step(self, index: int, *, detail: str = "") -> None:
        """Select a one-based step. A new step starts with indeterminate progress."""
        if not self._busy or not 1 <= index <= len(self._steps):
            raise ValueError("Step index is outside the active task")
        if index != self._step_index:
            self._step_index = index
            self._update_step_rows()
            self.set_progress(None)
            self._queue_announcement(self._step_announcement())
        self._detail.setText(detail)
        self._detail.setVisible(bool(detail))

    def _update_step_rows(self) -> None:
        for index, (_, marker, label) in enumerate(self._step_rows, start=1):
            if index < self._step_index:
                marker.setCurrentIndex(0)
                state = self.tr("Completed")
            elif index == self._step_index:
                marker.setCurrentIndex(1)
                state = self.tr("Current")
            else:
                marker.setCurrentIndex(2)
                state = self.tr("Pending")
            label.setAccessibleName(
                self.tr("Step {} of {}. {}. {}").format(index, len(self._steps), label.text(), state),
            )
            if set_props(label, vgf_loading_step="current" if index == self._step_index else "other"):
                repolish(label)

    def _step_announcement(self) -> str:
        return self.tr("Step {} of {}. {}").format(
            self._step_index, len(self._steps), self._steps[self._step_index - 1],
        )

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
        self._announce_timer.stop()
        self._pending_announcement = ""
        self._announce_now(self._status.text())
        self.cancel_requested.emit()

    def finish(self) -> None:
        if not self._busy:
            return
        focus = QApplication.focusWidget()
        in_cover = focus in (self, self._cover) or (focus is not None and self._cover.isAncestorOf(focus))
        self._show_timer.stop()
        self._announce_timer.stop()
        self._pending_announcement = ""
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

    def _queue_announcement(self, message: str) -> None:
        if not self._cover.isVisible() or self._cancelling:
            return
        self._pending_announcement = message
        if not self._announce_timer.isActive():
            self._announce_timer.start()

    def _flush_announcement(self) -> None:
        message, self._pending_announcement = self._pending_announcement, ""
        self._announce_now(message)

    def _announce_now(self, message: str) -> None:
        if message and message != self._last_announcement and self._cover.isVisible():
            self._last_announcement = message
            QAccessible.updateAccessibility(QAccessibleAnnouncementEvent(self._cover, message))

    def _apply_theme(self, theme: ThemeSnapshot) -> None:
        margin = theme.space(3)
        self._cover_layout.setContentsMargins(margin, theme.space(2), margin, theme.space(2))
        self._panel.setMaximumWidth(theme.font_size("base") * 32)
        self._panel.body_layout().setSpacing(theme.space(3))
        if self._badge is not None:
            edge = max(theme.control_height("md"), theme.font_size("xl"))
            self._badge.setFixedSize(edge, edge)
