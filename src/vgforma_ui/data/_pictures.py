"""Background loading of full-size pictures and their previews. Used by ImageViewer."""
from __future__ import annotations

import queue
import threading
from collections import OrderedDict
from collections.abc import Hashable, Sequence

from PySide6.QtCore import QObject, Qt, QTimer, Signal
from PySide6.QtGui import QImage

from vgforma_ui.data._thumbnails import Decoder
from vgforma_ui.data.provider import CancelToken

Key = tuple[Hashable, int]  # (source, side); side 0 is the full picture
Levels = tuple[QImage, ...]  # the picture, then halves of it, for fast painting when zoomed out

_WORKERS = 2
_POLL_MS = 15
_SMALLEST_LEVEL = 512


def _levels(image: QImage, cancel: CancelToken) -> Levels:
    fast = QImage.Format.Format_ARGB32_Premultiplied if image.hasAlphaChannel() else QImage.Format.Format_RGB32
    if image.format() != fast:
        image = image.convertToFormat(fast)
    levels = [image]
    while max(levels[-1].width(), levels[-1].height()) > _SMALLEST_LEVEL * 2 and not cancel.cancelled:
        last = levels[-1]
        levels.append(last.scaled(max(1, last.width() // 2), max(1, last.height() // 2),
                                  Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.SmoothTransformation))
    return tuple(levels)


class _Shared:
    """State shared with the worker threads. Holds no widget or QObject, so it may outlive its viewer."""

    def __init__(self, decoder: Decoder) -> None:
        self.decoder = decoder
        self.condition = threading.Condition()
        self.pending: list[Key] = []
        self.running: dict[Key, CancelToken] = {}
        self.results: queue.SimpleQueue = queue.SimpleQueue()
        self.closed = False

    def close(self) -> None:
        with self.condition:
            self.closed = True
            self.pending.clear()
            for token in self.running.values():
                token.cancel()
            self.condition.notify_all()

    def work(self) -> None:
        while True:
            with self.condition:
                while not self.closed and not self.pending:
                    self.condition.wait()
                if self.closed:
                    return
                key = self.pending.pop(0)
                token = self.running[key] = CancelToken()
            levels = None
            try:
                image = self.decoder(key[0], key[1], token)
                if isinstance(image, QImage) and not image.isNull():
                    levels = _levels(image, token)
            except Exception:  # a picture that cannot be read is an ordinary outcome: the viewer says so
                levels = None
            self.results.put((key, token, levels))


class PictureLoader(QObject):
    """GUI-thread side: what is wanted, what has arrived, and a byte-bounded cache of it."""

    changed = Signal()

    def __init__(self, decoder: Decoder, limit_bytes: int, parent: QObject) -> None:
        super().__init__(parent)
        self._shared = _Shared(decoder)
        self._limit = limit_bytes
        self._cache: OrderedDict[Key, Levels] = OrderedDict()
        self._bytes = 0
        self._failed: set[Key] = set()
        self._wanted: list[Key] = []
        self._threads: list[threading.Thread] = []
        self._poll = QTimer(self)
        self._poll.setInterval(_POLL_MS)
        self._poll.timeout.connect(self._drain)
        shared = self._shared  # not self: this runs while the object is being destroyed
        self.destroyed.connect(lambda: shared.close())

    def get(self, source: Hashable, side: int = 0) -> Levels | None:
        levels = self._cache.get((source, side))
        if levels is not None:
            self._cache.move_to_end((source, side))
        return levels

    def cached(self, source: Hashable, side: int = 0) -> bool:
        return (source, side) in self._cache

    def failed(self, source: Hashable, side: int = 0) -> bool:
        return (source, side) in self._failed

    def cached_bytes(self) -> int:
        return self._bytes

    def reload(self) -> None:
        self._cache.clear()
        self._failed.clear()
        self._bytes = 0

    def want(self, keys: Sequence[Key]) -> None:
        """Replace what should be decoded, most urgent first; the first key is the picture on screen."""
        self._wanted = list(dict.fromkeys(keys))
        self._trim()
        shared = self._shared
        with shared.condition:
            for key, token in shared.running.items():
                if key not in self._wanted:
                    token.cancel()
            shared.pending = [key for key in self._wanted
                              if key not in self._cache and key not in self._failed and key not in shared.running]
            if shared.pending:
                while len(self._threads) < _WORKERS:
                    thread = threading.Thread(target=shared.work, name="vgforma-pictures", daemon=True)
                    self._threads.append(thread)
                    thread.start()
                shared.condition.notify_all()
            busy = bool(shared.pending or shared.running)
        if busy and not self._poll.isActive():
            self._poll.start()

    def _drain(self) -> None:
        shared = self._shared
        changed = False
        retry = False
        while not shared.results.empty():
            key, token, levels = shared.results.get()
            with shared.condition:
                shared.running.pop(key, None)
            if token.cancelled:
                retry = retry or key in self._wanted  # stepped away and back while it ran
                continue
            changed = True
            if levels is None:
                self._failed.add(key)
            elif key not in self._cache:
                self._cache[key] = levels
                self._bytes += sum(level.sizeInBytes() for level in levels)
        if retry:
            self.want(self._wanted)
        with shared.condition:
            if not shared.pending and not shared.running:
                self._poll.stop()
        if changed:
            self.changed.emit()
            self._trim()

    def _trim(self) -> None:
        keep = self._wanted[:1]
        spare = [k for k in self._cache if k not in self._wanted] + [k for k in reversed(self._wanted[1:])
                                                                      if k in self._cache]
        for key in spare:
            if self._bytes <= self._limit:
                return
            if key not in keep:
                self._bytes -= sum(level.sizeInBytes() for level in self._cache.pop(key))
