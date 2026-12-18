"""Compare two ImageViewer panes with optionally linked zoom and pan."""
from __future__ import annotations

from collections.abc import Callable
from functools import partial

from PySide6.QtCore import QEvent, QObject, QPointF, Qt, QTimer, Signal
from PySide6.QtGui import QKeySequence, QMouseEvent, QShortcut
from PySide6.QtWidgets import QVBoxLayout, QWidget

from vgforma_ui.components.button import Button
from vgforma_ui.components.switch import Switch
from vgforma_ui.components.text import Text
from vgforma_ui.data._thumbnails import Decoder, decode_image
from vgforma_ui.data.image_viewer import ImageViewer, ViewerItem
from vgforma_ui.layouts.boxes import Column, Row, Spacer


class _ComparePane(ImageViewer):
    activated = Signal()
    view_changed = Signal()

    def __init__(self, label: str, decoder: Decoder, cache_mb: int) -> None:
        self.label = label
        super().__init__(decoder=decoder, cache_mb=cache_mb)
        self.setAccessibleName(label)
        self._canvas.installEventFilter(self)
        self._title.installEventFilter(self)
        self._info.installEventFilter(self)
        footer = self._layout.itemAt(self._layout.count() - 1).layout()
        footer.setStretchFactor(self._info, 2)
        self._fit.hide()
        self._actual.hide()
        for key, dx, dy in (("Left", 1, 0), ("Right", -1, 0), ("Up", 0, 1), ("Down", 0, -1)):
            shortcut = QShortcut(QKeySequence(f"Ctrl+{key}"), self)
            shortcut.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
            shortcut.activated.connect(partial(self._pan, dx, dy))

    def _update_controls(self) -> None:
        super()._update_controls()
        self._canvas.setAccessibleName(self.tr("{0}: {1}").format(self.label, self._canvas.accessibleName()))
        self._elide_label(self._title)
        self._elide_label(self._info)

    @staticmethod
    def _elide_label(label: Text) -> None:
        full = label.toolTip()
        label.setText(label.fontMetrics().elidedText(full, Qt.TextElideMode.ElideRight, label.contentsRect().width()))

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        kind = event.type()
        if watched in (self._title, self._info) and kind in (QEvent.Type.Resize, QEvent.Type.FontChange):
            self._elide_label(watched)
        if watched is self._canvas:
            if kind in (QEvent.Type.FocusIn, QEvent.Type.MouseButtonPress):
                self.activated.emit()
            if (kind in (QEvent.Type.Wheel, QEvent.Type.MouseButtonDblClick)
                    or isinstance(event, QMouseEvent) and kind == QEvent.Type.MouseMove
                    and event.buttons() & Qt.MouseButton.LeftButton):
                self.view_changed.emit()
        return super().eventFilter(watched, event)

    def _pan(self, dx: int, dy: int) -> None:
        self._canvas.pan_by(QPointF(dx * self._canvas.width() / 10, dy * self._canvas.height() / 10))
        self.view_changed.emit()

    def set_zoom(self, zoom: float) -> None:
        super().set_zoom(zoom)
        self.view_changed.emit()

    def fit(self) -> None:
        super().fit()
        self.view_changed.emit()

    def actual_size(self) -> None:
        super().actual_size()
        self.view_changed.emit()

    def _picture_centre(self) -> QPointF:
        canvas = self._canvas
        return canvas.picture_point(QPointF(canvas.width() / 2, canvas.height() / 2))

    def match_view(self, source: _ComparePane) -> None:
        if source.is_fitted():
            self.fit()
            return
        source_size, target_size = source.picture_size(), self.picture_size()
        centre = source._picture_centre()
        desired = QPointF(centre.x() * target_size.width() / source_size.width(),
                          centre.y() * target_size.height() / source_size.height())
        self.set_zoom(source.zoom())
        offset = self._picture_centre() - desired
        self._canvas.pan_by(offset * (self.zoom() / self._canvas.devicePixelRatioF()))


class CompareViewer(QWidget):
    """Compare a reference and candidate image using one shared navigation state or two independent ones."""

    linked_changed = Signal(bool)
    close_requested = Signal()

    def __init__(self, parent: QWidget | None = None, *, linked: bool = True, decoder: Decoder = decode_image,
                 cache_mb: int = 256) -> None:
        if cache_mb < 0:
            raise ValueError("cache_mb must not be negative")
        super().__init__(parent)
        self._linked = linked
        self._updating = False
        first_budget = cache_mb // 2
        self._first = _ComparePane(self.tr("Reference"), decoder, first_budget)
        self._second = _ComparePane(self.tr("Candidate"), decoder, cache_mb - first_budget)
        self._active = self._leader = self._first
        self._sync = QTimer(self)
        self._sync.setSingleShot(True)
        self._sync.timeout.connect(self._synchronize)
        for pane in (self._first, self._second):
            pane.activated.connect(partial(self._activate, pane))
            pane.view_changed.connect(partial(self._view_changed, pane))
            pane.status_changed.connect(self._status_changed)
            pane.zoom_changed.connect(self._refresh_controls)
            pane.close_requested.connect(self.close_requested)

        self._link = Switch(self.tr("Link views"), checked=linked)
        self._link.toggled.connect(self.set_linked)
        self._scope = Text("", variant="caption")
        self._fit = Button(self.tr("Fit"), variant="outline")
        self._fit.clicked.connect(self.fit)
        self._actual = Button("1:1", variant="outline")
        self._actual.setAccessibleName(self.tr("Actual size"))
        self._actual.clicked.connect(self.actual_size)
        toolbar = Row(self._link, self._scope, Spacer(), self._fit, self._actual, align="center")
        close = QShortcut(QKeySequence(Qt.Key.Key_Escape), toolbar)
        close.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
        close.activated.connect(self.close_requested)

        panes = Row(gap=4)
        for pane in (self._first, self._second):
            group = Column(Text(pane.label, variant="heading"), gap=2)
            group.add(pane, 1)
            panes.add(group, 1)
        layout = Column(toolbar, parent=self)
        layout.add(panes, 1)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(layout)
        self.setFocusProxy(self._first)
        self._refresh_controls()

    def set_items(self, reference: ViewerItem | None, candidate: ViewerItem | None) -> None:
        """Replace both items, resetting zoom and pan to fit each new picture."""
        self._sync.stop()
        self._leader = self._first
        self._updating = True
        try:
            self._first.set_items((reference,) if reference is not None else ())
            self._second.set_items((candidate,) if candidate is not None else ())
        finally:
            self._updating = False
        self._refresh_controls()

    def first_view(self) -> ImageViewer:
        return self._first

    def second_view(self) -> ImageViewer:
        return self._second

    def is_linked(self) -> bool:
        return self._linked

    def set_linked(self, linked: bool) -> None:
        if linked == self._linked:
            return
        self._linked = linked
        self._link.setChecked(linked)
        if linked:
            self._leader = self._active
            self._sync.start(0)
        else:
            self._sync.stop()
        self._refresh_controls()
        self.linked_changed.emit(linked)

    def fit(self) -> None:
        self._run_command(ImageViewer.fit)

    def actual_size(self) -> None:
        if all(pane.status() == "ready" for pane in self._targets()):
            self._run_command(ImageViewer.actual_size)

    def _targets(self) -> tuple[_ComparePane, ...]:
        return (self._first, self._second) if self._linked else (self._active,)

    def _run_command(self, command: Callable[[ImageViewer], None]) -> None:
        self._sync.stop()
        self._updating = True
        try:
            for pane in self._targets():
                command(pane)
        finally:
            self._updating = False

    def _activate(self, pane: _ComparePane) -> None:
        if pane is not self._active:
            self._active = pane
            self._refresh_controls()

    def _view_changed(self, pane: _ComparePane) -> None:
        if self._updating:
            return
        self._activate(pane)
        if self._linked:
            self._leader = pane
            self._sync.start(0)

    def _status_changed(self, _status: str) -> None:
        if not self._updating:
            self._refresh_controls()
            if self._linked:
                self._sync.start(0)

    def _refresh_controls(self) -> None:
        self._scope.setVisible(not self._linked)
        if not self._linked:
            self._scope.setText(self.tr("Active: {}").format(self._active.label))
        targets = self._targets()
        self._fit.setEnabled(any(not pane.picture_size().isEmpty() for pane in targets))
        self._actual.setEnabled(all(pane.status() == "ready" for pane in targets))

    def _synchronize(self) -> None:
        if not self._linked or self._updating:
            return
        source = self._leader
        target = self._second if source is self._first else self._first
        if source.status() != "ready" or target.status() != "ready":
            return
        self._updating = True
        try:
            target.match_view(source)
        finally:
            self._updating = False
