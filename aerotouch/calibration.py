"""Kalibrasi per pengguna (FR-10), sepenuhnya on-device.

Wizard merekam ~25 sampel tiap gestur (telapak terbuka, kepalan, pinch telunjuk, pinch jari
tengah), lalu MENURUNKAN ambang klasifikasi dari ukuran tangan dan kebiasaan pengguna:
`ext_ratio`, `pinch_on`, `pinch_off`. Hasilnya disimpan sebagai profil JSON lokal yang
dimuat otomatis saat AeroTouch berjalan (atau lewat --config). Tanpa ML dan tanpa unggahan data:
classifier tetap heuristik, hanya ambangnya yang disesuaikan.
"""
from __future__ import annotations

import json
import logging
import os
import queue
import sys
import threading
import time
from pathlib import Path
from typing import Optional

import numpy as np

from .config import Config

log = logging.getLogger(__name__)

SAMPLES_PER_GESTURE = 25
MIN_SAMPLES = 15
STEPS = [
    ("open_palm", "Buka telapak, semua jari lurus"),
    ("fist", "Kepalkan tangan"),
    ("pinch", "Pinch: ibu jari + TELUNJUK"),
    ("pinch_middle", "Pinch: ibu jari + JARI TENGAH"),
]


# ---------------- profil ----------------
def default_profile_path() -> Path:
    if sys.platform == "win32":
        base = Path(os.environ.get("APPDATA") or Path.home() / "AppData" / "Roaming")
        return base / "AeroTouch" / "profile.json"
    return Path.home() / ".config" / "aerotouch" / "profile.json"


def load_profile(path: Optional[Path] = None) -> dict:
    path = Path(path) if path else default_profile_path()
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}


def save_profile(overrides: dict, path: Optional[Path] = None, merge: bool = True) -> Path:
    """Simpan override konfigurasi. merge=True mempertahankan kunci lain yang sudah ada."""
    path = Path(path) if path else default_profile_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    data = load_profile(path) if merge else {}
    data.update(overrides)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    return path


# ---------------- penurunan ambang (murni, diuji tanpa kamera) ----------------
def _pct(values: list[float], q: float) -> float:
    return float(np.percentile(values, q))


def derive_thresholds(samples: dict[str, list[dict]], min_samples: int = MIN_SAMPLES) -> tuple[dict, list[str]]:
    """samples: gestur -> daftar `GestureEvent.metadata`. Mengembalikan (override config, catatan)."""
    out: dict = {}
    notes: list[str] = []
    open_s, fist_s = samples.get("open_palm", []), samples.get("fist", [])
    pinch_s, pm_s = samples.get("pinch", []), samples.get("pinch_middle", [])

    if len(open_s) >= min_samples and len(fist_s) >= min_samples:
        open_min = _pct([min(s["finger_ratios"].values()) for s in open_s], 10)
        fist_max = _pct([max(s["finger_ratios"].values()) for s in fist_s], 90)
        if open_min - fist_max >= 0.2:
            out["ext_ratio"] = round((open_min + fist_max) / 2.0, 3)
            notes.append(f"ext_ratio = {out['ext_ratio']} (telapak min {open_min:.2f}, kepalan maks {fist_max:.2f})")
        else:
            notes.append(f"ext_ratio dipertahankan: telapak ({open_min:.2f}) dan kepalan ({fist_max:.2f}) "
                         "terlalu mirip; ulangi dengan jari benar-benar lurus/menekuk")
    else:
        notes.append("ext_ratio dipertahankan: sampel telapak/kepalan kurang")

    pinch_vals = [s["pinch_ratio"] for s in pinch_s] + [s["pinch_mid_ratio"] for s in pm_s]
    if len(pinch_s) >= min_samples and len(pm_s) >= min_samples and len(open_s) >= min_samples:
        hi = _pct(pinch_vals, 90)
        lo = _pct([min(s["pinch_ratio"], s["pinch_mid_ratio"]) for s in open_s], 10)
        gap = lo - hi
        if hi >= 0.45:
            notes.append(f"pinch_on/off dipertahankan: jari saat 'pinch' masih berjarak {hi:.2f} "
                         "(bukan pinch); rapatkan ujung ibu jari dan jari lalu ulangi")
        elif gap >= 0.1:
            on = min(hi + 0.15 * gap, 0.45)
            off = min(max(hi + 0.35 * gap, on + 0.05), 0.60)
            out["pinch_on"], out["pinch_off"] = round(on, 3), round(off, 3)
            notes.append(f"pinch_on/off = {out['pinch_on']}/{out['pinch_off']} "
                         f"(pinch maks {hi:.2f}, telapak min {lo:.2f})")
        else:
            notes.append(f"pinch_on/off dipertahankan: jarak pinch ({hi:.2f}) terlalu dekat dengan telapak "
                         f"terbuka ({lo:.2f})")
    else:
        notes.append("pinch_on/off dipertahankan: sampel pinch/telapak kurang")
    return out, notes


# ---------------- wizard (butuh kamera) ----------------
def run_wizard(cfg: Config, profile_path: Optional[Path] = None) -> int:
    import cv2
    from .capture import CaptureThread
    from .classifier import HeuristicClassifier
    from .inference import InferenceThread

    cfg.preview = True      # wizard menampilkan frame kamera
    cfg.num_hands = 1
    stop = threading.Event()
    frame_q: queue.Queue = queue.Queue(maxsize=1)
    lm_q: queue.Queue = queue.Queue(maxsize=1)
    inf = InferenceThread(cfg, frame_q, lm_q, stop)
    cap = CaptureThread(cfg, frame_q, stop)
    clf = HeuristicClassifier(cfg)
    samples: dict[str, list[dict]] = {}
    win = "AeroTouch - kalibrasi (q/ESC = batal)"

    def show(img, lines, color=(0, 255, 0)) -> bool:
        for i, text in enumerate(lines):
            cv2.putText(img, text, (10, 28 + 24 * i), cv2.FONT_HERSHEY_SIMPLEX, 0.65, color, 2, cv2.LINE_AA)
        cv2.imshow(win, img)
        return (cv2.waitKey(1) & 0xFF) in (27, ord("q"))

    cap.start()
    inf.start()
    aborted = False
    try:
        for idx, (name, text) in enumerate(STEPS, 1):
            head = f"[{idx}/{len(STEPS)}] {text}"
            t_end = time.perf_counter() + 4.0            # hitung mundur: bersiap
            while time.perf_counter() < t_end and not stop.is_set():
                try:
                    lf = lm_q.get(timeout=0.2)
                except queue.Empty:
                    continue
                if show(lf.frame_bgr, [head, f"Siapkan pose... {t_end - time.perf_counter():.0f}"], (0, 200, 255)):
                    aborted = True
                    break
            got: list[dict] = []
            t_limit = time.perf_counter() + 20.0
            while not aborted and len(got) < SAMPLES_PER_GESTURE and time.perf_counter() < t_limit \
                    and not stop.is_set():
                try:
                    lf = lm_q.get(timeout=0.2)
                except queue.Empty:
                    continue
                if lf.hands:
                    got.append(clf.classify(lf.hands[0], lf.timestamp_ms).metadata)
                if show(lf.frame_bgr, [head, f"Tahan pose! sampel {len(got)}/{SAMPLES_PER_GESTURE}"]):
                    aborted = True
            samples[name] = got
            if aborted:
                break
    finally:
        stop.set()
        cap.join(timeout=1.0)
        inf.join(timeout=1.0)
        cv2.destroyAllWindows()

    if cap.error:
        print(f"[kalibrasi] GAGAL: {cap.error}")
        return 1
    if aborted:
        print("[kalibrasi] Dibatalkan; profil tidak diubah.")
        return 1
    overrides, notes = derive_thresholds(samples)
    for n in notes:
        print(f"[kalibrasi] {n}")
    if not overrides:
        print("[kalibrasi] Tidak ada ambang yang bisa diturunkan; profil tidak diubah.")
        return 1
    path = save_profile(overrides, profile_path)
    print(f"[kalibrasi] Profil disimpan: {path}\n[kalibrasi] Dimuat otomatis saat AeroTouch dijalankan.")
    return 0
