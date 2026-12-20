"""Pemilihan monitor (murni, diuji tanpa OS).

Daftar monitor diurutkan: monitor utama = indeks 0, sisanya dari kiri ke kanan (lalu atas ke bawah).
Persegi = (kiri, atas, kanan, bawah) dalam koordinat desktop virtual; kanan/bawah eksklusif.
"""
from __future__ import annotations

import logging

log = logging.getLogger(__name__)

Rect = tuple[int, int, int, int]


def order_monitors(monitors: list[tuple[Rect, bool]]) -> list[Rect]:
    """monitors: [(rect, is_primary)] dalam urutan enumerasi OS -> daftar rect berurutan."""
    primary = [r for r, p in monitors if p]
    others = sorted((r for r, p in monitors if not p), key=lambda r: (r[0], r[1]))
    return primary + others


def select_monitor(rects: list[Rect], index: int) -> Rect:
    """Rect monitor ke-`index`; indeks di luar daftar kembali ke monitor utama (dengan peringatan)."""
    if not rects:
        raise ValueError("tidak ada monitor terdeteksi")
    if 0 <= index < len(rects):
        return rects[index]
    log.warning("Monitor %d tidak ada (terdeteksi %d); memakai monitor utama.", index, len(rects))
    return rects[0]
