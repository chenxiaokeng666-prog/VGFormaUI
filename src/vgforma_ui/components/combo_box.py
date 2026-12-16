"""Native combo box with a themed popup and a persistent current-value marker."""
from __future__ import annotations

from collections.abc import Sequence

from PySide6.QtCore import QModelIndex, QPointF, QRectF, QSize, Qt
from PySide6.QtGui import QPainter, QPaintEvent, QPen
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QStyle,
    QStyledItemDelegate,
    QStyleOptionViewItem,
    QWidget,
)

from vgforma_ui.components._base import set_props, themed
from vgforma_ui.theme.colors import to_qcolor
from vgforma_ui.theme.manager import current_theme
from vgforma_ui.theme.tokens import ThemeSnapshot


class _OptionDelegate(QStyledItemDelegate):
    def __init__(self, combo: QComboBox) -> None:
        super().__init__(combo)

    def sizeHint(self, option: QStyleOptionViewItem, index: QModelIndex) -> QSize:
        size = super().sizeHint(option, index)
        t = current_theme()
        return QSize(size.width() + t.space(6), max(size.height(), t.control_height()))

    def paint(self, painter: QPainter, option: QStyleOptionViewItem, index: QModelIndex) -> None:
        t = current_theme()
        opt = QStyleOptionViewItem(option)
        self.initStyleOption(opt, index)
        state = QStyle.StateFlag
        current = index.row() == self.parent().currentIndex()
        highlighted = opt.state & (state.State_Selected | state.State_MouseOver)
        rtl = opt.direction == Qt.LayoutDirection.RightToLeft
        pad = t.space(1)
        rect = QRectF(opt.rect).adjusted(pad, 0, -pad, 0)
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(Qt.PenStyle.NoPen)
        if current or highlighted:
            painter.setBrush(to_qcolor(t.color("selection" if current else "elevated")))
            painter.drawRoundedRect(rect, t.radius("sm"), t.radius("sm"))
        if current:
            bar = QRectF(rect)
            bar.setHeight(rect.height() / 2)
            bar.moveCenter(rect.center())
            bar.setWidth(t.border("emphasis") * 1.5)
            if rtl:
                bar.moveRight(rect.right())
            painter.setBrush(to_qcolor(t.color("accent")))
            painter.drawRoundedRect(bar, bar.width() / 2, bar.width() / 2)
        if current:
            opt.palette.setColor(opt.palette.ColorRole.Text, to_qcolor(t.color("selection_text")))
        # Keep Qt's icon, check state, text elision, font and disabled rendering.
        opt.state &= ~(state.State_Selected | state.State_MouseOver | state.State_HasFocus)
        opt.rect.adjust(t.space(3), 0, -t.space(3), 0)
        style = opt.widget.style() if opt.widget else QApplication.style()
        style.drawControl(QStyle.ControlElement.CE_ItemViewItem, opt, painter, opt.widget)
        painter.restore()


class ComboBox(QComboBox):
    """Single selection with native keyboard, model, item data and activation signals."""

    def __init__(self, label: str, items: Sequence[str] = (), parent: QWidget | None = None) -> None:
        if not label.strip():
            raise ValueError("ComboBox requires an accessible label")
        super().__init__(parent)
        self.setAccessibleName(label)
        set_props(self, vgf="combo")
        view = self.view()
        set_props(view, vgf="options")
        view.setMouseTracking(True)
        self.setItemDelegate(_OptionDelegate(self))
        self.addItems(list(items))
        self._apply_theme(themed(self))

    def _apply_theme(self, t: ThemeSnapshot) -> None:
        font = self.font()
        font.setPixelSize(t.font_size())
        self.setFont(font)
        self.setMinimumHeight(t.control_height())
        self.view().scheduleDelayedItemsLayout()
        self.updateGeometry()
        self.update()

    def paintEvent(self, event: QPaintEvent) -> None:
        if self.isEditable():
            super().paintEvent(event)
            return
        t = current_theme()
        rtl = self.layoutDirection() == Qt.LayoutDirection.RightToLeft
        offset = t.control_height() / 2
        x = offset if rtl else self.width() - offset
        y = self.height() / 2
        dy = t.space(1) / 2 * (-1 if self.view().isVisible() else 1)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        focus = self.hasFocus() or self.view().isVisible()
        fill = "elevated" if self.underMouse() else "surface"
        if not self.isEnabled():
            fill = "disabled_bg"
        stroke = t.border("emphasis" if focus else "standard")
        painter.setPen(QPen(to_qcolor(t.color("focus" if focus else "control_border")), stroke))
        painter.setBrush(to_qcolor(t.color(fill)))
        inset = stroke / 2
        rect = QRectF(self.rect()).adjusted(inset, inset, -inset, -inset)
        painter.drawRoundedRect(rect, t.radius("md"), t.radius("md"))
        color = t.color("text" if self.isEnabled() else "disabled_text")
        space = t.space(3)
        arrow = t.control_height()
        label = self.rect().adjusted(arrow if rtl else space, 0, -space if rtl else -arrow, 0)
        icon = self.itemIcon(self.currentIndex())
        if not icon.isNull():
            size = self.iconSize().boundedTo(label.size())
            left = label.right() - size.width() if rtl else label.left()
            icon.paint(painter, left, (self.height() - size.height()) // 2, size.width(), size.height())
            skip = size.width() + t.space(2)
            label.adjust(0 if rtl else skip, 0, -skip if rtl else 0, 0)
        text = self.currentText() if self.currentIndex() >= 0 else self.placeholderText()
        painter.setPen(color)
        painter.drawText(label, Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeading,
                         self.fontMetrics().elidedText(text, Qt.TextElideMode.ElideRight, max(0, label.width())))
        pen = QPen(to_qcolor(color), t.border("standard"))
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        painter.setPen(pen)
        painter.drawLine(QPointF(x - t.space(1), y - dy), QPointF(x, y + dy))
        painter.drawLine(QPointF(x, y + dy), QPointF(x + t.space(1), y - dy))
        painter.end()
