"""Swipe horizontal (PRD fase 3): telapak terbuka disapukan cepat ke kiri/kanan -> tombol panah.

Hanya dipakai di mode presentasi (di mode biasa telapak terbuka menggerakkan kursor).
Aturan: perpindahan horizontal >= `swipe_min_dist` (lebar frame) dalam `swipe_window_s`,
dominan horizontal, lalu jeda `swipe_cooldown_s` supaya gerak kembali tangan tidak dihitung
sebagai swipe arah sebaliknya. Frame cermin: tangan ke kanan pengguna = x membesar = slide berikutnya.
"""
from __future__ import annotations

from collections import deque
from typing import Optional

from .config import Config
from .types import OPEN_PALM, ActionCommand, GestureEvent


class SwipeDetector:
    def __init__(self, cfg: Config):
        self.cfg = cfg
        self._hist: deque = deque()          # (t, x, y) dari frame telapak terbuka
        self._last_t = -1e9

    def reset(self) -> None:
        self._hist.clear()

    def update(self, event: Optional[GestureEvent], t: float, enabled: bool) -> list[ActionCommand]:
        cfg = self.cfg
        if not enabled or event is None:
            self._hist.clear()
            return []
        while self._hist and t - self._hist[0][0] > cfg.swipe_window_s:
            self._hist.popleft()
        if event.label != OPEN_PALM:
            return []                            # kedipan label sesaat (motion blur): tahan riwayat
        self._hist.append((t, event.metadata["palm_x"], event.metadata["palm_y"]))
        if t - self._last_t < cfg.swipe_cooldown_s or len(self._hist) < 3:
            return []
        _, x0, y0 = self._hist[0]
        _, x1, y1 = self._hist[-1]
        dx, dy = x1 - x0, y1 - y0
        if abs(dx) < cfg.swipe_min_dist:
            return []
        if abs(dy) > cfg.swipe_max_vertical_ratio * abs(dx) * cfg.aspect:  # bandingkan dalam satuan piksel
            return []
        self._last_t = t
        self._hist.clear()
        right = (dx > 0) != cfg.swipe_invert
        return [ActionCommand("key", {"name": "right" if right else "left"}, int(t * 1000))]
