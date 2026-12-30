"""Pengaturan pengguna (FR-11): menonaktifkan gestur, sensitivitas kursor, kecepatan scroll/zoom.

Bagian murni (`build_overrides`, `values_from_config`) diuji tanpa GUI; `open_settings` membuka
jendela tkinter sederhana dan menyimpan ke profil JSON yang sama dengan hasil kalibrasi.
"""
from __future__ import annotations

from pathlib import Path
from typing import Optional

from .calibration import default_profile_path, load_profile, save_profile
from .config import DISABLEABLE_GESTURES, Config

# (kunci config, label, minimum, maksimum)
SLIDERS = [
    ("cursor_sensitivity", "Sensitivitas kursor (tinggi = tangan bergerak lebih sedikit)", 0.5, 2.5),
    ("one_euro_min_cutoff", "Responsivitas kursor (rendah = lebih halus)", 0.2, 3.0),
    ("scroll_gain", "Kecepatan scroll", 40.0, 300.0),
    ("zoom_gain", "Kecepatan zoom", 10.0, 60.0),
    ("physical_guard_s", "Jeda saat mouse/keyboard asli dipakai (detik)", 0.3, 0.5),
]
BOOLS = [
    ("scroll_invert", "Balik arah scroll"),
    ("zoom_invert", "Balik arah zoom"),
    ("swipe_invert", "Balik arah swipe (mode presentasi)"),
    ("overlay", "Tampilkan overlay status"),
    ("tray", "Tampilkan ikon system tray"),
    ("physical_guard", "Jeda gestur saat mouse/keyboard asli dipakai"),
]
GESTURE_LABELS = {
    "pinch": "Klik kiri / drag (pinch telunjuk)",
    "pinch_middle": "Klik kanan (pinch jari tengah)",
    "two_finger": "Scroll (dua jari)",
    "zoom": "Zoom (pinch dua tangan)",
}


def values_from_config(cfg: Config) -> dict:
    vals = {k: getattr(cfg, k) for k, *_ in SLIDERS}
    vals.update({k: getattr(cfg, k) for k, _ in BOOLS})
    vals["gestures"] = {g: g not in cfg.disabled_gestures for g in DISABLEABLE_GESTURES}
    return vals


def build_overrides(values: dict) -> dict:
    """Nilai dari UI -> override config yang sudah divalidasi dan dibatasi ke rentang aman."""
    out: dict = {}
    for key, _label, lo, hi in SLIDERS:
        if key in values:
            out[key] = round(min(max(float(values[key]), lo), hi), 3)
    for key, _label in BOOLS:
        if key in values:
            out[key] = bool(values[key])
    if "gestures" in values:
        out["disabled_gestures"] = [g for g in DISABLEABLE_GESTURES if not values["gestures"].get(g, True)]
    return out


def open_settings(path: Optional[Path] = None) -> int:
    import tkinter as tk
    from tkinter import ttk

    path = Path(path) if path else default_profile_path()
    cfg = Config.from_json(str(path)) if path.is_file() else Config()
    vals = values_from_config(cfg)

    root = tk.Tk()
    root.title("AeroTouch - Pengaturan")
    frm = ttk.Frame(root, padding=12)
    frm.pack(fill="both", expand=True)

    scale_vars: dict[str, tk.DoubleVar] = {}
    for key, label, lo, hi in SLIDERS:
        ttk.Label(frm, text=label).pack(anchor="w", pady=(8, 0))
        v = tk.DoubleVar(value=vals[key])
        scale_vars[key] = v
        ttk.Scale(frm, from_=lo, to=hi, variable=v, length=360).pack(anchor="w")
    bool_vars = {}
    ttk.Separator(frm).pack(fill="x", pady=8)
    for key, label in BOOLS:
        bool_vars[key] = tk.BooleanVar(value=vals[key])
        ttk.Checkbutton(frm, text=label, variable=bool_vars[key]).pack(anchor="w")
    ttk.Separator(frm).pack(fill="x", pady=8)
    ttk.Label(frm, text="Gestur aktif").pack(anchor="w")
    gest_vars = {}
    for g in DISABLEABLE_GESTURES:
        gest_vars[g] = tk.BooleanVar(value=vals["gestures"][g])
        ttk.Checkbutton(frm, text=GESTURE_LABELS[g], variable=gest_vars[g]).pack(anchor="w")
    status = tk.StringVar(value=f"Profil: {path}")

    def save() -> None:
        values = {k: v.get() for k, v in scale_vars.items()}
        values.update({k: v.get() for k, v in bool_vars.items()})
        values["gestures"] = {g: v.get() for g, v in gest_vars.items()}
        save_profile(build_overrides(values), path)
        status.set("Tersimpan. Berlaku saat AeroTouch dijalankan ulang.")

    ttk.Button(frm, text="Simpan", command=save).pack(anchor="e", pady=(10, 0))
    ttk.Label(frm, textvariable=status, foreground="#555555").pack(anchor="w", pady=(6, 0))
    root.mainloop()
    return 0
