"""Konfigurasi. Semua ambang batas di sini perlu di-tuning dengan kamera/tangan nyata."""
from __future__ import annotations

import json
import sys
from dataclasses import dataclass, fields
from pathlib import Path

from .types import PINCH, PINCH_MIDDLE, TWO_FINGER

# Gestur yang boleh dimatikan pengguna (FR-11). open_palm/fist/shaka sengaja tidak boleh:
# ketiganya jalur masuk, keluar, dan pengaman.
DISABLEABLE_GESTURES = (PINCH, PINCH_MIDDLE, TWO_FINGER, "zoom")


def _resource_root() -> Path:
    """Folder proyek saat dev; sys._MEIPASS saat dibundel PyInstaller (model ikut di sana)."""
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        return Path(sys._MEIPASS)
    return Path(__file__).resolve().parent.parent


_ROOT = _resource_root()


@dataclass
class Config:
    # --- capture ---
    camera_index: int = 0
    width: int = 640
    height: int = 480
    fps: int = 30
    fourcc: str = "MJPG"  # MJPG umumnya memberi 30 fps stabil di 640x480 pada webcam USB

    # --- inference ---
    model_path: str = str(_ROOT / "models" / "hand_landmarker.task")
    num_hands: int = 2  # 2 = zoom dua tangan aktif; 1 = hemat CPU (zoom tidak bisa)
    min_hand_detection_confidence: float = 0.6
    min_hand_presence_confidence: float = 0.5
    min_tracking_confidence: float = 0.5

    # --- klasifikasi (rasio dinormalisasi terhadap ukuran tangan) ---
    ext_ratio: float = 1.4            # jari "terulur" jika jarak ujung-pergelangan / pangkal-pergelangan > ini
    thumb_ratio: float = 1.05
    pinch_on: float = 0.28            # jarak ujung ibu jari-telunjuk / ukuran tangan: masuk pinch
    pinch_off: float = 0.42           # keluar pinch (hysteresis)
    pinch_index_min_ratio: float = 1.0  # telunjuk tidak boleh tertekuk penuh (membedakan pinch dari kepalan)
    pinch_middle_min_ratio: float = 0.9  # idem untuk jari tengah (pinch klik kanan)
    min_confidence: float = 0.8

    # --- mode kursor (masuk / keluar) ---
    engage_hold_s: float = 0.5        # telapak terbuka ditahan selama ini -> masuk mode kursor
    exit_hold_s: float = 0.5          # kepalan ditahan selama ini -> keluar mode kursor
    mode_lost_s: float = 1.0          # tangan hilang selama ini -> keluar mode kursor

    # --- state machine ---
    confirm_frames: int = 3           # frame berturut-turut sebelum label dianggap stabil
    pinch_confirm_frames: int = 2     # lebih sedikit untuk pinch (menjaga latensi)
    lost_grace_s: float = 0.2         # toleransi tangan hilang sesaat (tombol yang tertekan dilepas setelah ini)
    click_debounce_s: float = 0.15    # jeda minimum setelah klik kanan sebelum gestur berikutnya
    post_click_lock_s: float = 0.4    # kursor dikunci setelah klik agar double-click tidak meleset
    drag_hold_s: float = 0.35         # pinch ditahan selama ini -> kursor ikut bergerak (drag)
    freeze_hold_s: float = 2.0
    scroll_deadzone: float = 0.04     # offset vertikal (tinggi frame) dari titik awal yang diabaikan
    scroll_gain: float = 120.0        # notch/detik per satuan offset di luar deadzone
    scroll_max_rate: float = 30.0     # notch/detik maksimum
    scroll_invert: bool = False

    # --- zoom (pinch dua tangan -> Ctrl + scroll) ---
    zoom_enabled: bool = True
    zoom_confirm_frames: int = 3      # kedua tangan pinch selama ini -> zoom aktif
    zoom_release_frames: int = 3      # salah satu tangan lepas selama ini -> zoom berhenti
    zoom_smooth: float = 0.5          # 0..1; makin kecil makin halus (dan makin lambat)
    zoom_deadzone: float = 0.004      # perubahan jarak (tinggi frame) yang diabaikan
    zoom_gain: float = 25.0           # notch per satuan jarak (tinggi frame)
    zoom_max_notches: int = 3         # batas notch per frame
    zoom_invert: bool = False

    # --- mode presentasi + swipe horizontal ---
    presentation: bool = False        # mulai langsung di mode presentasi
    swipe_min_dist: float = 0.22      # perpindahan horizontal minimum (lebar frame)
    swipe_window_s: float = 0.4       # harus tercapai dalam jendela waktu ini
    swipe_max_vertical_ratio: float = 0.6   # gerak vertikal maksimum relatif terhadap horizontal
    swipe_cooldown_s: float = 0.8     # jeda setelah satu swipe (abaikan gerak kembali tangan)
    swipe_invert: bool = False        # True = swipe kanan -> slide sebelumnya
    hotkey_presentation: str = "<ctrl>+<alt>+p"

    # --- guard input fisik (FR-12) ---
    physical_guard: bool = True
    physical_guard_s: float = 0.4     # jeda output gestur setelah mouse/keyboard asli dipakai
    physical_move_tol_px: int = 4     # selisih posisi kursor yang dianggap digeser mouse asli

    # --- konfigurasi pengguna (FR-11) ---
    disabled_gestures: tuple = ()     # subset dari DISABLEABLE_GESTURES
    cursor_sensitivity: float = 1.0   # >1 = region aktif mengecil (tangan bergerak lebih sedikit)
    overlay: bool = True              # overlay status always-on-top
    tray: bool = True                 # ikon system tray (butuh pystray + Pillow; dilewati bila tidak ada)

    # --- kursor ---
    active_region: tuple = (0.2, 0.15, 0.8, 0.75)  # (x0, y0, x1, y1) frame -> seluruh layar
    one_euro_min_cutoff: float = 1.0
    one_euro_beta: float = 0.02       # dipakai pada koordinat PIKSEL layar (bukan ternormalisasi)
    one_euro_d_cutoff: float = 1.0
    filter_gap_reset_s: float = 0.25

    # --- runtime ---
    backend: str = "auto"             # auto | windows | macos | dry-run
    monitor: int = 0                  # 0 = monitor utama; 1, 2, ... = monitor lain dari kiri ke kanan
    preview: bool = True
    hotkey_freeze: str = "<ctrl>+<alt>+f"
    hotkey_quit: str = "<ctrl>+<alt>+q"

    @property
    def aspect(self) -> float:
        return self.width / self.height

    @property
    def zoom_available(self) -> bool:
        return self.zoom_enabled and "zoom" not in self.disabled_gestures and self.num_hands >= 2

    @property
    def effective_region(self) -> tuple:
        """active_region dikecilkan di sekitar pusatnya sebesar cursor_sensitivity."""
        x0, y0, x1, y1 = self.active_region
        s = max(self.cursor_sensitivity, 0.1)
        if s == 1.0:
            return (x0, y0, x1, y1)
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        hw, hh = (x1 - x0) / 2 / s, (y1 - y0) / 2 / s
        return (cx - hw, cy - hh, cx + hw, cy + hh)

    def validate(self) -> None:
        bad = set(self.disabled_gestures) - set(DISABLEABLE_GESTURES)
        if bad:
            raise ValueError(f"Gestur tidak boleh dimatikan/tidak dikenal: {sorted(bad)}; "
                             f"yang boleh: {list(DISABLEABLE_GESTURES)}")
        if not 0.2 <= self.cursor_sensitivity <= 5.0:
            raise ValueError("cursor_sensitivity harus di antara 0.2 dan 5.0")
        if self.monitor < 0:
            raise ValueError("monitor tidak boleh negatif")
        if self.physical_guard_s < 0:
            raise ValueError("physical_guard_s tidak boleh negatif")

    @classmethod
    def from_json(cls, path: str) -> "Config":
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        unknown = set(data) - {f.name for f in fields(cls)}
        if unknown:
            raise ValueError(f"Kunci konfigurasi tidak dikenal: {sorted(unknown)}")
        for key in ("active_region", "disabled_gestures"):
            if key in data:
                data[key] = tuple(data[key])
        cfg = cls(**data)
        cfg.validate()
        return cfg
