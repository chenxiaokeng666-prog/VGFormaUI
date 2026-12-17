"""The empty-state slot shared by VirtualList and VirtualGrid."""
from __future__ import annotations

import shiboken6
from PySide6.QtCore import QEvent, QObject
from PySide6.QtWidgets import QAbstractItemView, QWidget


class EmptySlot(QObject):
    """Shows the app's widget over a view once loading has finished with zero rows, and hides it otherwise."""

    def __init__(self, view: QAbstractItemView, model: QObject) -> None:
        super().__init__(view)
        self._view = view
        self._model = model
        self._widget: QWidget | None = None
        for signal in (model.loading_changed, model.load_failed, model.total_changed, model.modelReset,
                       model.rowsInserted):
            signal.connect(self.sync)
        view.viewport().installEventFilter(self)

    def widget(self) -> QWidget | None:
        if self._widget is not None and not shiboken6.isValid(self._widget):
            self._widget = None
        return self._widget

    def set_widget(self, widget: QWidget | None) -> None:
        old = self.widget()
        if widget is old:
            return
        # A container the caller has already moved the old widget into now owns it: nothing to delete.
        if old is not None and not (widget is not None and widget.isAncestorOf(old)):
            old.hide()
            old.setParent(None)
            old.deleteLater()
        self._widget = widget
        if widget is not None:
            widget.setParent(self._view)
            widget.hide()
        self.sync()

    def sync(self, *_args: object) -> None:
        widget = self.widget()
        if widget is None:
            return
        model = self._model
        show = model.total() == 0 and not model.loaded_count() and not model.is_loading() and model.error() is None
        if show:
            widget.setGeometry(self._view.viewport().geometry())
            widget.raise_()
        widget.setVisible(show)

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        if event.type() in (QEvent.Type.Resize, QEvent.Type.Move, QEvent.Type.Show) and shiboken6.isValid(self._model):
            self.sync()
        return False
