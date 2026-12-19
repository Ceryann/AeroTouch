"""Zoom dengan pinch dua tangan (FR-07): jarak kedua titik pinch berubah -> Ctrl + scroll.

Aturan:
  * Hanya aktif di dalam mode kursor (`enabled` dari state machine).
  * Kedua tangan harus berlabel PINCH selama `zoom_confirm_frames` frame berturut-turut.
  * Menjauh = zoom in (notch positif), mendekat = zoom out. `zoom_invert` membalik.
  * Jarak dihaluskan, perubahan kecil (deadzone) diabaikan, dan hasilnya diakumulasi menjadi
    notch bulat (Ctrl + roda dengan delta pecahan tidak andal di semua aplikasi).
"""
from __future__ import annotations

import math
from typing import Optional

from .config import Config
from .types import PINCH, ActionCommand, GestureEvent


class ZoomGesture:
    def __init__(self, cfg: Config):
        self.cfg = cfg
        self.reset()

    def reset(self) -> None:
        self._active = False
        self._cand_n = 0
        self._lost_n = 0
        self._ds: Optional[float] = None    # jarak terhaluskan
        self._base: Optional[float] = None  # jarak acuan terakhir yang sudah diperhitungkan
        self._acc = 0.0

    @property
    def active(self) -> bool:
        return self._active

    def _distance(self, a: GestureEvent, b: GestureEvent) -> float:
        dx = (a.metadata["pinch_x"] - b.metadata["pinch_x"]) * self.cfg.aspect
        dy = a.metadata["pinch_y"] - b.metadata["pinch_y"]
        return math.hypot(dx, dy)

    def update(self, events: list[GestureEvent], t: float, enabled: bool) -> list[ActionCommand]:
        cfg = self.cfg
        if not enabled or not cfg.zoom_available:
            self.reset()
            return []
        both = len(events) >= 2 and all(e.label == PINCH for e in events[:2])
        if both:
            self._cand_n, self._lost_n = self._cand_n + 1, 0
        else:
            self._cand_n, self._lost_n = 0, self._lost_n + 1

        if not self._active:
            if self._cand_n < cfg.zoom_confirm_frames:
                return []
            self._active = True
            self._ds = self._base = None
            self._acc = 0.0
        elif self._lost_n >= cfg.zoom_release_frames:
            self.reset()
            return []
        if not both:
            return []  # gangguan sesaat: tahan tanpa output

        d = self._distance(events[0], events[1])
        a = min(max(cfg.zoom_smooth, 0.01), 1.0)
        self._ds = d if self._ds is None else a * d + (1.0 - a) * self._ds
        if self._base is None:
            self._base = self._ds
            return []
        delta = self._ds - self._base
        if abs(delta) < cfg.zoom_deadzone:
            return []
        self._base = self._ds
        self._acc += delta * cfg.zoom_gain * (-1.0 if cfg.zoom_invert else 1.0)
        n = int(self._acc)  # ke arah nol
        if n == 0:
            return []
        self._acc -= n
        n = max(-cfg.zoom_max_notches, min(cfg.zoom_max_notches, n))
        return [ActionCommand("zoom", {"notches": float(n)}, int(t * 1000))]
