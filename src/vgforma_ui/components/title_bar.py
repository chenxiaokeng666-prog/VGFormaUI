"""A themed window caption that can hold app controls."""
from __future__ import annotations

from collections.abc import Callable

from PySide6.QtCore import QEvent, QObject, QPoint, QPointF, QRect, QRectF, QSize, Qt
from PySide6.QtGui import QFont, QFontMetrics, QPainter, QPaintEvent, QPen
from PySide6.QtWidgets import QAbstractButton, QHBoxLayout, QMainWindow, QSizePolicy, QWidget

from vgforma_ui.components import _window_frame
from vgforma_ui.components._base import check_choice, set_props, themed
from vgforma_ui.components._styleable import styleable
from vgforma_ui.components._styleable import tokens as control_tokens
from vgforma_ui.theme.colors import to_qcolor
from vgforma_ui.theme.controls import ink_on
from vgforma_ui.theme.tokens import ThemeSnapshot


class _Slot(QWidget):
    """Reserves space for something the bar paints itself. Mouse input passes through to the caption."""

    def __init__(self, parent: QWidget) -> None:
        super().__init__(parent)
        self._hint = QSize()
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

    def set_width_hint(self, width: int) -> None:
        self._hint = QSize(width, 0)
        self.setMaximumWidth(width)
        self.updateGeometry()

    def sizeHint(self) -> QSize:
        return self._hint


class _CaptionButton(QAbstractButton):
    """Minimise, maximise / restore or close. The glyph is drawn, so it stays crisp at any scale."""

    def __init__(self, kind: str, parent: QWidget) -> None:
        super().__init__(parent)
        self.kind = kind
        self.restore = False
        # The maximise button is non-client on Windows, so its hover and press arrive from the frame handler.
        self.forced_hover = False
        self.forced_press = False
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover)

    def paintEvent(self, event: QPaintEvent) -> None:
        t = control_tokens(self, "title_bar")
        close = self.kind == "close"
        fill = None
        if self.isDown() or self.forced_press:
            fill = t.color("close_pressed" if close else "pressed")
        elif self.underMouse() or self.forced_hover:
            fill = t.color("close_hover" if close else "hover")
        ink = ink_on(fill) if fill and close else t.color("glyph")
        size = t.metric("glyph_size")
        with QPainter(self) as painter:
            if fill:
                painter.fillRect(self.rect(), to_qcolor(fill))
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            pen = QPen(to_qcolor(ink), t.metric("glyph_width"))
            pen.setCapStyle(Qt.PenCapStyle.FlatCap)
            painter.setPen(pen)
            box = QRectF((self.width() - size) // 2 + 0.5, (self.height() - size) // 2 + 0.5, size, size)
            if self.kind == "minimize":
                y = box.center().y()
                painter.drawLine(QPointF(box.left(), y), QPointF(box.right(), y))
            elif close:
                painter.drawLine(box.topLeft(), box.bottomRight())
                painter.drawLine(box.topRight(), box.bottomLeft())
            elif self.restore:
                step = max(2.0, size / 5)
                front = box.adjusted(0, step, -step, 0)
                painter.drawRoundedRect(front, 1, 1)
                painter.drawPolyline([front.topLeft() + QPointF(step, 0), box.topLeft() + QPointF(step, 0),
                                      box.topRight(), box.bottomRight() - QPointF(0, step), front.bottomRight()])
            else:
                painter.drawRoundedRect(box, 1.5, 1.5)


@styleable
class TitleBar(QWidget):
    """A themed caption for a ``QMainWindow``, with room for the app's own controls.

    Creating it installs it as the window's menu widget. On Windows it replaces the native caption while keeping
    native moving, resizing, the system menu and Snap. Elsewhere, or with ``custom=False``, the native caption stays
    and only the added controls are shown. Title and icon follow the window's own. Do not call
    ``window.menuBar()`` afterwards: Qt would create a menu bar in place of this widget.
    """

    def __init__(self, window: QMainWindow, *, custom: bool = True) -> None:
        if not isinstance(window, QMainWindow):
            raise TypeError(f"window must be a QMainWindow; got {type(window).__name__}")
        if window.menuWidget() is not None:
            raise RuntimeError("window already has a menu bar or menu widget; TitleBar would replace it")
        super().__init__(window)
        self._window = window
        self._custom = custom and self.is_supported()
        self._detach: Callable[[], None] | None = None
        self._hwnd = 0
        set_props(self, vgf="title-bar")
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self._icon_slot = _Slot(self)
        self._title_slot = _Slot(self)
        self._start = QHBoxLayout()
        self._end = QHBoxLayout()
        self._minimize = _CaptionButton("minimize", self)
        self._maximize = _CaptionButton("maximize", self)
        self._close = _CaptionButton("close", self)
        self._minimize.setAccessibleName(self.tr("Minimise"))
        self._close.setAccessibleName(self.tr("Close"))
        self._minimize.clicked.connect(window.showMinimized)
        self._maximize.clicked.connect(self.toggle_maximized)
        self._close.clicked.connect(window.close)
        row = QHBoxLayout(self)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(0)
        row.addWidget(self._icon_slot)
        row.addWidget(self._title_slot)
        row.addLayout(self._start)
        row.addStretch(1)
        row.addLayout(self._end)
        for button in (self._minimize, self._maximize, self._close):
            row.addWidget(button, 0, Qt.AlignmentFlag.AlignTop)
        window.setMenuWidget(self)
        window.installEventFilter(self)
        window.windowTitleChanged.connect(self._title_changed)
        window.windowIconChanged.connect(self._title_changed)
        self._apply_theme(themed(self))
        self._sync()
        self._attach()

    @staticmethod
    def is_supported() -> bool:
        """Whether the native caption can be replaced here (Windows, with the Windows Qt platform)."""
        return _window_frame.supported()

    def is_custom_frame(self) -> bool:
        return self._custom

    def add_widget(self, widget: QWidget, *, side: str = "start") -> None:
        """Add an app control after the title (``"start"``) or before the caption buttons (``"end"``)."""
        check_choice("side", side, ("start", "end"))
        layout = self._start if side == "start" else self._end
        layout.addWidget(widget, 0, Qt.AlignmentFlag.AlignVCenter)
        self._sync()

    def toggle_maximized(self) -> None:
        if self._window.isMaximized():
            self._window.showNormal()
        else:
            self._window.showMaximized()

    def device_pixel_ratio(self) -> float:
        return self._window.devicePixelRatioF()

    def set_maximize_state(self, *, hovered: bool, pressed: bool) -> None:
        button = self._maximize
        if (button.forced_hover, button.forced_press) != (hovered, pressed):
            button.forced_hover, button.forced_press = hovered, pressed
            button.update()

    def hit_region(self, position: QPoint) -> str:
        """What a point in window coordinates is: ``client``, ``caption``, ``icon`` or ``maximize``."""
        local = self.mapFrom(self._window, position)
        if not self.isVisible() or not self.rect().contains(local):
            return "client"
        child = self.childAt(local)
        if child is self._maximize:
            return "maximize"
        if child is not None:
            return "client"
        if self._icon_slot.isVisible() and self._icon_slot.geometry().contains(local):
            return "icon"
        return "caption"

    def _has_app_widgets(self) -> bool:
        return self._start.count() + self._end.count() > 0

    def _sync(self) -> None:
        window, custom = self._window, self._custom
        flags = window.windowFlags()
        custom_hints = bool(flags & Qt.WindowType.CustomizeWindowHint)

        def allowed(hint: Qt.WindowType) -> bool:
            return not custom_hints or bool(flags & hint)

        fixed = window.minimumSize() == window.maximumSize()
        self._minimize.setVisible(custom and allowed(Qt.WindowType.WindowMinimizeButtonHint))
        self._maximize.setVisible(custom and not fixed and allowed(Qt.WindowType.WindowMaximizeButtonHint))
        self._close.setVisible(custom and allowed(Qt.WindowType.WindowCloseButtonHint))
        self._maximize.restore = window.isMaximized()
        self._maximize.setAccessibleName(self.tr("Restore") if window.isMaximized() else self.tr("Maximise"))
        self._maximize.update()
        self._icon_slot.setVisible(custom and not window.windowIcon().isNull())
        self._title_slot.setVisible(custom and bool(window.windowTitle()))
        # isHidden() is the bar's own state; visibility also depends on the window being shown.
        wanted = not window.isFullScreen() and (custom or self._has_app_widgets())
        if self.isHidden() == wanted:
            self.setVisible(wanted)
        self.update()

    def _title_changed(self) -> None:
        self._size_slots()
        self._sync()

    def _size_slots(self) -> None:
        t = control_tokens(self, "title_bar")
        self._icon_slot.setFixedWidth(t.metric("icon_size") + 2 * t.metric("padding"))
        text = QFontMetrics(self._font()).horizontalAdvance(self._window.windowTitle())
        self._title_slot.set_width_hint(text + 2 * t.metric("padding"))

    def _font(self) -> QFont:
        font = QFont(self.font())
        font.setPixelSize(control_tokens(self, "title_bar").metric("font_size"))
        return font

    def _apply_theme(self, theme: ThemeSnapshot) -> None:
        t = control_tokens(self, "title_bar", theme)
        self.setFixedHeight(t.metric("height"))
        for button in (self._minimize, self._maximize, self._close):
            button.setFixedSize(t.metric("button_width"), t.metric("height"))
            button.update()
        for layout in (self._start, self._end):
            layout.setSpacing(t.metric("gap"))
            layout.setContentsMargins(t.metric("gap"), 0, t.metric("gap"), 0)
        self._size_slots()
        self.update()

    def _attach(self) -> None:
        if not self._custom:
            return
        hwnd = int(self._window.winId())
        if hwnd == self._hwnd:
            return
        if self._detach is not None:
            self._detach()
        self._hwnd = hwnd
        detach = self._detach = _window_frame.attach(hwnd, self)
        self.destroyed.connect(detach)

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        if watched is self._window:
            kind = event.type()
            if kind == QEvent.Type.WinIdChange:
                if self._window.internalWinId():
                    self._attach()
            elif kind in (QEvent.Type.WindowStateChange, QEvent.Type.Show):
                self._sync()
            elif kind in (QEvent.Type.ActivationChange,):
                self.update()
        return super().eventFilter(watched, event)

    def paintEvent(self, event: QPaintEvent) -> None:
        t = control_tokens(self, "title_bar")
        border = t.metric("border_width")
        with QPainter(self) as painter:
            painter.fillRect(self.rect(), to_qcolor(t.color("background")))
            if border:
                painter.fillRect(QRect(0, self.height() - border, self.width(), border), to_qcolor(t.color("border")))
            if not self._custom:
                return
            if self._icon_slot.isVisible():
                size = t.metric("icon_size")
                slot = self._icon_slot.geometry()
                self._window.windowIcon().paint(
                    painter, QRect(slot.center().x() - size // 2, (self.height() - size) // 2, size, size))
            if self._title_slot.isVisible():
                area = self._title_slot.geometry().adjusted(t.metric("padding"), 0, -t.metric("padding"), 0)
                painter.setFont(self._font())
                active = self._window.isActiveWindow()
                painter.setPen(to_qcolor(t.color("foreground" if active else "inactive_foreground")))
                text = painter.fontMetrics().elidedText(self._window.windowTitle(), Qt.TextElideMode.ElideRight,
                                                        area.width())
                align = Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeading
                painter.drawText(area, align, text)
