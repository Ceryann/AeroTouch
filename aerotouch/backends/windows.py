"""Backend Windows murni ctypes (tanpa pynput untuk output -> latensi rendah, dependensi sedikit).

SetCursorPos untuk gerak kursor, mouse_event untuk tombol/scroll. mouse_event secara resmi
'superseded' oleh SendInput namun masih didukung penuh; cukup untuk saat ini. Ganti ke SendInput
bila butuh integritas lebih (mis. UIPI / aplikasi elevated).

Tombol yang sedang tertekan (dan Ctrl untuk zoom) dicatat dan dilepas otomatis di close()
(mis. keluar lewat hotkey saat drag), supaya tombol tidak pernah "nyangkut".
"""
from __future__ import annotations

import ctypes
from ctypes import wintypes

from . import InputBackend
from .monitors import Rect, order_monitors, select_monitor

_user32 = ctypes.windll.user32
_LEFTDOWN, _LEFTUP, _RIGHTDOWN, _RIGHTUP, _WHEEL = 0x0002, 0x0004, 0x0008, 0x0010, 0x0800
_WHEEL_DELTA = 120
_VK_CONTROL, _KEYEVENTF_KEYUP, _KEYEVENTF_EXTENDED = 0x11, 0x0002, 0x0001
_VK = {"left": 0x25, "up": 0x26, "right": 0x27, "down": 0x28, "pageup": 0x21, "pagedown": 0x22,
       "end": 0x23, "home": 0x24, "esc": 0x1B}
_EXTENDED = {"left", "up", "right", "down", "pageup", "pagedown", "end", "home"}  # tanpa flag ini = numpad
_FLAGS = {
    ("left", True): _LEFTDOWN, ("left", False): _LEFTUP,
    ("right", True): _RIGHTDOWN, ("right", False): _RIGHTUP,
}


class _MONITORINFO(ctypes.Structure):
    _fields_ = [("cbSize", wintypes.DWORD), ("rcMonitor", wintypes.RECT),
                ("rcWork", wintypes.RECT), ("dwFlags", wintypes.DWORD)]


def list_monitors() -> list[Rect]:
    """Semua monitor (utama dulu, lalu kiri ke kanan) dalam koordinat desktop virtual."""
    found: list[tuple[Rect, bool]] = []
    proc_t = ctypes.WINFUNCTYPE(wintypes.BOOL, ctypes.c_void_p, ctypes.c_void_p,
                                ctypes.POINTER(wintypes.RECT), wintypes.LPARAM)

    def cb(hmon, _hdc, _rect, _lparam):
        info = _MONITORINFO()
        info.cbSize = ctypes.sizeof(_MONITORINFO)
        if _user32.GetMonitorInfoW(ctypes.c_void_p(hmon), ctypes.byref(info)):
            r = info.rcMonitor
            found.append(((r.left, r.top, r.right, r.bottom), bool(info.dwFlags & 1)))
        return True

    _user32.GetMonitorInfoW.argtypes = [ctypes.c_void_p, ctypes.POINTER(_MONITORINFO)]
    _user32.EnumDisplayMonitors.argtypes = [ctypes.c_void_p, ctypes.c_void_p, proc_t, wintypes.LPARAM]
    _user32.EnumDisplayMonitors(None, None, proc_t(cb), 0)
    return order_monitors(found)


class WindowsBackend(InputBackend):
    def __init__(self, monitor: int = 0) -> None:
        # Tanpa ini Windows menskalakan koordinat pada layar DPI tinggi (kursor 'meleset').
        try:
            _user32.SetProcessDPIAware()
        except Exception:
            pass
        try:
            left, top, right, bottom = select_monitor(list_monitors(), monitor)
        except Exception:  # enumerasi gagal: jatuh ke monitor utama
            left, top, right, bottom = 0, 0, _user32.GetSystemMetrics(0), _user32.GetSystemMetrics(1)
        self._ox, self._oy = left, top  # asal monitor terpilih di desktop virtual
        self._w, self._h = right - left, bottom - top
        self._held: set[str] = set()
        self._ctrl_down = False
        self._last_set: tuple[int, int] | None = None  # posisi terakhir yang kita taruh (deteksi mouse asli)
        _user32.mouse_event.argtypes = [
            wintypes.DWORD, wintypes.DWORD, wintypes.DWORD, wintypes.DWORD, ctypes.c_size_t]
        _user32.SetCursorPos.argtypes = [ctypes.c_int, ctypes.c_int]
        _user32.keybd_event.argtypes = [
            wintypes.BYTE, wintypes.BYTE, wintypes.DWORD, ctypes.c_size_t]

    def screen_size(self) -> tuple[int, int]:
        return self._w, self._h

    def move(self, x: int, y: int) -> None:
        x = self._ox + max(0, min(int(x), self._w - 1))
        y = self._oy + max(0, min(int(y), self._h - 1))
        _user32.SetCursorPos(x, y)
        self._last_set = (x, y)

    def physical_cursor_moved(self, tol: int) -> bool:
        if self._last_set is None:
            return False
        pt = wintypes.POINT()
        if not _user32.GetCursorPos(ctypes.byref(pt)):
            return False
        if abs(pt.x - self._last_set[0]) > tol or abs(pt.y - self._last_set[1]) > tol:
            self._last_set = (pt.x, pt.y)  # sinkronkan: satu deteksi per gerakan, bukan per frame diam
            return True
        return False

    def tap_key(self, name: str) -> None:
        vk = _VK[name]  # KeyError bila nama tidak dikenal (bug pemanggil)
        ext = _KEYEVENTF_EXTENDED if name in _EXTENDED else 0
        _user32.keybd_event(vk, 0, ext, 0)
        _user32.keybd_event(vk, 0, ext | _KEYEVENTF_KEYUP, 0)

    def ctrl(self, down: bool) -> None:
        _user32.keybd_event(_VK_CONTROL, 0, 0 if down else _KEYEVENTF_KEYUP, 0)
        self._ctrl_down = down

    def button(self, button: str, down: bool) -> None:
        flag = _FLAGS[(button, down)]  # KeyError bila tombol tidak dikenal (bug pemanggil)
        _user32.mouse_event(flag, 0, 0, 0, 0)
        if down:
            self._held.add(button)
        else:
            self._held.discard(button)

    def scroll(self, notches: float) -> None:
        delta = int(round(notches * _WHEEL_DELTA))  # roda resolusi-tinggi: delta < 120 diperbolehkan
        if delta:
            _user32.mouse_event(_WHEEL, 0, 0, delta & 0xFFFFFFFF, 0)

    def close(self) -> None:
        for b in list(self._held):
            self.button(b, False)
        if self._ctrl_down:
            self.ctrl(False)
