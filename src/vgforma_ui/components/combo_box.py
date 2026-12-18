"""Native combo box with a themed popup and a persistent current-value marker."""
from __future__ import annotations

from collections.abc import Sequence

from PySide6.QtCore import QEvent, QModelIndex, QObject, QPoint, QPointF, QRect, QRectF, QSize, Qt, Signal
from PySide6.QtGui import QFont, QFontMetrics, QPainter, QPaintEvent, QPen
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QFrame,
    QStyle,
    QStyledItemDelegate,
    QStyleOptionViewItem,
    QWidget,
)

from vgforma_ui.components._base import mark_scrollbars, set_props, themed
from vgforma_ui.components._popup import paint_surface, place_popup, work_area
from vgforma_ui.components._state import ErrorStateMixin
from vgforma_ui.components._styleable import styleable
from vgforma_ui.components._styleable import tokens as control_tokens
from vgforma_ui.theme.colors import to_qcolor
from vgforma_ui.theme.controls import ControlTokens
from vgforma_ui.theme.tokens import ThemeSnapshot


def _surface_tokens(t: ControlTokens) -> ControlTokens:
    colors = {"background": t.color("popup_background"), "border": t.color("popup_border"), "shadow": t.color("shadow")}
    metrics = {"radius": t.metric("popup_radius"), "border_width": t.metric("border_width"),
               "shadow_size": t.metric("shadow_size")}
    return ControlTokens(colors, metrics)


class _OptionDelegate(QStyledItemDelegate):
    def __init__(self, combo: QComboBox) -> None:
        super().__init__(combo)
        self._vgf_owner = combo

    def sizeHint(self, option: QStyleOptionViewItem, index: QModelIndex) -> QSize:
        size = super().sizeHint(option, index)
        t = control_tokens(self, "combo_box")
        return QSize(size.width() + t.metric("option_extra_width"), max(size.height(), t.metric("option_height")))

    def paint(self, painter: QPainter, option: QStyleOptionViewItem, index: QModelIndex) -> None:
        t = control_tokens(self, "combo_box")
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


@styleable
class ComboBox(ErrorStateMixin, QComboBox):
    """Single selection with native keyboard, model, item data and activation signals."""

    error_changed = Signal(str)

    def __init__(self, label: str, items: Sequence[str] = (), parent: QWidget | None = None) -> None:
        if not label.strip():
            raise ValueError("ComboBox requires an accessible label")
        super().__init__(parent)
        self._init_error_state()
        self._read_only = False
        self._container: QWidget | None = None
        self._frozen_width: int | None = None
        self.setAccessibleName(label)
        set_props(self, vgf="combo", invalid="false")
        view = self.view()
        set_props(view, vgf="options")
        mark_scrollbars(view)
        view.setMouseTracking(True)
        self.setItemDelegate(_OptionDelegate(self))
        self.addItems(list(items))
        self._apply_theme(themed(self))

    def is_read_only(self) -> bool:
        return self._read_only

    def set_read_only(self, read_only: bool) -> None:
        self._read_only = bool(read_only)

    def _apply_theme(self, theme: ThemeSnapshot) -> None:
        t = control_tokens(self, "combo_box", theme)
        font = self.font()
        font.setPixelSize(t.metric("font_size"))
        self.setFont(font)
        self.setMinimumHeight(t.metric("height"))
        self.view().scheduleDelayedItemsLayout()
        self._frozen_width = None
        self.updateGeometry()
        self.update()

    # Qt's size hint knows nothing about paintEvent's padding and square arrow area, so the width is computed here.
    def _text_font(self) -> QFont:
        # Not self.font(): a repolish restores the font Qt saved before the style sheet, dropping a font_size override.
        font = QFont(self.font())
        font.setPixelSize(control_tokens(self, "combo_box").metric("font_size"))
        return font

    def _length_width(self) -> int:
        return QFontMetrics(self._text_font()).horizontalAdvance("X") * self.minimumContentsLength()

    def _width_for(self, text_width: int) -> int:
        t = control_tokens(self, "combo_box")
        width = t.metric("padding") + t.metric("height") + text_width + 2
        if any(not self.itemIcon(row).isNull() for row in range(self.count())):
            width += self.iconSize().width() + t.metric("gap")
        return width

    def _contents_width(self) -> int:
        texts = [self.itemText(row) for row in range(self.count())] + [self.placeholderText()]
        metrics = QFontMetrics(self._text_font())
        return max(self._length_width(), *(metrics.horizontalAdvance(text) for text in texts), 0)

    def sizeHint(self) -> QSize:
        size = super().sizeHint()
        if self.isEditable():
            return size
        policy = self.sizeAdjustPolicy()
        if policy == QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon:
            size.setWidth(self._width_for(self._length_width()))
        elif policy == QComboBox.SizeAdjustPolicy.AdjustToContents:
            size.setWidth(self._width_for(self._contents_width()))
        else:
            width = self._frozen_width
            if width is None:
                width = self._width_for(self._contents_width())
                if self.isVisible():
                    self._frozen_width = width
            size.setWidth(width)
        return size

    def minimumSizeHint(self) -> QSize:
        size = super().minimumSizeHint()
        if self.isEditable():
            return size
        if self.minimumContentsLength():
            size.setWidth(self._width_for(self._length_width()))
        else:
            size.setWidth(self.sizeHint().width())
        return size

    def changeEvent(self, event: QEvent) -> None:
        if event.type() in (QEvent.Type.FontChange, QEvent.Type.StyleChange):
            self._frozen_width = None
            self.updateGeometry()
        super().changeEvent(event)

    def showPopup(self) -> None:
        if self._read_only:
            return
        container = self.view().window()
        if container is self.window():  # a host replaced the view with something that is not a popup
            super().showPopup()
            return
        if container is not self._container:
            self._container = container
            container.setWindowFlags(Qt.WindowType.Popup | Qt.WindowType.FramelessWindowHint
                                     | Qt.WindowType.NoDropShadowWindowHint)
            container.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
            container.installEventFilter(self)
        # Qt's roll-down effect animates an opaque snapshot of the window, shadow margin included.
        animate = QApplication.isEffectEnabled(Qt.UIEffect.UI_AnimateCombo)
        QApplication.setEffectEnabled(Qt.UIEffect.UI_AnimateCombo, False)
        try:
            super().showPopup()
        finally:
            QApplication.setEffectEnabled(Qt.UIEffect.UI_AnimateCombo, animate)
        if container.isVisible():
            self._place_popup(container)

    def _place_popup(self, container: QWidget) -> None:
        t = control_tokens(self, "combo_box")
        margin = t.metric("shadow_size")
        edge = t.metric("border_width")
        pad = t.metric("popup_padding")
        if isinstance(container, QFrame):
            container.setFrameShape(QFrame.Shape.NoFrame)
        inset = QPoint(margin + edge, margin + edge + pad)
        container.setContentsMargins(0, 0, 0, 0)
        if container.layout() is not None:
            container.layout().setContentsMargins(inset.x(), inset.y(), inset.x(), inset.y())
        view = self.view()
        rows = min(self.count(), self.maxVisibleItems())
        content = sum(max(view.sizeHintForRow(row), t.metric("option_height")) for row in range(rows))
        width = view.sizeHintForColumn(self.modelColumn()) + 2 * edge
        if self.count() > rows:
            width += view.verticalScrollBar().sizeHint().width()
        anchor = QRect(self.mapToGlobal(QPoint(0, 0)), self.size())
        work = work_area(anchor.center(), self)
        size = QSize(max(self.width(), width), content + 2 * (edge + pad)).boundedTo(work.size())
        rtl = self.layoutDirection() == Qt.LayoutDirection.RightToLeft
        corner = place_popup(anchor, size, work, t.metric("anchor_gap"), rtl)
        container.setGeometry(QRect(corner - QPoint(margin, margin), size + QSize(2 * margin, 2 * margin)))
        if container.layout() is not None:
            container.layout().activate()
        view.scrollTo(view.currentIndex())

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        if watched is getattr(self, "_container", None):
            kind = event.type()
            if kind == QEvent.Type.Paint:
                with QPainter(watched) as painter:
                    tokens = _surface_tokens(control_tokens(self, "combo_box"))
                    paint_surface(painter, QRectF(watched.rect()), tokens)
                return True
            if kind == QEvent.Type.MouseButtonPress:
                margin = control_tokens(self, "combo_box").metric("shadow_size")
                surface = watched.rect().adjusted(margin, margin, -margin, -margin)
                if not surface.contains(event.position().toPoint()):
                    self.hidePopup()
                    return True
        return super().eventFilter(watched, event)

    def paintEvent(self, event: QPaintEvent) -> None:
        if self.isEditable():
            super().paintEvent(event)
            return
        t = control_tokens(self, "combo_box")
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
        painter.setFont(self._text_font())
        painter.drawText(label, Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeading,
                         painter.fontMetrics().elidedText(text, Qt.TextElideMode.ElideRight, max(0, label.width())))
        pen = QPen(to_qcolor(color), t.metric("border_width"))
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        painter.setPen(pen)
        painter.drawLine(QPointF(x - t.metric("arrow_size"), y - dy), QPointF(x, y + dy))
        painter.drawLine(QPointF(x, y + dy), QPointF(x + t.metric("arrow_size"), y - dy))
        painter.end()
