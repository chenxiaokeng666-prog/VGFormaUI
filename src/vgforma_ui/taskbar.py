"""Windows taskbar progress helper via ITaskbarList3."""
from __future__ import annotations

import ctypes
import sys
from typing import TYPE_CHECKING

from PySide6.QtCore import QEvent, QObject, Qt
from PySide6.QtWidgets import QWidget

from vgforma_ui.components._base import check_choice

if TYPE_CHECKING:
    from vgforma_ui.components.progress import ProgressBar

_STATES = {
    "none": 0x0,
    "indeterminate": 0x1,
    "normal": 0x2,
    "error": 0x4,
    "paused": 0x8,
}


class _GUID(ctypes.Structure):
    _fields_ = [
        ("Data1", ctypes.c_uint32),
        ("Data2", ctypes.c_uint16),
        ("Data3", ctypes.c_uint16),
        ("Data4", ctypes.c_ubyte * 8),
    ]

    @classmethod
    def from_parts(cls, d1: int, d2: int, d3: int, tail: bytes) -> _GUID:
        return cls(d1, d2, d3, (ctypes.c_ubyte * 8)(*tail))


_CLSID_TASKBAR_LIST = _GUID.from_parts(0x56FDF344, 0xFD6D, 0x11D0, b"\x95\x8A\x00\x60\x97\xC9\xA0\x90")
_IID_ITASKBAR_LIST3 = _GUID.from_parts(0xEA1AFB91, 0x9E28, 0x4B86, b"\x90\xE9\x9E\x9F\x8A\x5E\xEF\xAF")


class _ComTaskbar:
    """Thin ctypes wrapper around ITaskbarList3."""

    def __init__(self) -> None:
        self._ptr = ctypes.c_void_p()
        self._vtbl: ctypes.POINTER(ctypes.c_void_p) | None = None
        if sys.platform != "win32":
            return
        ole32 = ctypes.windll.ole32
        ole32.CoInitializeEx(None, 0x2)  # COINIT_APARTMENTTHREADED
        hr = ole32.CoCreateInstance(
            ctypes.byref(_CLSID_TASKBAR_LIST),
            None,
            1,  # CLSCTX_INPROC_SERVER
            ctypes.byref(_IID_ITASKBAR_LIST3),
            ctypes.byref(self._ptr),
        )
        if hr < 0 or not self._ptr.value:
            self._ptr = ctypes.c_void_p()
            return
        vtbl_ptr = ctypes.cast(self._ptr, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))).contents
        hr_init = ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p)(vtbl_ptr[3])
        if hr_init(self._ptr) < 0:
            self.release()
            return
        self._vtbl = vtbl_ptr

    @property
    def available(self) -> bool:
        return self._vtbl is not None and bool(self._ptr.value)

    def set_state(self, hwnd: int, flags: int) -> bool:
        if not self.available:
            return False
        fn = ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_uint32)(self._vtbl[10])
        return fn(self._ptr, ctypes.c_void_p(hwnd), flags) >= 0

    def set_value(self, hwnd: int, value: int, maximum: int) -> bool:
        if not self.available:
            return False
        fn = ctypes.WINFUNCTYPE(
            ctypes.c_long, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_uint64, ctypes.c_uint64,
        )(self._vtbl[9])
        return fn(self._ptr, ctypes.c_void_p(hwnd), value, maximum) >= 0

    def release(self) -> None:
        if self._vtbl is not None and self._ptr.value:
            fn = ctypes.WINFUNCTYPE(ctypes.c_uint32, ctypes.c_void_p)(self._vtbl[2])
            fn(self._ptr)
        self._ptr = ctypes.c_void_p()
        self._vtbl = None


class TaskbarProgress(QObject):
    """Show progress and state on a window's Windows taskbar button.

        taskbar = TaskbarProgress(window)
        taskbar.set_progress(45, 100)
        taskbar.set_state("paused")
    """

    def __init__(self, window: QWidget) -> None:
        super().__init__(window)
        self._window = window
        self._state = "none"
        self._value = 0
        self._maximum = 100
        self._com: _ComTaskbar | None = None
        window.installEventFilter(self)

    def state(self) -> str:
        return self._state

    def value(self) -> int:
        return self._value

    def maximum(self) -> int:
        return self._maximum

    def set_state(self, state: str) -> None:
        """Set the taskbar indicator state: none, indeterminate, normal, error or paused."""
        self._state = check_choice("state", state, _STATES)
        self._push()

    def set_progress(self, value: int, maximum: int = 100) -> None:
        """Update the taskbar progress bar, switching from none/indeterminate to normal."""
        if maximum < 1:
            raise ValueError("maximum must be at least 1")
        self._maximum = int(maximum)
        self._value = max(0, min(self._maximum, int(value)))
        if self._state in ("none", "indeterminate"):
            self._state = "normal"
        self._push()

    def clear(self) -> None:
        """Hide taskbar progress."""
        self._state = "none"
        self._push()

    def bind(self, bar: ProgressBar) -> None:
        """Follow a ProgressBar's value and indeterminate range automatically."""
        def sync(*_: object) -> None:
            if bar.minimum() == 0 and bar.maximum() == 0:
                self.set_state("indeterminate")
            else:
                span = max(1, bar.maximum() - bar.minimum())
                self.set_progress(max(0, bar.value() - bar.minimum()), span)

        bar.valueChanged.connect(sync)
        sync()

    def _ensure_com(self) -> _ComTaskbar:
        if self._com is None:
            self._com = _ComTaskbar()
        return self._com

    def _push(self) -> None:
        if not self._window.testAttribute(Qt.WidgetAttribute.WA_WState_Created):
            return
        hwnd = int(self._window.winId())
        if not hwnd:
            return
        com = self._ensure_com()
        if not com.available:
            return
        com.set_state(hwnd, _STATES[self._state])
        if self._state in ("normal", "paused", "error"):
            com.set_value(hwnd, self._value, self._maximum)

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        if watched is self._window:
            kind = event.type()
            if kind in (QEvent.Type.Show, QEvent.Type.WinIdChange):
                self._push()
            elif kind == QEvent.Type.Destroy and self._com is not None:
                self._com.release()
                self._com = None
        return super().eventFilter(watched, event)
