"""Windows-only frame handling for TitleBar. Internal.

The window keeps its normal styles. Only the caption strip is taken into the client area, and hit tests over that
strip are answered from the TitleBar's layout, so moving, resizing, the system menu and Snap stay native.
"""
from __future__ import annotations

import ctypes
import sys
from collections.abc import Callable
from typing import Any, Protocol

from PySide6.QtCore import QAbstractNativeEventFilter, QPoint
from PySide6.QtWidgets import QApplication

HTCLIENT, HTCAPTION, HTSYSMENU, HTMAXBUTTON, HTTOP, HTTOPLEFT, HTTOPRIGHT = 1, 2, 3, 9, 12, 13, 14
# Answers from Windows that are kept as they are: the side and bottom resize borders.
_NATIVE_BORDERS = frozenset({10, 11, 15, 16, 17})
HIT_CODES = {"client": HTCLIENT, "caption": HTCAPTION, "icon": HTSYSMENU, "maximize": HTMAXBUTTON}

_WM_NCCALCSIZE, _WM_NCHITTEST = 0x0083, 0x0084
_WM_NCMOUSEMOVE, _WM_NCLBUTTONDOWN, _WM_NCLBUTTONUP, _WM_NCLBUTTONDBLCLK = 0x00A0, 0x00A1, 0x00A2, 0x00A3
_WM_NCMOUSELEAVE = 0x02A2
_SM_CYSIZEFRAME, _SM_CXPADDEDBORDER = 33, 92
_SWP_FRAME_CHANGED = 0x0037  # NOSIZE | NOMOVE | NOZORDER | NOACTIVATE | FRAMECHANGED
_TME_LEAVE, _TME_NONCLIENT = 0x0002, 0x0010


class Caption(Protocol):
    def hit_region(self, position: QPoint) -> str: ...
    def device_pixel_ratio(self) -> float: ...
    def set_maximize_state(self, *, hovered: bool, pressed: bool) -> None: ...
    def toggle_maximized(self) -> None: ...


def _user32() -> Any:
    from ctypes import wintypes as w

    dll = ctypes.WinDLL("user32")  # a private instance, so these signatures don't leak into the app
    signatures: dict[str, tuple[list[Any], Any]] = {
        "DefWindowProcW": ([w.HWND, w.UINT, w.WPARAM, w.LPARAM], ctypes.c_ssize_t),
        "IsZoomed": ([w.HWND], w.BOOL),
        "ScreenToClient": ([w.HWND, ctypes.POINTER(w.POINT)], w.BOOL),
        "GetDpiForWindow": ([w.HWND], w.UINT),
        "GetSystemMetricsForDpi": ([ctypes.c_int, w.UINT], ctypes.c_int),
        "SetWindowPos": ([w.HWND, w.HWND, *([ctypes.c_int] * 4), w.UINT], w.BOOL),
        "TrackMouseEvent": ([ctypes.c_void_p], w.BOOL),
    }
    for name, (argtypes, restype) in signatures.items():
        function = getattr(dll, name)
        function.argtypes, function.restype = argtypes, restype
    return dll


class _TrackMouseEvent(ctypes.Structure):
    _fields_ = [("cbSize", ctypes.c_uint32), ("dwFlags", ctypes.c_uint32),
                ("hwndTrack", ctypes.c_void_p), ("dwHoverTime", ctypes.c_uint32)]


class _Filter(QAbstractNativeEventFilter):
    def __init__(self) -> None:
        super().__init__()
        self.user32 = _user32()
        self.captions: dict[int, Caption] = {}
        self._pressed: int | None = None

    def nativeEventFilter(self, event_type: Any, message: Any) -> tuple[bool, int]:
        from ctypes import wintypes as w

        msg = w.MSG.from_address(int(message))
        caption = self.captions.get(msg.hWnd or 0)
        if caption is None:
            return False, 0
        hwnd, kind = msg.hWnd, msg.message
        if kind == _WM_NCCALCSIZE and msg.wParam:
            return self._client_area(hwnd, msg.wParam, msg.lParam)
        if kind == _WM_NCHITTEST:
            return True, self._hit_test(hwnd, caption, msg.wParam, msg.lParam)
        if kind == _WM_NCMOUSEMOVE:
            over = msg.wParam == HTMAXBUTTON
            caption.set_maximize_state(hovered=over, pressed=over and self._pressed == hwnd)
            if over:
                track = _TrackMouseEvent(ctypes.sizeof(_TrackMouseEvent), _TME_LEAVE | _TME_NONCLIENT, hwnd, 0)
                self.user32.TrackMouseEvent(ctypes.byref(track))
        elif kind == _WM_NCMOUSELEAVE:
            self._pressed = None
            caption.set_maximize_state(hovered=False, pressed=False)
        elif kind in (_WM_NCLBUTTONDOWN, _WM_NCLBUTTONDBLCLK) and msg.wParam == HTMAXBUTTON:
            # Swallowed: the default handler would draw and track a classic caption button.
            self._pressed = hwnd
            caption.set_maximize_state(hovered=True, pressed=True)
            return True, 0
        elif kind == _WM_NCLBUTTONUP and msg.wParam == HTMAXBUTTON:
            was_pressed, self._pressed = self._pressed == hwnd, None
            caption.set_maximize_state(hovered=True, pressed=False)
            if was_pressed:
                caption.toggle_maximized()
            return True, 0
        return False, 0

    def _client_area(self, hwnd: int, wparam: int, lparam: int) -> tuple[bool, int]:
        from ctypes import wintypes as w

        rect = w.RECT.from_address(lparam)
        top = rect.top
        result = self.user32.DefWindowProcW(hwnd, _WM_NCCALCSIZE, wparam, lparam)
        if result:
            return True, result
        rect.top = top
        if self.user32.IsZoomed(hwnd):
            # A maximised window hangs over the work area by the frame thickness.
            dpi = self.user32.GetDpiForWindow(hwnd)
            rect.top += self._frame(dpi)
        return True, 0

    def _frame(self, dpi: int) -> int:
        metric = self.user32.GetSystemMetricsForDpi
        return metric(_SM_CYSIZEFRAME, dpi) + metric(_SM_CXPADDEDBORDER, dpi)

    def _hit_test(self, hwnd: int, caption: Caption, wparam: int, lparam: int) -> int:
        from ctypes import wintypes as w

        native = self.user32.DefWindowProcW(hwnd, _WM_NCHITTEST, wparam, lparam)
        if native in _NATIVE_BORDERS:
            return int(native)
        point = w.POINT(ctypes.c_short(lparam & 0xFFFF).value, ctypes.c_short((lparam >> 16) & 0xFFFF).value)
        self.user32.ScreenToClient(hwnd, ctypes.byref(point))
        ratio = caption.device_pixel_ratio()
        region = caption.hit_region(QPoint(int(point.x / ratio), int(point.y / ratio)))
        if not self.user32.IsZoomed(hwnd) and region != "maximize":
            border = self._frame(self.user32.GetDpiForWindow(hwnd))
            if 0 <= point.y < border // 2:
                if native == HTTOPLEFT or point.x < border:
                    return HTTOPLEFT
                if native == HTTOPRIGHT:
                    return HTTOPRIGHT
                if region != "client":
                    return HTTOP
        return HIT_CODES[region]


_filter: _Filter | None = None


def supported() -> bool:
    app = QApplication.instance()
    return sys.platform == "win32" and isinstance(app, QApplication) and app.platformName() == "windows"


def attach(hwnd: int, caption: Caption) -> Callable[[], None]:
    """Give ``hwnd`` a client-drawn caption. Returns a function that stops handling it."""
    global _filter
    if _filter is None:
        _filter = _Filter()
        QApplication.instance().installNativeEventFilter(_filter)
    handler = _filter
    handler.captions[hwnd] = caption
    handler.user32.SetWindowPos(hwnd, None, 0, 0, 0, 0, _SWP_FRAME_CHANGED)

    def detach() -> None:
        if handler.captions.get(hwnd) is caption:
            del handler.captions[hwnd]

    return detach
