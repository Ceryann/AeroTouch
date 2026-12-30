"""Overlay status kecil, always-on-top dan tembus klik (FR-09).

Menampilkan status kamera, mode/gestur saat ini, serta freeze. Memakai tkinter (bawaan Python,
tanpa dependensi baru) di thread sendiri; seluruh pemanggilan Tk terjadi di thread itu.
`describe()` murni dan diuji tanpa GUI.
"""
from __future__ import annotations

import logging
import sys
import threading
from dataclasses import dataclass
from typing import Callable

log = logging.getLogger(__name__)

_GESTURE_TEXT = {
    "open_palm": "telapak terbuka", "pinch": "pinch (klik kiri)", "pinch_middle": "pinch (klik kanan)",
    "two_finger": "dua jari", "fist": "kepalan", "shaka": "shaka", "none": "-",
}


@dataclass
class OverlayStatus:
    state: str = "IDLE"        # nilai State.value
    gesture: str = "none"      # label stabil
    camera: str = "waiting"    # waiting | ok | error
    zoom: bool = False
    guard: bool = False
    presentation: bool = False


def describe(st: OverlayStatus) -> tuple[str, str, str]:
    """-> (baris 1, baris 2, warna hex)."""
    gesture = _GESTURE_TEXT.get(st.gesture, st.gesture)
    if st.camera == "error":
        return "KAMERA ERROR", "periksa kamera / tutup aplikasi lain", "#ff5555"
    if st.camera == "waiting":
        return "Menunggu kamera...", "-", "#aaaaaa"
    if st.state == "FROZEN":
        return "FREEZE", "shaka 2 dtk / Ctrl+Alt+F untuk lanjut", "#ff5555"
    if st.guard:
        return "JEDA", "mouse/keyboard asli dipakai", "#ffbb33"
    if st.zoom:
        return "ZOOM", "jauhkan = zoom in, dekatkan = zoom out", "#55ccff"
    if st.presentation:
        if st.state in ("CURSOR_ACTIVE", "CLICK_PENDING", "DRAG_ACTIVE", "RIGHT_WAIT", "SCROLL_ACTIVE"):
            return "PRESENTASI", "swipe kiri/kanan = slide", "#55dd77"
        return "SIAGA (presentasi)", "tahan telapak terbuka, lalu swipe", "#bbbbbb"
    names = {"CURSOR_ACTIVE": "KURSOR", "CLICK_PENDING": "KLIK", "DRAG_ACTIVE": "DRAG",
             "RIGHT_WAIT": "KLIK KANAN", "SCROLL_ACTIVE": "SCROLL"}
    if st.state in names:
        return names[st.state], gesture, "#55dd77"
    return "SIAGA", "tahan telapak terbuka untuk mulai", "#bbbbbb"


class StatusOverlay(threading.Thread):
    def __init__(self, get_status: Callable[[], OverlayStatus], stop: threading.Event):
        super().__init__(name="overlay", daemon=True)
        self._get, self._stop_evt = get_status, stop

    def run(self) -> None:
        try:
            import tkinter as tk
        except Exception as exc:
            log.warning("tkinter tidak tersedia, overlay nonaktif: %s", exc)
            return
        try:
            root = tk.Tk()
            root.overrideredirect(True)
            root.attributes("-topmost", True)
            root.attributes("-alpha", 0.85)
            root.configure(bg="#202020")
            title = tk.Label(root, text="", font=("Segoe UI", 11, "bold"), bg="#202020", width=30, anchor="w")
            sub = tk.Label(root, text="", font=("Segoe UI", 9), bg="#202020", fg="#cccccc", anchor="w")
            title.pack(fill="x", padx=10, pady=(6, 0))
            sub.pack(fill="x", padx=10, pady=(0, 6))
            root.update_idletasks()
            w, h = root.winfo_reqwidth(), root.winfo_reqheight()
            root.geometry(f"{w}x{h}+{root.winfo_screenwidth() - w - 16}+16")
            self._click_through(root)

            def tick() -> None:
                if self._stop_evt.is_set():
                    root.destroy()
                    return
                line1, line2, color = describe(self._get())
                title.config(text=line1, fg=color)
                sub.config(text=line2)
                root.after(100, tick)

            root.after(0, tick)
            root.mainloop()
        except Exception as exc:  # overlay hanya pelengkap: jangan mengganggu pipeline
            log.warning("Overlay berhenti karena error: %s", exc)

    @staticmethod
    def _click_through(root) -> None:
        if sys.platform != "win32":
            return
        try:
            import ctypes
            user32 = ctypes.windll.user32
            hwnd = user32.GetParent(root.winfo_id())
            GWL_EXSTYLE = -20
            # LAYERED | TRANSPARENT (tembus klik) | NOACTIVATE | TOOLWINDOW (tidak muncul di taskbar)
            style = user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
            user32.SetWindowLongW(hwnd, GWL_EXSTYLE, style | 0x80000 | 0x20 | 0x08000000 | 0x80)
        except Exception as exc:  # pragma: no cover
            log.debug("Gagal membuat overlay tembus klik: %s", exc)
