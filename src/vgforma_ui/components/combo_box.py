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

from vgforma_ui.components._base import mark_scrollbars, set_props, themed
from vgforma_ui.theme.colors import to_qcolor
from vgforma_ui.theme.manager import current_theme
from vgforma_ui.theme.tokens import ThemeSnapshot


class _OptionDelegate(QStyledItemDelegate):
    def __init__(self, combo: QComboBox) -> None:
        super().__init__(combo)

    def sizeHint(self, option: QStyleOptionViewItem, index: QModelIndex) -> QSize:
        size = super().sizeHint(option, index)
        t = current_theme().control("combo_box")
        return QSize(size.width() + t.metric("option_extra_width"), max(size.height(), t.metric("option_height")))

    def paint(self, painter: QPainter, option: QStyleOptionViewItem, index: QModelIndex) -> None:
        t = current_theme().control("combo_box")
        opt = QStyleOptionViewItem(option)
        self.initStyleOption(opt, index)
        state = QStyle.StateFlag
        current = index.row() == self.parent().currentIndex()
        highlighted = opt.state & (state.State_Selected | state.State_MouseOver)
        rtl = opt.direction == Qt.LayoutDirection.RightToLeft
        pad = t.metric("option_inset")
        rect = QRectF(opt.rect).adjusted(pad, 0, -pad, 0)
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(Qt.PenStyle.NoPen)
        if current or highlighted:
            painter.setBrush(to_qcolor(t.color("option_selected" if current else "option_hover")))
            painter.drawRoundedRect(rect, t.metric("option_radius"), t.metric("option_radius"))
        if current:
            bar = QRectF(rect)
            bar.setHeight(rect.height() / 2)
            bar.moveCenter(rect.center())
            bar.setWidth(t.metric("focus_width") * 1.5)
            if rtl:
                bar.moveRight(rect.right())
            painter.setBrush(to_qcolor(t.color("option_marker")))
            painter.drawRoundedRect(bar, bar.width() / 2, bar.width() / 2)
        if current:
            opt.palette.setColor(opt.palette.ColorRole.Text, to_qcolor(t.color("option_selected_foreground")))
        # Keep Qt's icon, check state, text elision, font and disabled rendering.
        opt.state &= ~(state.State_Selected | state.State_MouseOver | state.State_HasFocus)
        padding = t.metric("option_padding")
        opt.rect.adjust(padding, 0, -padding, 0)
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
        mark_scrollbars(view)
        view.setMouseTracking(True)
        self.setItemDelegate(_OptionDelegate(self))
        self.addItems(list(items))
        self._apply_theme(themed(self))

    def _apply_theme(self, theme: ThemeSnapshot) -> None:
        t = theme.control("combo_box")
        font = self.font()
        font.setPixelSize(t.metric("font_size"))
        self.setFont(font)
        self.setMinimumHeight(t.metric("height"))
        self.view().scheduleDelayedItemsLayout()
        self.updateGeometry()
        self.update()

    def paintEvent(self, event: QPaintEvent) -> None:
        if self.isEditable():
            super().paintEvent(event)
            return
        t = current_theme().control("combo_box")
        rtl = self.layoutDirection() == Qt.LayoutDirection.RightToLeft
        offset = t.metric("height") / 2
        x = offset if rtl else self.width() - offset
        y = self.height() / 2
        dy = t.metric("arrow_size") / 2 * (-1 if self.view().isVisible() else 1)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        focus = self.hasFocus() or self.view().isVisible()
        fill = t.color("hover" if self.underMouse() else "background")
        edge = t.color("focus" if focus else "border")
        color = t.color("foreground")
        if not self.isEnabled():
            fill, edge, color = (t.color("disabled_background"), t.color("disabled_border"),
                                 t.color("disabled_foreground"))
        stroke = t.metric("focus_width" if focus else "border_width")
        painter.setPen(QPen(to_qcolor(edge), stroke) if stroke else Qt.PenStyle.NoPen)
        painter.setBrush(to_qcolor(fill))
        inset = stroke / 2
        rect = QRectF(self.rect()).adjusted(inset, inset, -inset, -inset)
        radius = t.metric("radius")
        painter.drawRoundedRect(rect, radius, radius)
        space = t.metric("padding")
        arrow = t.metric("height")
        label = self.rect().adjusted(arrow if rtl else space, 0, -space if rtl else -arrow, 0)
        icon = self.itemIcon(self.currentIndex())
        if not icon.isNull():
            size = self.iconSize().boundedTo(label.size())
            left = label.right() - size.width() if rtl else label.left()
            icon.paint(painter, left, (self.height() - size.height()) // 2, size.width(), size.height())
            skip = size.width() + t.metric("gap")
            label.adjust(0 if rtl else skip, 0, -skip if rtl else 0, 0)
        text = self.currentText() if self.currentIndex() >= 0 else self.placeholderText()
        painter.setPen(to_qcolor(color))
        painter.drawText(label, Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeading,
                         self.fontMetrics().elidedText(text, Qt.TextElideMode.ElideRight, max(0, label.width())))
        pen = QPen(to_qcolor(color), t.metric("border_width"))
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        painter.setPen(pen)
        painter.drawLine(QPointF(x - t.metric("arrow_size"), y - dy), QPointF(x, y + dy))
        painter.drawLine(QPointF(x, y + dy), QPointF(x + t.metric("arrow_size"), y - dy))
        painter.end()
