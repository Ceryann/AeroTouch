"""Titik masuk:  python -m aerotouch [--dry-run] [--no-preview] [--config profil.json]"""
from __future__ import annotations

import argparse
import dataclasses
import logging
import sys

from .backends import get_backend
from .config import Config
from .pipeline import Pipeline


def main() -> None:
    ap = argparse.ArgumentParser(prog="aerotouch", description="AeroTouch: kontrol mouse dengan gestur tangan")
    ap.add_argument("--config", help="file JSON override konfigurasi")
    ap.add_argument("--dry-run", action="store_true", help="jangan menggerakkan mouse asli (sangat disarankan untuk uji pertama)")
    ap.add_argument("--no-preview", action="store_true", help="tanpa jendela debug (lebih akurat untuk ukur latensi)")
    ap.add_argument("--camera", type=int, help="indeks kamera")
    ap.add_argument("--model", help="path hand_landmarker.task")
    ap.add_argument("--monitor", type=int, help="indeks monitor (0 = utama, 1.. = lainnya dari kiri ke kanan)")
    ap.add_argument("--no-overlay", action="store_true", help="sembunyikan overlay status")
    ap.add_argument("--presentation", action="store_true", help="mulai di mode presentasi (swipe = slide)")
    ap.add_argument("--no-tray", action="store_true", help="tanpa ikon system tray")
    ap.add_argument("--no-profile", action="store_true", help="abaikan profil pengguna (kalibrasi/pengaturan)")
    ap.add_argument("--calibrate", action="store_true", help="wizard kalibrasi gestur (menyimpan profil lokal)")
    ap.add_argument("--settings", action="store_true", help="buka jendela pengaturan lalu keluar")
    ap.add_argument("--selfcheck", action="store_true", help="verifikasi dependensi + model (tanpa kamera) lalu keluar")
    ap.add_argument("--print-config", action="store_true", help="cetak konfigurasi efektif lalu keluar")
    ap.add_argument("--log-level", default="INFO")
    args = ap.parse_args()

    logging.basicConfig(level=args.log_level.upper(), format="%(asctime)s %(levelname)s %(name)s: %(message)s")

    from .calibration import default_profile_path
    profile = default_profile_path()
    if args.config:
        cfg = Config.from_json(args.config)
    elif profile.is_file() and not args.no_profile:
        cfg = Config.from_json(str(profile))
        logging.getLogger("aerotouch").info("Profil pengguna dimuat: %s", profile)
    else:
        cfg = Config()
    if args.settings:
        from .settings import open_settings
        sys.exit(open_settings(profile))
    if args.no_overlay:
        cfg.overlay = False
    if args.presentation:
        cfg.presentation = True
    if args.no_tray:
        cfg.tray = False
    if args.dry_run:
        cfg.backend = "dry-run"
    if args.no_preview:
        cfg.preview = False
    if args.monitor is not None:
        cfg.monitor = args.monitor
        cfg.validate()
    if args.camera is not None:
        cfg.camera_index = args.camera
    if args.model:
        cfg.model_path = args.model
    if args.calibrate:
        from .calibration import run_wizard
        sys.exit(run_wizard(cfg))
    if args.selfcheck:
        from .selfcheck import run
        sys.exit(run(cfg))
    if args.print_config:
        for k, v in dataclasses.asdict(cfg).items():
            print(f"{k} = {v}")
        return

    Pipeline(cfg, get_backend(cfg.backend, cfg.monitor)).run()


if __name__ == "__main__":
    main()
