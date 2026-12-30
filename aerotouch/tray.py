"""Ikon system tray (FR-09): warna ikon = status, menu = freeze, pengaturan, keluar.

Opsional: butuh `pystray` dan `Pillow`; bila tidak terpasang, tray dilewati dengan peringatan.
`tray_state()` murni dan diuji tanpa GUI. Ikon berjalan di thread sendiri.
"""
from __future__ import annotations

import logging
import subprocess
import sys
import threading
from typing import Callable

from .overlay import OverlayStatus, describe

log = logging.getLogger(__name__)

GREEN, AMBER, RED, GRAY = "#55dd77", "#ffbb33", "#ff5555", "#888888"
# warna overlay -> warna tray (zoom biru tetap hijau: sedang aktif mengontrol; siaga/menunggu = abu)
_MAP = {"#55dd77": GREEN, "#55ccff": GREEN, "#ffbb33": AMBER, "#ff5555": RED}


def tray_state(st: OverlayStatus) -> tuple[str, str]:
    """-> (warna hex ikon, tooltip). Warna mengikuti `describe` agar overlay dan tray selalu sama."""
    line1, line2, color = describe(st)
    color = _MAP.get(color, GRAY)
    tip = f"AeroTouch - {line1}" + (f" ({line2})" if line2 and line2 != "-" else "")
    return color, tip[:127]  # batas tooltip Windows


def make_image(color: str, size: int = 64):
    from PIL import Image, ImageDraw  # impor lambat; opsional

    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.ellipse((4, 4, size - 4, size - 4), fill=color, outline="#202020", width=3)
    d.ellipse((size * 0.38, size * 0.38, size * 0.62, size * 0.62), fill="#202020")
    return img


class StatusTray(threading.Thread):
    def __init__(self, get_status: Callable[[], OverlayStatus], on_toggle_freeze: Callable[[], None],
                 stop: threading.Event, on_toggle_presentation: Callable[[], None] | None = None):
        super().__init__(name="tray", daemon=True)
        self._get, self._toggle, self._stop_evt = get_status, on_toggle_freeze, stop
        self._toggle_pres = on_toggle_presentation

    def run(self) -> None:
        try:
            import pystray
            make_image(GRAY)  # gagal lebih awal bila Pillow tidak ada
        except Exception as exc:
            log.warning("Tray nonaktif (pasang `pystray` dan `Pillow`): %s", exc)
            return
        try:
            def open_settings(icon, item):
                # proses terpisah: Tk tidak boleh berbagi proses dengan thread overlay
                args = [sys.executable] if getattr(sys, "frozen", False) else [sys.executable, "-m", "aerotouch"]
                subprocess.Popen(args + ["--settings"])

            menu = pystray.Menu(
                pystray.MenuItem("Freeze / lanjut", lambda icon, item: self._toggle()),
                *([pystray.MenuItem("Mode presentasi", lambda icon, item: self._toggle_pres(),
                                    checked=lambda item: self._get().presentation)]
                  if self._toggle_pres else []),
                pystray.MenuItem("Pengaturan...", open_settings),
                pystray.MenuItem("Keluar", lambda icon, item: self._stop_evt.set()),
            )
            icon = pystray.Icon("AeroTouch", make_image(GRAY), "AeroTouch", menu)
            current = {"color": None}

            def refresh() -> None:
                while not self._stop_evt.wait(0.5):
                    color, tip = tray_state(self._get())
                    if color != current["color"]:
                        icon.icon, current["color"] = make_image(color), color
                    icon.title = tip
                icon.stop()

            threading.Thread(target=refresh, name="tray-refresh", daemon=True).start()
            icon.run()
        except Exception as exc:  # tray hanya pelengkap: jangan mengganggu pipeline
            log.warning("Tray berhenti karena error: %s", exc)
