"""Measure VirtualGrid with 100,000 items backed by real JPEG files, on the Windows renderer.

    .venv\\Scripts\\python tools\\grid_benchmark.py

Writes a few hundred 1600x1200 JPEGs to a temporary folder (removed afterwards), opens a grid over them and reports
how the GUI thread and the thumbnail loader behave while scrolling, jumping and changing the query quickly.
"""
from __future__ import annotations

import random
import sys
import tempfile
import threading
import time
from pathlib import Path

from PySide6.QtCore import QRect, Qt, QTimer
from PySide6.QtGui import QColor, QImage, QPainter
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from vgforma_ui import CancelToken, GridItem, PageResult, SequenceProvider, ThemeManager, VirtualGrid, decode_image

ROWS = 100_000
FILES = 300
CACHE_MB = 128


def make_photos(folder: Path) -> list[str]:
    rng = random.Random(7)
    paths = []
    for number in range(FILES):
        image = QImage(1600, 1200, QImage.Format.Format_RGB32)
        image.fill(QColor.fromHsl(number * 37 % 360, 90, 210))
        with QPainter(image) as painter:  # enough detail that the JPEG is not trivially small
            for _ in range(900):
                painter.fillRect(QRect(rng.randrange(1600), rng.randrange(1200), rng.randrange(10, 120),
                                       rng.randrange(10, 120)), QColor.fromHsl(rng.randrange(360), 160, 130))
        path = str(folder / f"{number:03}.jpg")
        if not image.save(path, "JPG", 88):
            raise RuntimeError(f"could not write {path}")
        paths.append(path)
    return paths


class Decoder:
    """Each row is its own source, so nothing is a cache hit by accident; rows share the files on disk."""

    def __init__(self, paths: list[str]) -> None:
        self.paths = paths
        self.started = 0
        self._lock = threading.Lock()

    def __call__(self, source: object, side: int, cancel: CancelToken) -> QImage | None:
        with self._lock:
            self.started += 1
        return decode_image(self.paths[int(source) % len(self.paths)], side, cancel)  # type: ignore[call-overload]


class Ticker:
    """The longest and 95th percentile gap between 10 ms timer ticks: how long the window could not respond."""

    def __init__(self) -> None:
        self.gaps: list[float] = []
        self._last = 0.0
        self._timer = QTimer()
        self._timer.setTimerType(Qt.TimerType.PreciseTimer)
        self._timer.timeout.connect(self._tick)

    def _tick(self) -> None:
        now = time.perf_counter()
        self.gaps.append((now - self._last) * 1000)
        self._last = now

    def start(self) -> None:
        self.gaps = []
        self._last = time.perf_counter()
        self._timer.start(10)

    def stop(self) -> str:
        self._tick()
        self._timer.stop()
        ordered = sorted(self.gaps)
        return f"95% of frames under {ordered[int(len(ordered) * 0.95)]:4.0f} ms, longest {ordered[-1]:4.0f} ms"


def visible_ready(grid: VirtualGrid) -> bool:
    model, side = grid.list_model(), grid._side()
    viewport = grid.viewport().rect()
    first = grid.indexAt(viewport.topLeft() + viewport.center() / 4)
    last = grid.indexAt(viewport.bottomRight() - viewport.center() / 4)
    if not first.isValid() or not last.isValid():
        return False
    return all(grid._thumbs.get(model.item(row).source, side) is not None
               for row in range(first.row(), last.row() + 1))


def wait_for(condition, timeout: float = 30) -> float:
    start = time.perf_counter()
    while not condition():
        if time.perf_counter() - start > timeout:
            raise TimeoutError
        QTest.qWait(10)
    return (time.perf_counter() - start) * 1000


def main() -> None:
    app = QApplication([sys.argv[0], "-platform", "windows"])
    ThemeManager.install(app)
    with tempfile.TemporaryDirectory(prefix="vgforma-grid-") as folder:
        print(f"writing {FILES} JPEGs at 1600x1200 ...", flush=True)
        decoder = Decoder(make_photos(Path(folder)))
        items = [GridItem(i, f"Design {i:06}", source=i) for i in range(ROWS)]
        grid = VirtualGrid(decoder=decoder, cache_mb=CACHE_MB, page_size=ROWS, tile_width=180)
        grid.resize(1400, 900)
        start = time.perf_counter()
        grid.set_provider(SequenceProvider(items))
        grid.show()
        wait_for(lambda: grid.list_model().loaded_count() == ROWS)
        print(f"{ROWS:,} rows loaded and shown      {(time.perf_counter() - start) * 1000:6.0f} ms")
        print(f"first screen of pictures          {wait_for(lambda: visible_ready(grid)):6.0f} ms")

        bar = grid.verticalScrollBar()
        wait_for(lambda: bar.maximum() > 1_000_000)
        ticker = Ticker()

        before, peak = decoder.started, 0
        ticker.start()
        began = time.perf_counter()
        while (elapsed := time.perf_counter() - began) < 8:
            bar.setValue(int(elapsed * 9000))  # about 40 rows of tiles a second
            QTest.qWait(16)
            peak = max(peak, grid._thumbs.cached_bytes())
        result = ticker.stop()
        columns = grid._columns(ROWS)
        passed = bar.value() // grid.gridSize().height() * columns
        print(f"8 s fast scroll                   {result}")
        print(f"  tiles scrolled past {passed:6,}, decodes started {decoder.started - before:5,}")

        bar.setValue(bar.maximum() // 2)
        print(f"jump to the middle, until sharp   {wait_for(lambda: visible_ready(grid)):6.0f} ms")
        peak = max(peak, grid._thumbs.cached_bytes())

        class Slow:
            def __init__(self, query: int) -> None:
                self.query = query

            def fetch_page(self, offset: int, limit: int, cancel: CancelToken) -> PageResult:
                if cancel.wait(0.25):
                    return PageResult([])
                rows = [GridItem(i, f"query {self.query}", source=i) for i in range(self.query, self.query + 400)]
                return PageResult(rows[offset:offset + limit], total=400)

        ticker.start()
        for query in range(1, 41):
            grid.set_provider(Slow(query * 1000))
            QTest.qWait(50)
        model = grid.list_model()
        took = wait_for(lambda: model.loaded_count() > 0 and visible_ready(grid))
        result = ticker.stop()
        titles = {model.item(row).title for row in range(model.loaded_count())}
        print(f"40 queries in 2 s                 {result}")
        print(f"  last query on screen after {took:5.0f} ms, rows from older queries: "
              f"{len(titles - {'query 40000'})}")
        print(f"largest thumbnail cache           {peak / 1024 / 1024:6.0f} MB (limit {CACHE_MB} MB)")
        grid.close()
        grid.deleteLater()
        QTest.qWait(300)  # let the workers let go of the files before the folder is removed


if __name__ == "__main__":
    main()
