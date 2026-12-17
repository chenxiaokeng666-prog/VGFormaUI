"""Check TitleBar against a real Windows frame. A small window appears for a few seconds.

    .venv\\Scripts\\python tools\\titlebar_check.py

The test suite runs offscreen and cannot see the native part: caption removal, hit-test answers, the maximise
button being non-client (which Snap layouts needs). Exits with code 1 if any check fails.
"""
from __future__ import annotations

import ctypes
import faulthandler
import sys
from collections.abc import Callable
from ctypes import wintypes as w

from PySide6.QtCore import QPoint, QTimer
from PySide6.QtGui import QIcon, QPixmap
from PySide6.QtWidgets import QApplication, QMainWindow, QPushButton, QWidget

from vgforma_ui import ThemeManager, TitleBar


def main() -> int:
    if sys.platform != "win32":
        print("This check needs Windows.")
        return 1
    app = QApplication([sys.argv[0], "-platform", "windows"])
    app.setQuitOnLastWindowClosed(False)  # the last step checks the window after it closed
    ThemeManager.install(app)
    user32 = ctypes.WinDLL("user32")
    user32.SendMessageW.argtypes = [w.HWND, w.UINT, w.WPARAM, w.LPARAM]
    user32.SendMessageW.restype = ctypes.c_ssize_t
    user32.PostMessageW.argtypes = [w.HWND, w.UINT, w.WPARAM, w.LPARAM]
    user32.IsZoomed.argtypes = [w.HWND]
    user32.GetWindowRect.argtypes = [w.HWND, ctypes.POINTER(w.RECT)]
    user32.ClientToScreen.argtypes = [w.HWND, ctypes.POINTER(w.POINT)]

    window = QMainWindow()
    window.setWindowTitle("TitleBar check")
    icon = QPixmap(32, 32)
    icon.fill()
    window.setWindowIcon(QIcon(icon))
    window.setCentralWidget(QWidget())
    bar = TitleBar(window)
    host = QPushButton("App button")
    bar.add_widget(host, side="end")
    window.resize(760, 360)
    window.show()
    hwnd = int(window.winId())
    failures: list[str] = []

    def check(name: str, passed: bool, detail: object = "") -> None:
        print(f"  {'ok  ' if passed else 'FAIL'} {name}" + (f"  ({detail})" if detail != "" else ""))
        if not passed:
            failures.append(name)

    def client_origin() -> tuple[int, int]:
        point = w.POINT(0, 0)
        user32.ClientToScreen(hwnd, ctypes.byref(point))
        return point.x, point.y

    def window_rect() -> w.RECT:
        rect = w.RECT()
        user32.GetWindowRect(hwnd, ctypes.byref(rect))
        return rect

    def lparam(x: int, y: int) -> int:
        return ((y & 0xFFFF) << 16) | (x & 0xFFFF)

    def hit(point: QPoint) -> int:
        ratio = window.devicePixelRatioF()
        x, y = client_origin()
        return user32.SendMessageW(hwnd, 0x84, 0, lparam(x + round(point.x() * ratio), y + round(point.y() * ratio)))

    def centre(widget: QWidget) -> QPoint:
        return widget.mapTo(window, widget.rect().center())

    def click_maximise() -> None:
        ratio = window.devicePixelRatioF()
        x, y = client_origin()
        point = centre(bar._maximize)
        where = lparam(x + round(point.x() * ratio), y + round(point.y() * ratio))
        # Posted, like real input: Qt shows mouse messages to native event filters only from its event loop.
        user32.PostMessageW(hwnd, 0xA1, 9, where)
        user32.PostMessageW(hwnd, 0xA2, 9, where)

    original: list[object] = []

    def normal() -> None:
        print("normal window")
        check("custom frame is active", bar.is_custom_frame())
        check("native caption is gone", client_origin()[1] == window_rect().top)
        check("title is draggable", hit(centre(bar._title_slot)) == 2)
        check("icon opens the system menu", hit(centre(bar._icon_slot)) == 3)
        check("maximise button is HTMAXBUTTON (Snap layouts)", hit(centre(bar._maximize)) == 9)
        check("minimise button gets its own clicks", hit(centre(bar._minimize)) == 1)
        check("close button gets its own clicks", hit(centre(bar._close)) == 1)
        check("app button gets its own clicks", hit(centre(host)) == 1)
        check("content area is client", hit(QPoint(380, 250)) == 1)
        check("top edge resizes", hit(QPoint(380, 1)) == 12)
        rect = window_rect()
        middle = (rect.top + rect.bottom) // 2
        check("left edge resizes", user32.SendMessageW(hwnd, 0x84, 0, lparam(rect.left + 2, middle)) == 10)
        check("right edge resizes", user32.SendMessageW(hwnd, 0x84, 0, lparam(rect.right - 3, middle)) == 11)
        bottom = lparam((rect.left + rect.right) // 2, rect.bottom - 3)
        check("bottom edge resizes", user32.SendMessageW(hwnd, 0x84, 0, bottom) == 15)
        check("Qt size is unchanged", window.size().toTuple() == (760, 360), window.size().toTuple())
        original.append(window.geometry())
        click_maximise()

    def maximised() -> None:
        print("maximised")
        check("maximise button maximises", bool(user32.IsZoomed(hwnd)))
        top = window.screen().availableGeometry().top() * window.devicePixelRatioF()
        check("content starts at the top of the work area", abs(client_origin()[1] - top) <= 1, client_origin()[1])
        check("top edge is draggable, not a resize border", hit(QPoint(window.width() // 2, 2)) == 2)
        check("button shows Restore", bar._maximize.accessibleName() == "Restore")
        click_maximise()

    def restored() -> None:
        print("restored")
        check("restore button restores", not user32.IsZoomed(hwnd))
        check("geometry is what it was", window.geometry() == original[0], window.geometry())
        bar._close.click()

    def closed() -> None:
        print("close")
        check("close button closes the window", not window.isVisible())
        app.quit()

    steps: list[Callable[[], None]] = [normal, maximised, restored, closed]

    def run(index: int = 0) -> None:
        try:
            steps[index]()
        except Exception as error:  # a broken check must not leave the window open
            failures.append(repr(error))
            print(f"  FAIL {error!r}")
            app.quit()
            return
        if index + 1 < len(steps):
            QTimer.singleShot(900, lambda: run(index + 1))

    QTimer.singleShot(900, run)
    faulthandler.dump_traceback_later(40, exit=True)  # a native modal loop would outlive app.quit()
    app.exec()
    print(f"\n{len(failures)} failed" if failures else "\nAll checks passed")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
