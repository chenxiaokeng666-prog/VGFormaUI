"""Row, Column and Page: thin, typed wrappers over QHBoxLayout / QVBoxLayout using spacing tokens.

    Row(search_box, Spacer(), Button("Search"), gap=2)

Children may be widgets, layouts, :class:`Spacer` (flexible space) or :class:`Gap` (fixed space in spacing steps).
These are Qt box layouts, not CSS flexbox.
"""
from __future__ import annotations

from dataclasses import dataclass

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QBoxLayout, QHBoxLayout, QLayout, QVBoxLayout, QWidget

from vgforma_ui.components._base import check_choice, set_props, themed
from vgforma_ui.theme.tokens import METRIC_KEYS, ThemeSnapshot


@dataclass(frozen=True)
class Spacer:
    """Flexible space that takes up the remaining room (``stretch`` shares it between spacers)."""

    stretch: int = 1


@dataclass(frozen=True)
class Gap:
    """Fixed space of ``step`` spacing units (e.g. ``Gap(4)`` = 16 px in the default theme)."""

    step: int = 2


Child = QWidget | QLayout | Spacer | Gap

_ALIGN = {
    "start": (Qt.AlignmentFlag.AlignTop, Qt.AlignmentFlag.AlignLeft),
    "center": (Qt.AlignmentFlag.AlignVCenter, Qt.AlignmentFlag.AlignHCenter),
    "end": (Qt.AlignmentFlag.AlignBottom, Qt.AlignmentFlag.AlignRight),
}


def _check_step(name: str, step: int) -> int:
    if str(step) not in METRIC_KEYS["spacing"]:
        raise ValueError(f"{name} must be a spacing step ({', '.join(METRIC_KEYS['spacing'])}); got {step!r}")
    return step


class _Box(QWidget):
    _horizontal = True

    def __init__(
        self,
        *children: Child,
        gap: int = 2,
        padding: int = 0,
        align: str | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._gap = _check_step("gap", gap)
        self._padding = _check_step("padding", padding)
        self._align = check_choice("align", align, _ALIGN) if align else None
        self._fixed: list[tuple[int, int]] = []  # (layout index, step) for Gap items, re-sized on theme change
        if self._horizontal:
            QHBoxLayout(self)
        else:
            QVBoxLayout(self)
        self._apply_theme(themed(self))
        for child in children:
            self.add(child)

    def box(self) -> QBoxLayout:
        """The underlying Qt layout."""
        return self.layout()  # type: ignore[return-value]

    def add(self, child: Child, stretch: int = 0) -> None:
        lay = self.box()
        if isinstance(child, Spacer):
            lay.addStretch(child.stretch)
        elif isinstance(child, Gap):
            from vgforma_ui.theme.manager import current_theme

            self._fixed.append((lay.count(), _check_step("Gap", child.step)))
            lay.addSpacing(current_theme().space(child.step))
        elif isinstance(child, QLayout):
            lay.addLayout(child, stretch)
        elif isinstance(child, QWidget):
            align = Qt.AlignmentFlag(0)
            if self._align:
                v, h = _ALIGN[self._align]
                align = v if self._horizontal else h
            lay.addWidget(child, stretch, align)
        else:
            raise TypeError(f"Row/Column children must be widgets, layouts, Spacer or Gap; got {type(child).__name__}")

    def _apply_theme(self, t: ThemeSnapshot) -> None:
        lay = self.layout()
        lay.setSpacing(t.space(self._gap))
        p = t.space(self._padding)
        lay.setContentsMargins(p, p, p, p)
        for index, step in getattr(self, "_fixed", []):
            item = lay.itemAt(index)
            if item is not None and item.spacerItem() is not None:
                size = t.space(step)
                if self._horizontal:
                    item.spacerItem().changeSize(size, 0)
                else:
                    item.spacerItem().changeSize(0, size)
        lay.invalidate()


class Row(_Box):
    """Horizontal box layout. ``align`` sets the vertical alignment of children."""

    _horizontal = True


class Column(_Box):
    """Vertical box layout. ``align`` sets the horizontal alignment of children."""

    _horizontal = False


class Page(QWidget):
    """A canvas-coloured background with padding: use as a window's central widget."""

    def __init__(self, content: QWidget | None = None, *, padding: int = 6, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._padding = _check_step("padding", padding)
        set_props(self, vgf="page")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        QVBoxLayout(self)
        self._apply_theme(themed(self))
        if content is not None:
            self.set_content(content)

    def set_content(self, content: QWidget) -> None:
        lay = self.layout()
        while lay.count():
            item = lay.takeAt(0)
            if item.widget() is not None:
                item.widget().setParent(None)
        lay.addWidget(content)

    def _apply_theme(self, t: ThemeSnapshot) -> None:
        p = t.space(self._padding)
        self.layout().setContentsMargins(p, p, p, p)
