"""Windows integration helpers: Mica/Acrylic backdrop (7.7), native notifications (7.5), and tray helper (7.8)."""
from __future__ import annotations

import ctypes
import sys

from PySide6.QtCore import QObject, QPoint, QRect, Qt, Signal
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication, QSystemTrayIcon, QWidget

from vgforma_ui.components._base import check_choice
from vgforma_ui.components._popup import place_popup, work_area
from vgforma_ui.components.menu import Menu
from vgforma_ui.theme.manager import current_theme

_BACKDROPS = {"none": 1, "mica": 2, "acrylic": 3, "tabbed": 4}
_DWMWA_USE_IMMERSIVE_DARK_MODE = 20
_DWMWA_SYSTEMBACKDROP_TYPE = 38


def set_window_backdrop(window: QWidget, backdrop: str = "mica") -> bool:
    """Apply a Windows 11 DWM backdrop (``mica``, ``acrylic``, ``tabbed``, or ``none``) to ``window``.

    Returns True when the DWM attribute was accepted; returns False safely on older OS builds or non-Windows platforms.
    """
    check_choice("backdrop", backdrop, _BACKDROPS)
    if sys.platform != "win32":
        return False
    if not window.testAttribute(Qt.WidgetAttribute.WA_WState_Created):
        window.winId()
    hwnd = int(window.winId())
    if not hwnd:
        return False
    if backdrop != "none":
        window.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
    try:
        dwmapi = ctypes.windll.dwmapi
        dark = ctypes.c_int(1 if current_theme().mode == "dark" else 0)
        dwmapi.DwmSetWindowAttribute(
            ctypes.c_void_p(hwnd),
            ctypes.c_uint(_DWMWA_USE_IMMERSIVE_DARK_MODE),
            ctypes.byref(dark),
            ctypes.sizeof(dark),
        )
        val = ctypes.c_int(_BACKDROPS[backdrop])
        hr = dwmapi.DwmSetWindowAttribute(
            ctypes.c_void_p(hwnd),
            ctypes.c_uint(_DWMWA_SYSTEMBACKDROP_TYPE),
            ctypes.byref(val),
            ctypes.sizeof(val),
        )
        return hr == 0
    except Exception:
        return False


def send_native_notification(
    title: str,
    message: str,
    *,
    icon: QIcon | None = None,
    duration_ms: int = 5000,
    parent: QObject | None = None,
) -> bool:
    """Show a native desktop notification via ``QSystemTrayIcon`` if available."""
    if not QSystemTrayIcon.isSystemTrayAvailable():
        return False
    app = QApplication.instance()
    tray_icon = icon if icon is not None and not icon.isNull() else (app.windowIcon() if app else QIcon())
    tray = QSystemTrayIcon(tray_icon, parent or app)
    tray.show()
    tray.showMessage(title, message, QSystemTrayIcon.MessageIcon.Information, duration_ms)
    return True


class TrayHelper(QObject):
    """System tray icon with a themed ``Menu``, native notifications, and an optional flyout widget."""

    activated = Signal(object)

    def __init__(
        self,
        icon: QIcon,
        tooltip: str = "",
        parent: QObject | None = None,
    ) -> None:
        super().__init__(parent)
        self._tray = QSystemTrayIcon(icon, self)
        if tooltip:
            self._tray.setToolTip(tooltip)
        self._menu: Menu | None = None
        self._flyout: QWidget | None = None
        self._tray.activated.connect(self._on_activated)

    def tray_icon(self) -> QSystemTrayIcon:
        return self._tray

    def show(self) -> None:
        self._tray.show()

    def hide(self) -> None:
        self._tray.hide()

    def set_menu(self, menu: Menu | None) -> None:
        self._menu = menu
        self._tray.setContextMenu(menu)

    def set_flyout(self, widget: QWidget | None) -> None:
        self._flyout = widget
        if widget is not None:
            widget.setWindowFlags(widget.windowFlags() | Qt.WindowType.Popup | Qt.WindowType.FramelessWindowHint)

    def show_flyout(self) -> None:
        if self._flyout is None:
            return
        geo = self._tray.geometry()
        anchor = geo if geo.isValid() else QRect(QPoint(100, 100), self._flyout.sizeHint())
        area = work_area(anchor.center(), self._flyout)
        size = self._flyout.sizeHint()
        self._flyout.resize(size)
        self._flyout.move(place_popup(anchor, size, area, 8, False))
        self._flyout.show()
        self._flyout.raise_()

    def notify(self, title: str, message: str, *, duration_ms: int = 5000) -> None:
        self._tray.showMessage(title, message, QSystemTrayIcon.MessageIcon.Information, duration_ms)

    def _on_activated(self, reason: QSystemTrayIcon.ActivationReason) -> None:
        self.activated.emit(reason)
        if reason == QSystemTrayIcon.ActivationReason.Trigger and self._flyout is not None:
            if self._flyout.isVisible():
                self._flyout.hide()
            else:
                self.show_flyout()
