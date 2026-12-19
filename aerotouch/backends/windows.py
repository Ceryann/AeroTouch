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

_user32 = ctypes.windll.user32
_LEFTDOWN, _LEFTUP, _RIGHTDOWN, _RIGHTUP, _WHEEL = 0x0002, 0x0004, 0x0008, 0x0010, 0x0800
_WHEEL_DELTA = 120
_VK_CONTROL, _KEYEVENTF_KEYUP = 0x11, 0x0002
_FLAGS = {
    ("left", True): _LEFTDOWN, ("left", False): _LEFTUP,
    ("right", True): _RIGHTDOWN, ("right", False): _RIGHTUP,
}


class WindowsBackend(InputBackend):
    def __init__(self) -> None:
        # Tanpa ini Windows menskalakan koordinat pada layar DPI tinggi (kursor 'meleset').
        try:
            _user32.SetProcessDPIAware()
        except Exception:
            pass
        self._w = _user32.GetSystemMetrics(0)  # monitor utama saja (MVP)
        self._h = _user32.GetSystemMetrics(1)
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
        x, y = max(0, min(int(x), self._w - 1)), max(0, min(int(y), self._h - 1))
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
