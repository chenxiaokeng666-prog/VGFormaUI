"""A strip of exclusive choices that switches between views, as a pill track or underlined tabs."""
from __future__ import annotations

from PySide6.QtCore import QEasingCurve, QEvent, QRect, QRectF, QSize, Qt, QVariantAnimation, Signal
from PySide6.QtGui import (
    QColor,
    QFont,
    QFontMetrics,
    QHideEvent,
    QIcon,
    QKeyEvent,
    QMouseEvent,
    QPainter,
    QPaintEvent,
    QPen,
    QWheelEvent,
)
from PySide6.QtWidgets import QApplication, QSizePolicy, QTabBar, QWidget

from vgforma_ui.components._base import check_choice, has_focus_visible, set_props, themed, track_focus_visible
from vgforma_ui.components._styleable import styleable
from vgforma_ui.components._styleable import tokens as control_tokens
from vgforma_ui.components.icons import themed_icon
from vgforma_ui.theme.colors import to_qcolor
from vgforma_ui.theme.manager import current_theme
from vgforma_ui.theme.tokens import ThemeSnapshot

_VARIANTS = ("pill", "underline")
_SIZES = ("sm", "md", "lg")


@styleable
class SegmentedControl(QTabBar):
    """Switch between a few views of the same place.

    Items are identified by a stable key, separate from their translated text. To show pages, connect
    ``currentChanged`` to ``QStackedWidget.setCurrentIndex``. Horizontal only.
    """

    #: The selected key changed, from the user or from code.
    selection_changed = Signal(str)
    #: The user selected another item with the mouse or the keyboard.
    item_activated = Signal(str)

    def __init__(self, label: str, parent: QWidget | None = None, *, variant: str = "pill", size: str = "md",
                 equal_widths: bool = False) -> None:
        if not label.strip():
            raise ValueError("label must not be empty: it is the control's accessible name")
        check_choice("variant", variant, _VARIANTS)
        check_choice("size", size, _SIZES)
        super().__init__(parent)
        self._variant = variant
        self._size = size
        self._equal_widths = equal_widths
        self._key: str | None = None
        self._adding = False
        self._index = -1
        self._hovered = -1
        self._from = QRectF()
        self._progress = 1.0
        self._animation = QVariantAnimation(self)
        self._animation.valueChanged.connect(self._set_progress)
        set_props(self, vgf="segmented")
        self.setAccessibleName(label)
        self.setDrawBase(False)
        track_focus_visible(self)
        self.setExpanding(False)
        self.setUsesScrollButtons(False)
        self.setElideMode(Qt.TextElideMode.ElideRight)
        self.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        self.setMouseTracking(True)
        self.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)
        self.currentChanged.connect(self._current_changed)
        self._apply_theme(themed(self))

    def add_item(self, key: str, text: str, *, icon: str | QIcon | None = None, enabled: bool = True) -> int:
        """Append an item and return its index."""
        if not key.strip() or any(self.tabData(i) == key for i in range(self.count())):
            raise ValueError(f"key must be non-empty and unique; got {key!r}")
        if not text.strip():
            raise ValueError("text must not be empty")
        image = themed_icon(icon, role="segmented_control.icon") if isinstance(icon, str) else icon
        self._adding = True
        try:
            index = self.addTab(text) if image is None else self.addTab(image, text)
            self.setTabData(index, key)
            self.setTabToolTip(index, text)
            self.setTabEnabled(index, enabled)
        finally:
            self._adding = False
        self._current_changed(self.currentIndex())
        return index

    def current_key(self) -> str | None:
        index = self.currentIndex()
        key = self.tabData(index) if index >= 0 and self.isTabVisible(index) else None
        return key if isinstance(key, str) else None

    def _item_index(self, key: str) -> int:
        for index in range(self.count()):
            if self.tabData(index) == key:
                return index
        raise KeyError(key)

    def set_current_key(self, key: str) -> None:
        index = self._item_index(key)
        if not self.isTabVisible(index):
            raise ValueError(f"item {key!r} is hidden")
        self.setCurrentIndex(index)

    def item_text(self, key: str) -> str:
        return self.tabText(self._item_index(key))

    def set_item_text(self, key: str, text: str) -> None:
        """Update the label and tooltip without changing the item's identity or selection."""
        index = self._item_index(key)
        if not text.strip():
            raise ValueError("text must not be empty")
        if self.tabText(index) == text:
            return
        self.setTabText(index, text)
        self.setTabToolTip(index, text)
        self._animation.stop()
        self._progress = 1.0
        self._relayout()

    def is_item_visible(self, key: str) -> bool:
        return self.isTabVisible(self._item_index(key))

    def set_item_visible(self, key: str, visible: bool) -> None:
        """Hide or restore an item without removing its stable key or native tab index."""
        index = self._item_index(key)
        if self.isTabVisible(index) == visible:
            return
        self._hovered = -1
        self.setTabVisible(index, visible)
        if visible and self.current_key() is None:
            self.setCurrentIndex(index)
        self._current_changed(self.currentIndex())
        self._animation.stop()
        self._progress = 1.0
        self._relayout()

    def variant(self) -> str:
        return self._variant

    def set_variant(self, value: str) -> None:
        if check_choice("variant", value, _VARIANTS) != self._variant:
            self._variant = value
            self._relayout()

    def control_size(self) -> str:
        return self._size

    def set_control_size(self, value: str) -> None:
        if check_choice("size", value, _SIZES) != self._size:
            self._size = value
            self._relayout()

    def equal_widths(self) -> bool:
        return self._equal_widths

    def set_equal_widths(self, equal: bool) -> None:
        if equal != self._equal_widths:
            self._equal_widths = equal
            self._relayout()

    def _current_changed(self, index: int) -> None:
        if self._adding:
            return
        previous, self._index = self._index, index
        if previous != index:
            self._slide_from(previous)
        key = self.current_key()
        if key != self._key:
            self._key = key
            if key is not None:
                self.selection_changed.emit(key)

    def _slide_from(self, previous: int) -> None:
        start = self._blend(previous)
        self._animation.stop()
        t = current_theme()
        duration = control_tokens(self, "segmented_control", t).metric("motion")
        if start.isEmpty() or not duration or not self.isVisible():
            self._set_progress(1.0)
            return
        self._from = start
        self._progress = 0.0
        self._animation.setDuration(duration)
        self._animation.setEasingCurve(getattr(QEasingCurve.Type, t.easing))
        self._animation.setStartValue(0.0)
        self._animation.setEndValue(1.0)
        self._animation.start()

    def _set_progress(self, value: object) -> None:
        self._progress = float(value)
        self.update()

    def _blend(self, index: int) -> QRectF:
        """Where the indicator is now, on its way to ``index``."""
        if not 0 <= index < self.count() or not self.isTabVisible(index):
            return QRectF()
        end = QRectF(self.tabRect(index))
        if self._progress >= 1 or self._from.isEmpty():
            return end
        a, p = self._from, self._progress
        return QRectF(a.x() + (end.x() - a.x()) * p, end.y(), a.width() + (end.width() - a.width()) * p, end.height())

    def _font(self, *, selected: bool) -> QFont:
        t = control_tokens(self, "segmented_control")
        font = QFont(self.font())
        font.setPixelSize(t.metric("font_size"))
        if selected:
            font.setWeight(QFont.Weight(t.metric("selected_weight")))
        return font

    def tabSizeHint(self, index: int) -> QSize:
        if not self._equal_widths:
            return self._natural_size(index)
        sizes = [self._natural_size(i) for i in range(self.count()) if self.isTabVisible(i)]
        return max(sizes, key=lambda size: size.width(), default=self._natural_size(index))

    def _natural_size(self, index: int) -> QSize:
        t = control_tokens(self, "segmented_control")
        # Measured in the selected weight, so choosing an item does not move its neighbours.
        width = QFontMetrics(self._font(selected=True)).horizontalAdvance(self.tabText(index)) + 2 * t.metric("padding")
        if not self.tabIcon(index).isNull():
            width += t.metric("icon_size") + t.metric("gap")
        return QSize(width, t.metric(f"height_{self._size}"))

    def minimumTabSizeHint(self, index: int) -> QSize:
        t = control_tokens(self, "segmented_control")
        width = 2 * t.metric("padding") + QFontMetrics(self._font(selected=True)).horizontalAdvance("…")
        if not self.tabIcon(index).isNull():
            width += t.metric("icon_size") + t.metric("gap")
        hint = self.tabSizeHint(index)
        return QSize(min(width, hint.width()), hint.height())

    def _relayout(self) -> None:
        # QTabBar caches tab rectangles and rebuilds them on a style change.
        QApplication.sendEvent(self, QEvent(QEvent.Type.StyleChange))
        self.updateGeometry()
        self.update()

    def _apply_theme(self, theme: ThemeSnapshot) -> None:
        size = control_tokens(self, "segmented_control", theme).metric("icon_size")
        self.setIconSize(QSize(size, size))
        self._animation.stop()
        self._progress = 1.0
        self._relayout()

    def hideEvent(self, event: QHideEvent) -> None:
        self._animation.stop()
        self._progress = 1.0
        super().hideEvent(event)

    def mousePressEvent(self, event: QMouseEvent) -> None:
        before = self.current_key()
        super().mousePressEvent(event)
        self._report(before)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        # Some styles select on release instead of press.
        before = self.current_key()
        super().mouseReleaseEvent(event)
        self._report(before)

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        super().mouseMoveEvent(event)
        self._hover(self.tabAt(event.position().toPoint()))

    def leaveEvent(self, event: QEvent) -> None:
        super().leaveEvent(event)
        self._hover(-1)

    def _hover(self, index: int) -> None:
        if index != self._hovered:
            self._hovered = index
            self.update()

    def keyPressEvent(self, event: QKeyEvent) -> None:
        before = self.current_key()
        key = event.key()
        if key in (Qt.Key.Key_Home, Qt.Key.Key_End) and event.modifiers() in (
            Qt.KeyboardModifier.NoModifier, Qt.KeyboardModifier.KeypadModifier,
        ):
            enabled = [i for i in range(self.count()) if self.isTabEnabled(i) and self.isTabVisible(i)]
            if enabled:
                self.setCurrentIndex(enabled[0 if key == Qt.Key.Key_Home else -1])
            event.accept()
        else:
            super().keyPressEvent(event)
        self._report(before)

    def wheelEvent(self, event: QWheelEvent) -> None:
        event.ignore()  # let the page scroll

    def _report(self, before: str | None) -> None:
        key = self.current_key()
        if key is not None and key != before:
            self.item_activated.emit(key)

    def paintEvent(self, event: QPaintEvent) -> None:
        t = control_tokens(self, "segmented_control")
        pill = self._variant == "pill"
        border = t.metric("border_width")
        inset = t.metric("track_padding") if pill else 0
        radius = t.metric("indicator_radius")
        thickness = t.metric("indicator_thickness")
        current = self.currentIndex()

        def color(key: str) -> QColor:
            return to_qcolor(t.color(key))

        with QPainter(self) as painter:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            tabs = QRect()
            for index in range(self.count()):
                if self.isTabVisible(index):
                    tabs = tabs.united(self.tabRect(index))
            if tabs.isEmpty():
                return
            if pill:
                half = border / 2
                painter.setPen(QPen(color("track_border"), border) if border else Qt.PenStyle.NoPen)
                painter.setBrush(color("track"))
                painter.drawRoundedRect(QRectF(tabs).adjusted(half, half, -half, -half),
                                        t.metric("radius"), t.metric("radius"))
            elif border:
                painter.fillRect(QRect(tabs.x(), tabs.bottom() + 1 - border, tabs.width(), border), color("baseline"))

            bottom = 0 if pill else thickness
            hovered = self._hovered
            if (0 <= hovered < self.count() and hovered != current and self.isEnabled()
                    and self.isTabEnabled(hovered) and self.isTabVisible(hovered)):
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(color("hover"))
                area = QRectF(self.tabRect(hovered)).adjusted(inset, inset, -inset, -inset - bottom)
                painter.drawRoundedRect(area, radius, radius)

            indicator = self._blend(current)
            if not indicator.isEmpty():
                usable = self.isEnabled() and self.isTabEnabled(current)
                if pill:
                    area = indicator.adjusted(inset, inset, -inset, -inset)
                    half = border / 2
                    edge = color("indicator_border" if usable else "disabled_background")
                    painter.setPen(QPen(edge, border) if border else Qt.PenStyle.NoPen)
                    painter.setBrush(color("indicator" if usable else "disabled_background"))
                    painter.drawRoundedRect(area.adjusted(half, half, -half, -half), radius, radius)
                elif thickness:
                    painter.setPen(Qt.PenStyle.NoPen)
                    painter.setBrush(color("underline" if usable else "disabled_foreground"))
                    painter.drawRoundedRect(QRectF(indicator.x(), indicator.bottom() - thickness,
                                                   indicator.width(), thickness), thickness / 2, thickness / 2)

            self._paint_labels(painter, color)

            if has_focus_visible(self) and 0 <= current < self.count() and self.isTabVisible(current):
                width = t.metric("focus_width")
                if width:
                    painter.setPen(QPen(color("focus"), width))
                    painter.setBrush(Qt.BrushStyle.NoBrush)
                    half = width / 2
                    area = QRectF(self.tabRect(current)).adjusted(half, half, -half, -half)
                    painter.drawRoundedRect(area, t.metric("radius"), t.metric("radius"))

    def _paint_labels(self, painter: QPainter, color) -> None:
        t = control_tokens(self, "segmented_control")
        pad, gap, size = t.metric("padding"), t.metric("gap"), t.metric("icon_size")
        rtl = self.layoutDirection() == Qt.LayoutDirection.RightToLeft
        current = self.currentIndex()
        for index in range(self.count()):
            if not self.isTabVisible(index):
                continue
            rect = self.tabRect(index)
            selected = index == current
            usable = self.isEnabled() and self.isTabEnabled(index)
            painter.setFont(self._font(selected=selected))
            icon = self.tabIcon(index)
            lead = 0 if icon.isNull() else size + gap
            room = max(0, rect.width() - 2 * pad - lead)
            metrics = painter.fontMetrics()
            label = metrics.elidedText(self.tabText(index), self.elideMode(), room)
            content = lead + min(room, metrics.horizontalAdvance(label))
            start = rect.x() + (rect.width() - content) // 2
            if lead:
                x = start + content - size if rtl else start
                mode = QIcon.Mode.Normal if usable else QIcon.Mode.Disabled
                icon.paint(painter, QRect(x, rect.y() + (rect.height() - size) // 2, size, size),
                           Qt.AlignmentFlag.AlignCenter, mode)
            if not usable:
                role = "disabled_foreground"
            elif selected:
                role = "selected_foreground" if self._variant == "pill" else "underline_foreground"
            elif index == self._hovered:
                role = "hover_foreground"
            else:
                role = "foreground"
            painter.setPen(color(role))
            text_x = start if rtl else start + lead
            painter.drawText(QRect(text_x, rect.y(), content - lead, rect.height()),
                             Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextDontClip, label)
