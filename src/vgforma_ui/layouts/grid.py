"""Grid: 2D layout container with themed spacing and optional auto-placement."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QGridLayout, QWidget

from vgforma_ui.components._base import themed
from vgforma_ui.theme.tokens import ThemeSnapshot


class Grid(QWidget):
    """Two-dimensional grid container with theme-step spacing.

        grid = Grid(columns=3, gap=3)
        grid.add(card_a)
        grid.add(card_b, column_span=2)
    """

    def __init__(
        self,
        parent: QWidget | None = None,
        *,
        columns: int = 0,
        gap: int = 3,
        row_gap: int | None = None,
        column_gap: int | None = None,
    ) -> None:
        if columns < 0:
            raise ValueError("columns cannot be negative")
        super().__init__(parent)
        self._columns = int(columns)
        self._row_gap = gap if row_gap is None else row_gap
        self._col_gap = gap if column_gap is None else column_gap
        self._cursor = 0
        self._layout = QGridLayout(self)
        self._layout.setContentsMargins(0, 0, 0, 0)
        self._apply_theme(themed(self))

    def grid_layout(self) -> QGridLayout:
        return self._layout

    def set_column_stretch(self, column: int, stretch: int) -> None:
        self._layout.setColumnStretch(column, stretch)

    def set_row_stretch(self, row: int, stretch: int) -> None:
        self._layout.setRowStretch(row, stretch)

    def add(
        self,
        widget: QWidget,
        row: int | None = None,
        column: int | None = None,
        *,
        row_span: int = 1,
        column_span: int = 1,
        alignment: Qt.AlignmentFlag | None = None,
    ) -> None:
        """Add ``widget`` at ``(row, column)`` or auto-flow across ``columns``."""
        if row is None or column is None:
            if self._columns < 1:
                raise ValueError("specify row and column, or pass columns >= 1 for auto-flow")
            row = self._cursor // self._columns
            column = self._cursor % self._columns
            self._cursor += max(1, column_span)
        if alignment is not None:
            self._layout.addWidget(widget, row, column, row_span, column_span, alignment)
        else:
            self._layout.addWidget(widget, row, column, row_span, column_span)

    def _apply_theme(self, t: ThemeSnapshot) -> None:
        self._layout.setVerticalSpacing(t.space(self._row_gap))
        self._layout.setHorizontalSpacing(t.space(self._col_gap))
