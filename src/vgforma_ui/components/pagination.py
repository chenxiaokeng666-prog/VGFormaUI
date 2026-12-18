"""Pagination and Stepper navigation controls."""
from __future__ import annotations

from collections.abc import Sequence

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QHBoxLayout, QWidget

from vgforma_ui.components._base import set_props
from vgforma_ui.components.badge import Badge
from vgforma_ui.components.button import Button
from vgforma_ui.components.icons import IconButton
from vgforma_ui.components.text import Separator, Text


class Pagination(QWidget):
    """Page-number navigator with previous/next controls.

        pager = Pagination(total_pages=10, current_page=1)
        pager.page_changed.connect(load_page)
    """

    page_changed = Signal(int)

    def __init__(
        self,
        total_pages: int = 1,
        current_page: int = 1,
        parent: QWidget | None = None,
        *,
        max_buttons: int = 7,
    ) -> None:
        if total_pages < 1:
            raise ValueError("total_pages must be at least 1")
        super().__init__(parent)
        set_props(self, vgf="pagination")
        self._total = int(total_pages)
        self._current = max(1, min(self._total, int(current_page)))
        self._max_buttons = max(3, int(max_buttons))
        self._widgets: list[QWidget] = []

        self._prev = IconButton("chevron-left", self.tr("Previous page"), self)
        self._prev.clicked.connect(lambda: self._user_go(self._current - 1))
        self._next = IconButton("chevron-right", self.tr("Next page"), self)
        self._next.clicked.connect(lambda: self._user_go(self._current + 1))

        self._layout = QHBoxLayout(self)
        self._layout.setContentsMargins(0, 0, 0, 0)
        self._layout.setSpacing(4)
        self._layout.addWidget(self._prev)
        self._layout.addWidget(self._next)
        self._rebuild()

    def current_page(self) -> int:
        return self._current

    def total_pages(self) -> int:
        return self._total

    def set_page(self, page: int) -> None:
        """Set current page programmatically without emitting :attr:`page_changed`."""
        self._current = max(1, min(self._total, int(page)))
        self._rebuild()

    def set_total_pages(self, total: int) -> None:
        if total < 1:
            raise ValueError("total_pages must be at least 1")
        self._total = int(total)
        self._current = min(self._current, self._total)
        self._rebuild()

    def _user_go(self, page: int) -> None:
        target = max(1, min(self._total, int(page)))
        if target == self._current:
            return
        self._current = target
        self._rebuild()
        self.page_changed.emit(self._current)

    def _rebuild(self) -> None:
        for w in self._widgets:
            self._layout.removeWidget(w)
            w.deleteLater()
        self._widgets.clear()

        half = self._max_buttons // 2
        start = max(1, min(self._current - half, self._total - self._max_buttons + 1))
        end = min(self._total, start + self._max_buttons - 1)
        for p in range(start, end + 1):
            btn = Button(str(p), variant="primary" if p == self._current else "ghost", size="sm", parent=self)
            btn.clicked.connect(lambda _=False, target=p: self._user_go(target))
            self._layout.insertWidget(self._layout.indexOf(self._next), btn)
            self._widgets.append(btn)
        self._prev.setEnabled(self._current > 1)
        self._next.setEnabled(self._current < self._total)


class Stepper(QWidget):
    """Multi-step progress header showing completed, active and upcoming steps.

        stepper = Stepper(["Choose folders", "Index", "Ready"], current_step=1)
    """

    step_changed = Signal(int)

    def __init__(
        self,
        steps: Sequence[str],
        parent: QWidget | None = None,
        *,
        current_step: int = 0,
    ) -> None:
        if not steps:
            raise ValueError("Stepper requires at least one step")
        super().__init__(parent)
        set_props(self, vgf="stepper")
        self._steps = [str(s) for s in steps]
        self._current = max(0, min(len(self._steps) - 1, int(current_step)))
        self._widgets: list[QWidget] = []

        self._layout = QHBoxLayout(self)
        self._layout.setContentsMargins(0, 0, 0, 0)
        self._layout.setSpacing(8)
        self._rebuild()

    def current_step(self) -> int:
        return self._current

    def set_step(self, step: int) -> None:
        """Set active step programmatically without emitting :attr:`step_changed`."""
        self._current = max(0, min(len(self._steps) - 1, int(step)))
        self._rebuild()

    def next_step(self) -> None:
        if self._current < len(self._steps) - 1:
            self._current += 1
            self._rebuild()
            self.step_changed.emit(self._current)

    def previous_step(self) -> None:
        if self._current > 0:
            self._current -= 1
            self._rebuild()
            self.step_changed.emit(self._current)

    def _rebuild(self) -> None:
        for w in self._widgets:
            self._layout.removeWidget(w)
            w.deleteLater()
        self._widgets.clear()

        for index, title in enumerate(self._steps):
            if index > 0:
                sep = Separator(parent=self)
                sep.setMinimumWidth(24)
                self._layout.addWidget(sep, 1, Qt.AlignmentFlag.AlignVCenter)
                self._widgets.append(sep)
            tone = "success" if index < self._current else "accent" if index == self._current else "neutral"
            badge = Badge(str(index + 1), tone=tone, parent=self)
            label = Text(title, variant="heading" if index == self._current else "muted", parent=self)
            self._layout.addWidget(badge)
            self._layout.addWidget(label)
            self._widgets.extend([badge, label])
