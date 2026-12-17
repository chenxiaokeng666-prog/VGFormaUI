"""ScrollArea: a QScrollArea with the theme's scrollbars and keyboard access."""
from __future__ import annotations

from PySide6.QtCore import QCoreApplication, QEvent, QObject, QRectF, QSize, Qt
from PySide6.QtGui import QFocusEvent, QKeyEvent, QPainter, QPaintEvent, QPen, QResizeEvent
from PySide6.QtWidgets import QAbstractSlider, QFrame, QScrollArea, QWidget

from vgforma_ui.components._base import check_choice, mark_scrollbars, repolish, set_props, themed
from vgforma_ui.components._styleable import styleable, tokens
from vgforma_ui.theme.colors import to_qcolor
from vgforma_ui.theme.tokens import ThemeSnapshot

_AXES = ("vertical", "horizontal", "both")


class _Ring(QWidget):
    """The focus ring, drawn above the content so it takes no space."""

    def __init__(self, area: QScrollArea) -> None:
        super().__init__(area)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.hide()

    def paintEvent(self, event: QPaintEvent) -> None:
        t = tokens(self.parentWidget(), "scrollbar")
        width = t.metric("focus_width")
        half = width / 2
        with QPainter(self) as painter:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            painter.setPen(QPen(to_qcolor(t.color("focus")), width))
            radius = t.metric("radius")
            painter.drawRoundedRect(QRectF(self.rect()).adjusted(half, half, -half, -half), radius, radius)


@styleable
class ScrollArea(QScrollArea):
    """A scrolling container for a page, panel or form.

        area = ScrollArea(Column(*sections))
        strip = ScrollArea(Row(*chips), axis="horizontal")

    When the content overflows and has nothing focusable in it, the area becomes a Tab stop so it can be scrolled
    from the keyboard. ``style`` changes this area's own scrollbars, not those of scroll areas inside it.
    """

    def __init__(
        self,
        content: QWidget | None = None,
        parent: QWidget | None = None,
        *,
        axis: str = "vertical",
        stable_gutter: bool = False,
    ) -> None:
        self._axis = check_choice("axis", axis, _AXES)
        self._gutter = bool(stable_gutter)
        self._ring: _Ring | None = None
        super().__init__(parent)
        set_props(self, vgf="scroll-area")
        mark_scrollbars(self)
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setWidgetResizable(True)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.viewport().setAutoFillBackground(False)
        self._ring = _Ring(self)
        for bar in (self.verticalScrollBar(), self.horizontalScrollBar()):
            bar.rangeChanged.connect(self._sync_focus_policy)
        self.verticalScrollBar().installEventFilter(self)
        self.horizontalScrollBar().installEventFilter(self)
        self.viewport().installEventFilter(self)
        self._sync_policies()
        if content is not None:
            self.setWidget(content)
        self._apply_theme(themed(self))

    def setWidget(self, widget: QWidget) -> None:
        super().setWidget(widget)
        widget.setAutoFillBackground(False)  # QScrollArea turns it on
        widget.installEventFilter(self)
        self.updateGeometry()
        self._sync_focus_policy()

    def axis(self) -> str:
        return self._axis

    def set_axis(self, value: str) -> None:
        self._axis = check_choice("axis", value, _AXES)
        self._sync_policies()

    def stable_gutter(self) -> bool:
        return self._gutter

    def set_stable_gutter(self, value: bool) -> None:
        self._gutter = bool(value)
        self._sync_gutter()

    def scroll_to_start(self) -> None:
        bar = self._main_bar()
        bar.setValue(bar.minimum())

    def scroll_to_end(self) -> None:
        bar = self._main_bar()
        bar.setValue(bar.maximum())

    def _main_bar(self):
        return self.horizontalScrollBar() if self._axis == "horizontal" else self.verticalScrollBar()

    def _sync_policies(self) -> None:
        off, auto = Qt.ScrollBarPolicy.ScrollBarAlwaysOff, Qt.ScrollBarPolicy.ScrollBarAsNeeded
        self.setVerticalScrollBarPolicy(off if self._axis == "horizontal" else auto)
        self.setHorizontalScrollBarPolicy(off if self._axis == "vertical" else auto)
        self._sync_gutter()
        self.updateGeometry()

    def _place_bar(self, bar: QWidget) -> None:
        # Qt caches a scrollbar's size from before its style sheet applied, so a new `thickness` needs a relayout.
        bar.ensurePolished()
        bar.updateGeometry()
        QCoreApplication.postEvent(self, QEvent(QEvent.Type.LayoutRequest))

    def _sync_gutter(self) -> None:
        room = 0
        if self._gutter and self._axis != "horizontal" and not self.verticalScrollBar().isVisibleTo(self):
            room = tokens(self, "scrollbar").metric("thickness")
        rtl = self.layoutDirection() == Qt.LayoutDirection.RightToLeft
        self.setViewportMargins(room if rtl else 0, 0, 0 if rtl else room, 0)

    def _has_focusable_content(self) -> bool:
        content = self.widget()
        if content is None:
            return False
        return any(
            child.focusPolicy() & Qt.FocusPolicy.TabFocus and child.isEnabled() and child.isVisibleTo(content)
            for child in (content, *content.findChildren(QWidget))
        )

    def _sync_focus_policy(self) -> None:
        overflows = any(bar.maximum() > bar.minimum()
                        for bar in (self.verticalScrollBar(), self.horizontalScrollBar()))
        stop = overflows and not self._has_focusable_content()
        self.setFocusPolicy(Qt.FocusPolicy.TabFocus if stop else Qt.FocusPolicy.NoFocus)

    def minimumSizeHint(self) -> QSize:
        hint = super().minimumSizeHint()
        content = self.widget()
        if content is None:
            return hint
        # As in Qt's layouts, a minimum size the app set wins over the hint, separately for width and height.
        need = content.minimumSizeHint()
        if content.minimumWidth() > 0:
            need.setWidth(content.minimumWidth())
        if content.minimumHeight() > 0:
            need.setHeight(content.minimumHeight())
        bar = tokens(self, "scrollbar").metric("thickness")
        if self._axis == "vertical":
            hint.setWidth(max(hint.width(), need.width() + bar))
        elif self._axis == "horizontal":
            hint.setHeight(max(hint.height(), need.height() + bar))
        return hint

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        kind = event.type()
        if watched is self.verticalScrollBar() or watched is self.horizontalScrollBar():
            if kind == QEvent.Type.Show and self.__dict__.get("_vgf_style_id"):
                self._place_bar(watched)
            if watched is self.verticalScrollBar() and kind in (QEvent.Type.Show, QEvent.Type.Hide):
                self._sync_gutter()
        elif watched is self.viewport() and kind in (QEvent.Type.Resize, QEvent.Type.Move):
            self._ring.setGeometry(watched.geometry())
        elif watched is self.widget() and kind == QEvent.Type.LayoutRequest:
            self.updateGeometry()
            self._sync_focus_policy()
        return super().eventFilter(watched, event)

    def keyPressEvent(self, event: QKeyEvent) -> None:
        if event.key() == Qt.Key.Key_Home:
            self._main_bar().triggerAction(QAbstractSlider.SliderAction.SliderToMinimum)
        elif event.key() == Qt.Key.Key_End:
            self._main_bar().triggerAction(QAbstractSlider.SliderAction.SliderToMaximum)
        else:
            super().keyPressEvent(event)
            return
        event.accept()

    def focusInEvent(self, event: QFocusEvent) -> None:
        super().focusInEvent(event)
        self._ring.setGeometry(self.viewport().geometry())
        self._ring.raise_()
        self._ring.show()

    def focusOutEvent(self, event: QFocusEvent) -> None:
        super().focusOutEvent(event)
        self._ring.hide()

    def resizeEvent(self, event: QResizeEvent) -> None:
        super().resizeEvent(event)
        self._ring.setGeometry(self.viewport().geometry())

    def changeEvent(self, event: QEvent) -> None:
        super().changeEvent(event)
        if event.type() == QEvent.Type.LayoutDirectionChange and self._ring is not None:
            self._sync_gutter()

    def _apply_theme(self, theme: ThemeSnapshot) -> None:
        # A style sheet for this area's scrollbars is scoped by id, so only its own two bars carry the id.
        # A descendant selector would restyle every scroll area inside the content.
        style_id = self.__dict__.get("_vgf_style_id")
        if style_id:
            for bar in (self.verticalScrollBar(), self.horizontalScrollBar()):
                if set_props(bar, vgf_style_id=style_id):
                    repolish(bar)
                self._place_bar(bar)
        self._sync_gutter()
        self.updateGeometry()
        if self._ring is not None:
            self._ring.update()
