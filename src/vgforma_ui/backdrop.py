"""Optional native Windows 11 backdrop for framed Qt windows."""
from __future__ import annotations

import ctypes
import sys

from PySide6.QtWidgets import QApplication, QWidget

# DWMWINDOWATTRIBUTE and DWM_SYSTEMBACKDROP_TYPE from dwmapi.h
_DARK = 20
_BACKDROP = 38
_NONE, _MAIN_WINDOW = 1, 2


def _supported() -> bool:
    return (sys.platform == "win32" and QApplication.platformName() == "windows"
            and sys.getwindowsversion().build >= 22621)


def _set_attributes(hwnd: int, enabled: bool, dark: bool) -> bool:
    set_attr = ctypes.WinDLL("dwmapi").DwmSetWindowAttribute
    set_attr.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_void_p, ctypes.c_uint]
    set_attr.restype = ctypes.c_long

    def write(attribute: int, value: int) -> bool:
        data = ctypes.c_int(value)
        return set_attr(hwnd, attribute, ctypes.byref(data), ctypes.sizeof(data)) >= 0

    write(_DARK, int(dark))
    return write(_BACKDROP, _MAIN_WINDOW if enabled else _NONE)


def set_window_mica(window: QWidget, enabled: bool = True, *, dark: bool = False) -> bool:
    """Request Windows Mica on the native frame. Returns whether DWM accepted the request.

    Call on the GUI thread after creating the window. Reapply after native handle changes.
    Windows decides visibility, including transparency and contrast preferences. This does
    not change client opacity, global Windows preferences or window flags.
    """
    if not window.isWindow():
        raise ValueError("Mica requires a top-level window")
    if not _supported():
        return False
    try:
        return _set_attributes(int(window.winId()), enabled, dark)
    except (AttributeError, OSError):
        return False
