"""Measure cold import time, theme switch latency, and 100k-row VirtualList scrolling.

    .venv\\Scripts\\python tools\\benchmarks.py
"""
from __future__ import annotations

import subprocess
import sys
import time

from PySide6.QtWidgets import QApplication

from vgforma_ui import ListItem, SequenceProvider, ThemeManager, VirtualList


def measure_import_ms() -> float:
    start = time.perf_counter()
    subprocess.run([sys.executable, "-c", "import vgforma_ui"], check=True)
    return (time.perf_counter() - start) * 1000


def measure_theme_switch_ms(app: QApplication, *, rounds: int = 4) -> float:
    manager = ThemeManager.install(app, preset="mist", mode="light")
    items = [ListItem(i, f"Item {i}", "Detail") for i in range(500)]
    view = VirtualList(SequenceProvider(items))
    view.resize(640, 480)
    view.show()
    app.processEvents()
    start = time.perf_counter()
    for step in range(rounds):
        manager.set_mode("dark" if step % 2 == 0 else "light")
        app.processEvents()
    elapsed = (time.perf_counter() - start) * 1000 / rounds
    view.close()
    view.deleteLater()
    app.processEvents()
    return elapsed


def measure_scroll_100k_ms(app: QApplication) -> float:
    ThemeManager.install(app, preset="mist", mode="light")
    items = [ListItem(i, f"Design {i}", f"Folder {i % 50}") for i in range(100_000)]
    view = VirtualList(SequenceProvider(items))
    view.resize(640, 480)
    view.show()
    app.processEvents()
    bar = view.verticalScrollBar()
    start = time.perf_counter()
    for fraction in (0.1, 0.25, 0.5, 0.75, 0.95, 0.0):
        bar.setValue(int(bar.maximum() * fraction))
        app.processEvents()
    elapsed = (time.perf_counter() - start) * 1000
    view.close()
    view.deleteLater()
    app.processEvents()
    return elapsed


def main() -> int:
    app = QApplication.instance() or QApplication([])
    if not isinstance(app, QApplication):
        raise RuntimeError("QApplication required")
    imp = measure_import_ms()
    switch = measure_theme_switch_ms(app)
    scroll = measure_scroll_100k_ms(app)
    print(f"cold import:      {imp:7.1f} ms")
    print(f"theme switch avg: {switch:7.1f} ms")
    print(f"scroll 100k rows: {scroll:7.1f} ms")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
