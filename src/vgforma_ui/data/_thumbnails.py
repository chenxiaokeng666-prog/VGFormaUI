"""Background thumbnail decoding with a priority list and a byte-bounded cache."""
from __future__ import annotations

import os
import queue
import threading
from collections import OrderedDict
from collections.abc import Callable, Hashable, Sequence

from PySide6.QtCore import QObject, Qt, QTimer, Signal
from PySide6.QtGui import QImage, QImageReader, QPixmap

from vgforma_ui.data.provider import CancelToken

Decoder = Callable[[Hashable, int, CancelToken], "QImage | None"]

_WORKERS = 3
_POLL_MS = 15
_MAX_FAILURES = 20_000


def decode_image(source: Hashable, side: int, cancel: CancelToken) -> QImage | None:
    """The default decoder of ``VirtualGrid`` and ``ImageViewer``: read an image file, upright.

    The result is at most ``side`` pixels on its longer edge, or full size when ``side`` is 0.
    """
    if cancel.cancelled or not isinstance(source, str | os.PathLike):
        return None
    reader = QImageReader(os.fspath(source))
    reader.setAutoTransform(True)
    size = reader.size()
    if side and size.isValid() and max(size.width(), size.height()) > side:
        # Decoders such as JPEG can produce the small size directly, without ever holding the full picture.
        reader.setScaledSize(size.scaled(side, side, Qt.AspectRatioMode.KeepAspectRatio))
    image = reader.read()
    return None if image.isNull() else image


class _Shared:
    """State shared with the worker threads. Holds no widget or QObject, so it may outlive its grid."""

    def __init__(self, decoder: Decoder) -> None:
        self.decoder = decoder
        self.condition = threading.Condition()
        self.pending: list[tuple[Hashable, int]] = []
        # A request stays here from the moment a worker takes it until the GUI thread has collected the result,
        # so it cannot be requested twice.
        self.running: dict[tuple[Hashable, int], CancelToken] = {}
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
            try:
                image = self.decoder(key[0], key[1], token)
            except Exception:  # a picture that cannot be read is an ordinary outcome: the tile says so
                image = None
            if isinstance(image, QImage) and key[1] and max(image.width(), image.height()) > key[1]:
                image = image.scaled(key[1], key[1], Qt.AspectRatioMode.KeepAspectRatio,
                                     Qt.TransformationMode.SmoothTransformation)
            self.results.put((key, token, image if isinstance(image, QImage) and not image.isNull() else None))


class Thumbnails(QObject):
    """GUI-thread side: decides what is wanted, turns results into pixmaps and keeps the cache within its budget."""

    changed = Signal()

    def __init__(self, decoder: Decoder, limit_bytes: int, parent: QObject) -> None:
        super().__init__(parent)
        self._shared = _Shared(decoder)
        self._limit = limit_bytes
        self._cache: OrderedDict[tuple[Hashable, int], tuple[QPixmap, int]] = OrderedDict()
        self._bytes = 0
        self._failed: OrderedDict[Hashable, None] = OrderedDict()
        self._wanted: set[tuple[Hashable, int]] = set()
        self._threads: list[threading.Thread] = []
        self._poll = QTimer(self)
        self._poll.setInterval(_POLL_MS)
        self._poll.timeout.connect(self._drain)
        shared = self._shared  # not self: this runs while the object is being destroyed
        self.destroyed.connect(lambda: shared.close())

    @property
    def limit(self) -> int:
        return self._limit

    def get(self, source: Hashable, side: int) -> QPixmap | None:
        key = (source, side)
        entry = self._cache.get(key)
        if entry is None:
            return None
        self._cache.move_to_end(key)
        return entry[0]

    def has(self, source: Hashable) -> bool:
        return any(key[0] == source for key in self._cache)

    def failed(self, source: Hashable) -> bool:
        return source in self._failed

    def cached_bytes(self) -> int:
        return self._bytes

    def idle(self) -> bool:
        with self._shared.condition:
            return not self._shared.pending and not self._shared.running

    def reload(self) -> None:
        self._cache.clear()
        self._failed.clear()
        self._bytes = 0

    def want(self, sources: Sequence[Hashable], side: int) -> None:
        """Replace what should be decoded, most urgent first. Anything else is dropped or cancelled."""
        keys = list(dict.fromkeys((source, side) for source in sources if source not in self._failed))
        self._wanted = set(keys)
        shared = self._shared
        with shared.condition:
            for key, token in shared.running.items():
                if key not in self._wanted:
                    token.cancel()
            shared.pending = [key for key in keys if key not in self._cache and key not in shared.running]
            if shared.pending:
                while len(self._threads) < _WORKERS:
                    thread = threading.Thread(target=shared.work, name="vgforma-thumbnails", daemon=True)
                    self._threads.append(thread)
                    thread.start()
                shared.condition.notify_all()
            busy = bool(shared.pending or shared.running)
        if busy and not self._poll.isActive():
            self._poll.start()

    def _drain(self) -> None:
        shared = self._shared
        changed = False
        while not shared.results.empty():
            key, token, image = shared.results.get()
            with shared.condition:
                shared.running.pop(key, None)
            changed = True
            if image is not None:
                self._insert(key, image)
            elif not token.cancelled:
                self._failed[key[0]] = None
                while len(self._failed) > _MAX_FAILURES:
                    self._failed.popitem(last=False)
        if self.idle():
            self._poll.stop()
        if changed:
            self.changed.emit()

    def _insert(self, key: tuple[Hashable, int], image: QImage) -> None:
        if key in self._cache:
            return
        size = image.width() * image.height() * 4
        if key not in self._wanted and self._bytes + size > self._limit:
            return  # arrived after the view moved on, and there is no spare room for it
        self._cache[key] = (QPixmap.fromImage(image), size)
        self._bytes += size
        if self._bytes > self._limit:
            for old in [k for k in self._cache if k not in self._wanted]:
                self._bytes -= self._cache.pop(old)[1]
                if self._bytes <= self._limit:
                    break
