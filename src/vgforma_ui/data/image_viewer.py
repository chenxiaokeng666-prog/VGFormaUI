"""ImageViewer: one picture at a time, with zoom, pan and previous / next."""
from __future__ import annotations

from collections.abc import Hashable, Sequence
from dataclasses import dataclass

from PySide6.QtCore import QCoreApplication, QPointF, QRectF, QSize, Qt, Signal
from PySide6.QtGui import (
    QFocusEvent,
    QKeyEvent,
    QKeySequence,
    QMouseEvent,
    QPainter,
    QPaintEvent,
    QPen,
    QResizeEvent,
    QShortcut,
    QWheelEvent,
)
from PySide6.QtWidgets import QHBoxLayout, QSizePolicy, QStackedWidget, QVBoxLayout, QWidget

from vgforma_ui.components._base import themed
from vgforma_ui.components._styleable import styleable
from vgforma_ui.components._styleable import tokens as control_tokens
from vgforma_ui.components.button import Button
from vgforma_ui.components.icons import IconButton
from vgforma_ui.components.text import Text
from vgforma_ui.data._pictures import Levels, PictureLoader
from vgforma_ui.data._thumbnails import Decoder, decode_image
from vgforma_ui.theme.colors import to_qcolor
from vgforma_ui.theme.tokens import ThemeSnapshot

_STEP = 1.25
_MIN_ZOOM, _MAX_ZOOM = 0.02, 16.0
_PREVIEW_SIDE = 512


@dataclass(frozen=True)
class ViewerItem:
    """One picture for an ImageViewer. ``source`` and ``preview`` are whatever the viewer's decoder understands."""

    title: str
    source: Hashable
    preview: Hashable = None
    caption: str = ""


def tr(text: str) -> str:
    return QCoreApplication.translate("ImageViewer", text)


class _Canvas(QWidget):
    """Paints one picture at a zoom and position. Zoom is in screen pixels per picture pixel."""

    zoom_changed = Signal(float)
    close_requested = Signal()
    toggle_requested = Signal()

    def __init__(self, owner: ImageViewer) -> None:
        super().__init__(owner)
        self._owner = owner
        self._levels: Levels | None = None
        self._zoom = 1.0
        self._centre = QPointF()  # the picture point in the middle of the canvas
        self.fitted = True
        self.message = ""
        self._drag: QPointF | None = None
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setMinimumSize(120, 90)

    # ---- what is shown

    def show_picture(self, levels: Levels | None, *, keep_view: bool = False) -> None:
        old = self.picture_size()
        self._levels = levels
        new = self.picture_size()
        if keep_view and not self.fitted and not old.isEmpty() and not new.isEmpty():
            ratio = new.width() / old.width()
            self._centre = QPointF(self._centre.x() * ratio, self._centre.y() * new.height() / old.height())
            self._apply(self._zoom / ratio)
        else:
            self.fit()
        self._update_cursor()
        self.update()

    def picture_size(self) -> QSize:
        return self._levels[0].size() if self._levels else QSize()

    def zoom(self) -> float:
        return self._zoom

    def _scale(self) -> float:
        """Widget (logical) pixels per picture pixel."""
        return self._zoom / self.devicePixelRatioF()

    def picture_point(self, point: QPointF) -> QPointF:
        middle = QPointF(self.width() / 2, self.height() / 2)
        return self._centre + (point - middle) / self._scale()

    # ---- zoom and pan

    def fit_zoom(self) -> float:
        size = self.picture_size()
        if size.isEmpty():
            return 1.0
        ratio = self.devicePixelRatioF()
        return min(1.0, self.width() * ratio / size.width(), self.height() * ratio / size.height())

    def fit(self) -> None:
        self.fitted = True
        size = self.picture_size()
        self._centre = QPointF(size.width() / 2, size.height() / 2) if not size.isEmpty() else QPointF()
        self._apply(self.fit_zoom())

    def zoom_to(self, zoom: float, anchor: QPointF | None = None) -> None:
        if not self._levels:
            return
        middle = QPointF(self.width() / 2, self.height() / 2)
        anchor = middle if anchor is None else anchor
        fixed = self.picture_point(anchor)
        zoom = max(min(_MIN_ZOOM, self.fit_zoom()), min(_MAX_ZOOM, zoom))
        self.fitted = False
        self._centre = fixed - (anchor - middle) / (zoom / self.devicePixelRatioF())
        self._apply(zoom)

    def pan_by(self, delta: QPointF) -> None:
        if not self._levels:
            return
        before = QPointF(self._centre)
        self._centre = self._centre - delta / self._scale()
        self._clamp()
        if self._centre != before:
            self.fitted = False
            self.update()

    def _apply(self, zoom: float) -> None:
        changed = zoom != self._zoom
        self._zoom = zoom
        self._clamp()
        self._update_cursor()
        self.update()
        if changed:
            self.zoom_changed.emit(zoom)

    def _clamp(self) -> None:
        size = self.picture_size()
        if size.isEmpty():
            return
        scale = self._scale()

        def axis(value: float, picture: int, room: int) -> float:
            half = room / scale / 2
            return picture / 2 if picture <= half * 2 else max(half, min(picture - half, value))

        self._centre = QPointF(axis(self._centre.x(), size.width(), self.width()),
                               axis(self._centre.y(), size.height(), self.height()))

    def _can_pan(self) -> bool:
        size = self.picture_size()
        scale = self._scale()
        return not size.isEmpty() and (size.width() * scale > self.width() + 0.5
                                       or size.height() * scale > self.height() + 0.5)

    def _update_cursor(self) -> None:
        if self._drag is not None:
            self.setCursor(Qt.CursorShape.ClosedHandCursor)
        elif self._can_pan():
            self.setCursor(Qt.CursorShape.OpenHandCursor)
        else:
            self.unsetCursor()

    # ---- events

    def resizeEvent(self, event: QResizeEvent) -> None:
        super().resizeEvent(event)
        if self.fitted:
            self.fit()
        else:
            self._clamp()

    def wheelEvent(self, event: QWheelEvent) -> None:
        notches = event.angleDelta().y() / 120
        if not notches or not self._levels:
            event.ignore()
            return
        self.zoom_to(self._zoom * _STEP ** notches, event.position())
        event.accept()

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton and self._can_pan():
            self._drag = event.position()
            self._update_cursor()
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        if self._drag is not None:
            self.pan_by(event.position() - self._drag)
            self._drag = event.position()
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton and self._drag is not None:
            self._drag = None
            self._update_cursor()
        super().mouseReleaseEvent(event)

    def mouseDoubleClickEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self.toggle_requested.emit()

    def keyPressEvent(self, event: QKeyEvent) -> None:
        if event.key() == Qt.Key.Key_Space and not event.isAutoRepeat():
            self.close_requested.emit()
        else:
            super().keyPressEvent(event)

    def focusInEvent(self, event: QFocusEvent) -> None:
        super().focusInEvent(event)
        self.update()

    def focusOutEvent(self, event: QFocusEvent) -> None:
        super().focusOutEvent(event)
        self.update()

    def paintEvent(self, event: QPaintEvent) -> None:
        t = control_tokens(self._owner, "image_viewer")
        radius = t.metric("frame_radius")
        width = t.metric("focus_width") if self.hasFocus() else t.metric("border_width")
        with QPainter(self) as painter:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(to_qcolor(t.color("background")))
            painter.drawRoundedRect(QRectF(self.rect()), radius, radius)
            if self._levels:
                painter.save()
                painter.setClipRect(self.rect())
                self._paint_picture(painter)
                painter.restore()
            elif self.message:
                painter.setPen(to_qcolor(t.color("message")))
                font = painter.font()
                font.setPixelSize(t.metric("font_size"))
                painter.setFont(font)
                flags = int(Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextWordWrap)
                painter.drawText(self.rect(), flags, self.message)
            if width:
                painter.setBrush(Qt.BrushStyle.NoBrush)
                painter.setPen(QPen(to_qcolor(t.color("focus" if self.hasFocus() else "border")), width))
                painter.drawRoundedRect(QRectF(self.rect()).adjusted(width / 2, width / 2, -width / 2, -width / 2),
                                        radius, radius)

    def _paint_picture(self, painter: QPainter) -> None:
        full = self._levels[0]
        # The smallest copy that still has at least one pixel per screen pixel.
        level = next((image for image in reversed(self._levels) if image.width() >= full.width() * self._zoom), full)
        fx, fy = level.width() / full.width(), level.height() / full.height()
        scale = self._scale()
        top_left, bottom_right = self.picture_point(QPointF()), self.picture_point(QPointF(self.width(), self.height()))
        left, top = max(0, int(top_left.x() * fx)), max(0, int(top_left.y() * fy))
        right = min(level.width(), int(bottom_right.x() * fx) + 2)
        bottom = min(level.height(), int(bottom_right.y() * fy) + 2)
        if right <= left or bottom <= top:
            return
        source = QRectF(left, top, right - left, bottom - top)
        middle = QPointF(self.width() / 2, self.height() / 2)
        origin = middle - self._centre * scale
        target = QRectF(origin.x() + left / fx * scale, origin.y() + top / fy * scale,
                        source.width() / fx * scale, source.height() / fy * scale)
        # Far enough in, people are looking at pixels: show them as pixels.
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, self._zoom < 3)
        painter.drawImage(target, level, source)


@styleable
class ImageViewer(QWidget):
    """Shows ``ViewerItem`` pictures one at a time, with zoom, pan and previous / next.

    Pictures are decoded in the background: the preview first if the item has one, the full picture when it is ready,
    then the neighbouring items. It is a plain widget: put it in a dialog, or beside your own details panel.
    """

    current_changed = Signal(int)
    status_changed = Signal(str)
    zoom_changed = Signal(float)
    action_triggered = Signal(str, object)  # (key, ViewerItem)
    close_requested = Signal()

    def __init__(self, parent: QWidget | None = None, *, decoder: Decoder = decode_image, cache_mb: int = 256,
                 loop: bool = False, window_keys: bool = False) -> None:
        if cache_mb < 0:
            raise ValueError("cache_mb must not be negative")
        super().__init__(parent)
        self._items: Sequence[ViewerItem] = ()
        self._index = -1
        self._item: ViewerItem | None = None
        self._status = "empty"
        self._shown: tuple[Hashable, int] | None = None
        self._loop = loop
        self._actions: dict[str, IconButton] = {}
        self._custom: QWidget | None = None
        self._loader = PictureLoader(decoder, cache_mb * 1024 * 1024, self)
        self._loader.changed.connect(self._sync)

        self._canvas = _Canvas(self)
        self._canvas.zoom_changed.connect(self._on_zoom)
        self._canvas.close_requested.connect(self.close_requested)
        self._canvas.toggle_requested.connect(self._toggle)
        self.setFocusProxy(self._canvas)

        self._previous = IconButton("chevron-left", tr("Previous picture"))
        self._previous.clicked.connect(self.previous)
        self._position = Text("", variant="caption", wrap=False)
        self._next = IconButton("chevron-right", tr("Next picture"))
        self._next.clicked.connect(self.next)
        self._zoom_out = IconButton("zoom-out", tr("Zoom out"))
        self._zoom_out.clicked.connect(self.zoom_out)
        self._readout = Text("", variant="caption", wrap=False)
        self._readout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._zoom_in = IconButton("zoom-in", tr("Zoom in"))
        self._zoom_in.clicked.connect(self.zoom_in)
        self._fit = IconButton("fit", tr("Fit in the window"))
        self._fit.clicked.connect(self.fit)
        self._actual = Button("1:1", variant="outline")
        self._actual.setAccessibleName(tr("Actual size"))
        self._actual.clicked.connect(self.actual_size)
        for button, tip in ((self._previous, "Previous picture (Left)"), (self._next, "Next picture (Right)"),
                            (self._zoom_out, "Zoom out (-)"), (self._zoom_in, "Zoom in (+)"),
                            (self._fit, "Fit in the window (0)"), (self._actual, "Actual size (1)")):
            button.setToolTip(tr(tip))

        self._top = QHBoxLayout()
        for widget in (self._previous, self._position, self._next):
            self._top.addWidget(widget)
        self._top.addStretch(1)
        self._action_row = QHBoxLayout()
        self._top.addLayout(self._action_row)
        for widget in (self._zoom_out, self._readout, self._zoom_in, self._fit, self._actual):
            self._top.addWidget(widget)

        self._title = Text("", wrap=False)
        self._info = Text("", variant="muted", wrap=False)
        for label in (self._title, self._info):
            label.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        self._info.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        bottom = QHBoxLayout()
        bottom.addWidget(self._title, 1)
        bottom.addWidget(self._info, 1)

        self._layout = QVBoxLayout(self)
        self._layout.setContentsMargins(0, 0, 0, 0)
        self._layout.addLayout(self._top)
        self._views = QStackedWidget()
        self._views.addWidget(self._canvas)
        self._layout.addWidget(self._views, 1)
        self._layout.addLayout(bottom)

        for keys, slot in ((("Left",), self.previous), (("Right",), self.next),
                           (("+", "="), self.zoom_in), (("-",), self.zoom_out), (("0", "F"), self.fit),
                           (("1",), self.actual_size), (("Escape",), self.close_requested.emit)):
            for key in keys:
                shortcut = QShortcut(QKeySequence(key), self)
                shortcut.setContext(Qt.ShortcutContext.WindowShortcut if window_keys
                                    else Qt.ShortcutContext.WidgetWithChildrenShortcut)
                shortcut.activated.connect(slot)

        self._apply_theme(themed(self))
        self._sync()

    def _apply_theme(self, theme: ThemeSnapshot) -> None:
        t = control_tokens(self, "image_viewer", theme)
        gap = t.metric("gap")
        self._layout.setSpacing(gap)
        self._top.setSpacing(gap // 2)
        self._action_row.setSpacing(gap // 2)
        self._readout.setMinimumWidth(t.metric("font_size") * 4)
        self._canvas.update()

    # ---- items

    def set_items(self, items: Sequence[ViewerItem], index: int = 0) -> None:
        """Show ``items``, starting at ``index``. The sequence is indexed as needed and not copied."""
        count = len(items)
        if count and not 0 <= index < count:
            raise IndexError(f"index {index} is outside the {count} items")
        self._items = items
        self._open(index if count else -1)

    def current_index(self) -> int:
        return self._index

    def current_item(self) -> ViewerItem | None:
        return self._item

    def set_current_index(self, index: int) -> None:
        if not 0 <= index < len(self._items):
            raise IndexError(f"index {index} is outside the {len(self._items)} items")
        if index != self._index:
            self._open(index)

    def next(self) -> None:
        self._step(1)

    def previous(self) -> None:
        self._step(-1)

    def _step(self, delta: int) -> None:
        count = len(self._items)
        if count < 2:
            return
        index = (self._index + delta) % count if self._loop else self._index + delta
        if 0 <= index < count:
            self._open(index)

    def _open(self, index: int) -> None:
        self._index = index
        self._item = self._items[index] if index >= 0 else None
        self._shown = None
        self._canvas.show_picture(None)
        self.set_custom_view(None)
        self._sync()
        self.current_changed.emit(index)

    def reload(self) -> None:
        """Read the pictures again, including ones that could not be opened before."""
        self._loader.reload()
        self._shown = None
        self._canvas.show_picture(None)
        self._sync()

    # ---- state

    def status(self) -> str:
        return self._status

    def picture_size(self) -> QSize:
        """The size in pixels of the picture on screen: the preview's until the full picture has arrived."""
        return self._canvas.picture_size()

    def _sync(self) -> None:
        item, loader = self._item, self._loader
        status, levels, shown = "empty", None, None
        if item is None:
            loader.want(())
        else:
            preview = item.preview
            levels = loader.get(item.source)
            if levels is not None:
                status, shown = "ready", (item.source, 0)
            else:
                if preview is not None:
                    levels = loader.get(preview, _PREVIEW_SIDE)
                    shown = (preview, _PREVIEW_SIDE) if levels is not None else None
                if not loader.failed(item.source):
                    status = "loading"
                elif levels is not None:
                    status = "preview"
                elif preview is not None and not loader.failed(preview, _PREVIEW_SIDE):
                    status = "loading"
                else:
                    status = "failed"
            keys = [(item.source, 0)]
            if preview is not None and status != "ready":
                keys.append((preview, _PREVIEW_SIDE))
            if status != "loading":
                keys += self._neighbours()
            loader.want(keys)
        if shown != self._shown:
            self._canvas.show_picture(levels, keep_view=self._shown is not None)
            self._shown = shown
        self._canvas.message = {"empty": tr("No picture"), "loading": tr("Loading…"),
                                "failed": tr("This picture could not be opened")}.get(status, "")
        self._canvas.update()
        changed = status != self._status
        self._status = status
        self._update_controls()
        if changed:
            self.status_changed.emit(status)

    def _neighbours(self) -> list[tuple[Hashable, int]]:
        count = len(self._items)
        keys = []
        for delta in (1, -1):
            index = self._index + delta
            if self._loop and count:
                index %= count
            if 0 <= index < count and index != self._index:
                keys.append((self._items[index].source, 0))
        return keys

    def _update_controls(self) -> None:
        count = len(self._items)
        several = count > 1
        for widget in (self._previous, self._position, self._next):
            widget.setVisible(several)
        self._previous.setEnabled(several and (self._loop or self._index > 0))
        self._next.setEnabled(several and (self._loop or self._index < count - 1))
        self._position.setText(tr("{:,} of {:,}").format(self._index + 1, count) if several else "")
        picture = not self._canvas.picture_size().isEmpty()
        picture = picture and self._custom is None
        for button in (self._zoom_out, self._zoom_in, self._fit):
            button.setEnabled(picture)
        self._actual.setEnabled(self._status == "ready" and self._custom is None)
        for button in self._actions.values():
            button.setEnabled(self._item is not None)

        item = self._item
        info = ""
        if self._status == "loading":
            info = tr("Loading…")
        elif self._status == "preview":
            info = tr("Original not available. Showing the preview.")
        elif self._status == "ready":
            size = self._canvas.picture_size()
            info = tr("{:,} × {:,} px").format(size.width(), size.height())
            if item is not None and item.caption:
                info += f"  ·  {item.caption}"
        title = item.title if item is not None else ""
        self._title.setText(title)
        self._title.setToolTip(title)
        self._info.setText(info)
        self._info.setToolTip(info)
        self._canvas.setAccessibleName(title or tr("Picture"))
        self._canvas.setAccessibleDescription(info)
        self._readout.setText(f"{self._canvas.zoom():.0%}" if self._status == "ready" and self._custom is None else "")

    # ---- zoom

    def zoom(self) -> float:
        """Screen pixels per picture pixel: 1.0 is one to one on the display."""
        return self._canvas.zoom()

    def is_fitted(self) -> bool:
        return self._canvas.fitted

    def set_zoom(self, zoom: float) -> None:
        if self._custom is None:
            self._canvas.zoom_to(zoom)

    def zoom_in(self) -> None:
        self.set_zoom(self._canvas.zoom() * _STEP)

    def zoom_out(self) -> None:
        self.set_zoom(self._canvas.zoom() / _STEP)

    def fit(self) -> None:
        if self._custom is None:
            self._canvas.fit()

    def actual_size(self) -> None:
        if self._status == "ready" and self._custom is None:
            self._canvas.zoom_to(1.0)

    def _toggle(self) -> None:
        if self._canvas.fitted:
            self.actual_size()
        else:
            self.fit()

    def _on_zoom(self, zoom: float) -> None:
        self._readout.setText(f"{zoom:.0%}" if self._status == "ready" else "")
        self.zoom_changed.emit(zoom)

    # ---- app parts

    def custom_view(self) -> QWidget | None:
        return self._custom

    def set_custom_view(self, widget: QWidget | None) -> None:
        """Show ``widget`` where the picture is, such as a 3D model of the item; None shows the picture again.

        Zoom controls are disabled while it shows, and previous / next still work. Going to another item shows the
        picture again. The viewer becomes the widget's parent and never deletes it, so it can be shown again.
        """
        if widget is self._custom:
            return
        if self._custom is not None:
            self._views.removeWidget(self._custom)
            self._custom.hide()
        self._custom = widget
        if widget is not None:
            self._views.addWidget(widget)
            self._views.setCurrentWidget(widget)
        else:
            self._views.setCurrentWidget(self._canvas)
        self._update_controls()

    def add_widget(self, widget: QWidget) -> None:
        """Put a widget of your own, such as a text button, in the top row beside the actions."""
        self._action_row.addWidget(widget)

    def add_action(self, key: str, label: str, *, icon: str) -> IconButton:
        """Add a button of your own to the top row. It emits ``action_triggered(key, item)``."""
        if key in self._actions:
            raise ValueError(f"There is already an action with the key {key!r}")
        button = IconButton(icon, label)
        button.setToolTip(label)
        button.clicked.connect(lambda: self._run_action(key))
        button.setEnabled(self._item is not None)
        self._actions[key] = button
        self._action_row.addWidget(button)
        return button

    def _run_action(self, key: str) -> None:
        if self._item is not None:
            self.action_triggered.emit(key, self._item)
