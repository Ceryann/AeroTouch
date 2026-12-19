"""Guard input fisik (FR-12): sentuhan pada mouse/keyboard asli menjeda output gestur.

Dua sumber deteksi:
  * Listener global pynput untuk klik, roda, dan tombol keyboard. Di Windows event hasil
    injeksi kita sendiri (mouse_event/keybd_event) dikenali dari flag INJECTED dan diabaikan.
  * Polling posisi kursor tiap frame (`backend.physical_cursor_moved`): selisih dari posisi
    terakhir yang kita set berarti mouse asli digeser. Gerak mouse tidak disadap lewat hook
    karena SetCursorPos kita sendiri juga memicunya.

Guard hanya menaruh permintaan ke state machine (`notify`); keputusan jeda ada di sana.
"""
from __future__ import annotations

import logging
import sys
import time
from typing import Callable

from .config import Config

log = logging.getLogger(__name__)

_WM_KEYDOWN, _WM_SYSKEYDOWN = 0x0100, 0x0104
_MOUSE_ACTIVE = {0x0201, 0x0204, 0x0207, 0x020A}  # L/R/M button down, wheel
_LLMHF_INJECTED, _LLKHF_INJECTED = 0x01, 0x10


class PhysicalInputGuard:
    def __init__(self, cfg: Config, on_input: Callable[[], None]):
        self.cfg = cfg
        self._on_input = on_input
        self._listeners: list = []
        self.last_input_t = 0.0
        self.count = 0

    def notify(self) -> None:
        self.last_input_t = time.perf_counter()
        self.count += 1
        self._on_input()

    def poll(self, backend) -> None:
        """Dipanggil dari control loop tiap frame."""
        if (self.cfg.physical_guard and backend.injects_input
                and backend.physical_cursor_moved(self.cfg.physical_move_tol_px)):
            self.notify()

    def start(self, backend) -> None:
        if not (self.cfg.physical_guard and backend.injects_input):
            return
        try:
            from pynput import keyboard, mouse
        except Exception as exc:  # pragma: no cover
            log.warning("pynput tidak tersedia, guard klik/keyboard fisik nonaktif: %s", exc)
            return
        try:
            if sys.platform == "win32":
                def mouse_filter(msg, data):
                    if msg in _MOUSE_ACTIVE and not (data.flags & _LLMHF_INJECTED):
                        self.notify()
                    return False  # jangan teruskan ke callback; cukup sebagai detektor

                def key_filter(msg, data):
                    if msg in (_WM_KEYDOWN, _WM_SYSKEYDOWN) and not (data.flags & _LLKHF_INJECTED):
                        self.notify()
                    return False

                self._listeners = [mouse.Listener(win32_event_filter=mouse_filter),
                                   keyboard.Listener(win32_event_filter=key_filter)]
            else:
                self._listeners = [
                    mouse.Listener(on_click=lambda *a: self.notify(), on_scroll=lambda *a: self.notify()),
                    keyboard.Listener(on_press=lambda *a: self.notify())]
            for lst in self._listeners:
                lst.start()
        except Exception as exc:  # pragma: no cover
            log.warning("Listener guard input fisik gagal dimulai: %s", exc)
            self._listeners = []

    def stop(self) -> None:
        for lst in self._listeners:
            try:
                lst.stop()
            except Exception:  # pragma: no cover
                pass
        self._listeners = []
