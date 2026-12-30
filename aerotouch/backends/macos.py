"""Backend macOS (Quartz / CoreGraphics), butuh `pyobjc-framework-Quartz`.

BELUM DIVERIFIKASI di Mac sungguhan: logikanya diuji dengan modul Quartz tiruan. Izin yang dibutuhkan
(Pengaturan Sistem > Privasi & Keamanan): Aksesibilitas (menyuntik event) dan Kamera.

Catatan perilaku:
  * Gerak kursor diposting sebagai event mouse-moved (atau left-mouse-dragged saat tombol kiri
    tertahan) agar aplikasi menerima event drag; CGWarpMouseCursorPosition tidak memicunya.
  * Double-click di macOS perlu `clickState`; dihitung di sini dari dua klik cepat di titik yang sama.
  * Zoom memakai scroll dengan modifier Command (kebiasaan zoom di browser macOS); ganti `ZOOM_FLAG`
    ke "control" bila yang dimaksud zoom layar aksesibilitas.
  * Scroll dikirim dalam satuan piksel supaya delta pecahan tetap halus (`PIXELS_PER_NOTCH`).
"""
from __future__ import annotations

import time

from . import InputBackend

PIXELS_PER_NOTCH = 30
DOUBLE_CLICK_S = 0.4
DOUBLE_CLICK_PX = 6
ZOOM_FLAG = "command"  # "command" | "control"


class MacOSBackend(InputBackend):
    def __init__(self) -> None:
        import Quartz as Q  # impor lambat: modul lain bisa diuji tanpa pyobjc

        self._q = Q
        b = Q.CGDisplayBounds(Q.CGMainDisplayID())
        self._ox, self._oy = int(b.origin.x), int(b.origin.y)
        self._w, self._h = int(b.size.width), int(b.size.height)
        self._pos = (self._ox, self._oy)
        self._last_set: tuple[float, float] | None = None
        self._held: set[str] = set()
        self._last_down: dict[str, tuple[float, tuple[float, float], int]] = {}

    def screen_size(self) -> tuple[int, int]:
        return self._w, self._h

    def _post(self, ev) -> None:
        self._q.CGEventPost(self._q.kCGHIDEventTap, ev)

    def move(self, x: int, y: int) -> None:
        Q = self._q
        x = self._ox + max(0, min(int(x), self._w - 1))
        y = self._oy + max(0, min(int(y), self._h - 1))
        self._pos = (x, y)
        if "left" in self._held:
            etype, btn = Q.kCGEventLeftMouseDragged, Q.kCGMouseButtonLeft
        elif "right" in self._held:
            etype, btn = Q.kCGEventRightMouseDragged, Q.kCGMouseButtonRight
        else:
            etype, btn = Q.kCGEventMouseMoved, Q.kCGMouseButtonLeft
        self._post(Q.CGEventCreateMouseEvent(None, etype, (x, y), btn))
        self._last_set = (x, y)

    def physical_cursor_moved(self, tol: int) -> bool:
        if self._last_set is None:
            return False
        loc = self._q.CGEventGetLocation(self._q.CGEventCreate(None))
        if abs(loc.x - self._last_set[0]) > tol or abs(loc.y - self._last_set[1]) > tol:
            self._last_set = (loc.x, loc.y)
            return True
        return False

    def _click_count(self, button: str) -> int:
        now = time.monotonic()
        prev = self._last_down.get(button)
        count = 1
        if prev:
            t0, p0, n0 = prev
            if now - t0 <= DOUBLE_CLICK_S and abs(p0[0] - self._pos[0]) <= DOUBLE_CLICK_PX \
                    and abs(p0[1] - self._pos[1]) <= DOUBLE_CLICK_PX:
                count = n0 + 1
        self._last_down[button] = (now, self._pos, count)
        return count

    def button(self, button: str, down: bool) -> None:
        Q = self._q
        types = {("left", True): Q.kCGEventLeftMouseDown, ("left", False): Q.kCGEventLeftMouseUp,
                 ("right", True): Q.kCGEventRightMouseDown, ("right", False): Q.kCGEventRightMouseUp}
        btn = Q.kCGMouseButtonLeft if button == "left" else Q.kCGMouseButtonRight
        ev = Q.CGEventCreateMouseEvent(None, types[(button, down)], self._pos, btn)  # KeyError = bug pemanggil
        count = self._click_count(button) if down else self._last_down.get(button, (0, (0, 0), 1))[2]
        Q.CGEventSetIntegerValueField(ev, Q.kCGMouseEventClickState, count)
        self._post(ev)
        if down:
            self._held.add(button)
        else:
            self._held.discard(button)

    def _scroll_event(self, notches: float, flags: int | None = None) -> None:
        Q = self._q
        delta = int(round(notches * PIXELS_PER_NOTCH))
        if not delta:
            return
        ev = Q.CGEventCreateScrollWheelEvent(None, Q.kCGScrollEventUnitPixel, 1, delta)
        if flags:
            Q.CGEventSetFlags(ev, flags)
        self._post(ev)

    def scroll(self, notches: float) -> None:
        self._scroll_event(notches)

    _KEYCODES = {"left": 123, "right": 124, "down": 125, "up": 126, "pageup": 116, "pagedown": 121,
                 "home": 115, "end": 119, "esc": 53}

    def tap_key(self, name: str) -> None:
        code = self._KEYCODES[name]  # KeyError bila nama tidak dikenal (bug pemanggil)
        for down in (True, False):
            self._post(self._q.CGEventCreateKeyboardEvent(None, code, down))

    def ctrl(self, down: bool) -> None:
        """Tidak dipakai: modifier zoom dipasang langsung pada event scroll (lihat zoom)."""

    def zoom(self, notches: float) -> None:
        Q = self._q
        flag = Q.kCGEventFlagMaskControl if ZOOM_FLAG == "control" else Q.kCGEventFlagMaskCommand
        self._scroll_event(notches, flag)

    def close(self) -> None:
        for b in list(self._held):
            self.button(b, False)
