# Peta Repo

Dibuat otomatis dari commit `2f9f04e` (47 file utama, 13 file tes, 117 relasi). Untuk detail implementasi, baca file dan rentang baris yang disebut di sini.

## Cuplikan README
<div align="center">

# 🖐️ AeroTouch

**Kendalikan mouse laptop Windows dengan gestur tangan di depan webcam.**
Tanpa sensor khusus, tanpa cloud, tanpa kirim satu frame pun keluar dari laptopmu.

![Python](https://img.shields.io/badge/Python-3.10%E2%80%933.12-3776AB?logo=python&logoColor=white)
![Platform](https://img.shields.io/badge/Windows-10%20%7C%2011-0078D6?logo=windows&logoColor=white)
![MediaPipe](https://img.shields.io/badge/MediaPipe-HandLandmarker-00A67E)
![Privasi](https://img.shields.io/badge/pemrosesan-100%25%20lokal-success)

</div>

---

## Ringkasan

AeroTouch membaca tangan lewat webcam, mengenali gestur, lalu menyuntikkan event mouse ke Windows secara langsung. Ia bukan pengganti mouse, melainkan **jalur input alternatif** untuk saat kontak fisik tidak praktis: presentasi sambil berdiri, menonton atau membaca saat tangan sibuk, atau pengguna dengan keterbatasan gerak tangan.

Empat hal yang jadi fokus rekayasa, karena di sinilah sistem gestur biasanya gagal:

| Masalah umum | Cara AeroTouch menanganinya |
|---|---|
| **Latensi** | Pipeline 3 thread dengan buffer satu frame: frame lama dibuang, yang diproses selalu yang terbaru |
| **Kurso

## File inti (paling banyak dipakai)
- aerotouch/config.py: dipakai 14 file utama (+10 tes)
- aerotouch/types.py: dipakai 8 file utama (+10 tes)
- aerotouch/backends/__init__.py: dipakai 5 file utama (+6 tes)
- aerotouch/capture.py: dipakai 3 file utama
- aerotouch/classifier.py: dipakai 2 file utama (+3 tes)
- aerotouch/overlay.py: dipakai 2 file utama (+3 tes)
- aerotouch/calibration.py: dipakai 2 file utama (+2 tes)
- aerotouch/inference.py: dipakai 2 file utama
- aerotouch/queues.py: dipakai 2 file utama
- aerotouch/pipeline.py: dipakai 1 file utama (+5 tes)

## Entrypoint CLI (`__main__`)
- aerotouch/__main__.py
- run_aerotouch.py
- scripts/download_model.py
- tests/test_backends_tray.py
- tests/test_calibration.py
- tests/test_classifier.py
- tests/test_config.py
- tests/test_guard.py
- tests/test_one_euro.py
- tests/test_pipeline_smoke.py
- tests/test_settings_overlay.py
- tests/test_state_machine.py
- tests/test_swipe_presentation.py
- tests/test_zoom.py

## Siklus ketergantungan (perlu perhatian)
- aerotouch/backends/__init__.py -> aerotouch/backends/macos.py -> aerotouch/backends/__init__.py
- aerotouch/backends/__init__.py -> aerotouch/backends/windows.py -> aerotouch/backends/__init__.py

## Daftar file utama (baris)
- .gitattributes (1)
- .github/workflows/build-windows.yml (122)
- .github/workflows/ringkasan.yml (431)
- .gitignore (9)
- README.md (348)
- _env.bat (7)
- aerotouch/__init__.py (1) — AeroTouch - kontrol mouse dengan gestur tangan lewat webcam.
- aerotouch/__main__.py (79) — Titik masuk: python -m aerotouch [--dry-run] [--no-preview] [--config profil.json]
- aerotouch/backends/__init__.py (93) — Abstraksi injeksi input OS (PRD §10.7). Port macOS = implementasi InputBackend baru.
- aerotouch/backends/macos.py (125) — Backend macOS (Quartz / CoreGraphics), butuh `pyobjc-framework-Quartz`.
- aerotouch/backends/monitors.py (29) — Pemilihan monitor (murni, diuji tanpa OS).
- aerotouch/backends/windows.py (125) — Backend Windows murni ctypes (tanpa pynput untuk output -> latensi rendah, dependensi sedikit).
- aerotouch/calibration.py (180) — Kalibrasi per pengguna (FR-10), sepenuhnya on-device.
- aerotouch/capture.py (64) — Thread 1: capture kamera. Frame di-flip (cermin) dan ditaruh di buffer tunggal.
- aerotouch/classifier.py (118) — Klasifikasi gestur statis berbasis heuristik geometri landmark (tanpa ML).
- aerotouch/config.py (155) — Konfigurasi. Semua ambang batas di sini perlu di-tuning dengan kamera/tangan nyata.
- aerotouch/cursor_mapper.py (29) — Peta koordinat tangan (ternormalisasi) -> piksel layar, lalu One Euro Filter di ruang piksel.
- aerotouch/debug_view.py (42) — Jendela preview debug: skeleton tangan, region aktif, label & rasio untuk tuning.
- aerotouch/guard.py (85) — Guard input fisik (FR-12): sentuhan pada mouse/keyboard asli menjeda output gestur.
- aerotouch/inference.py (89) — Thread 2: MediaPipe HandLandmarker (LIVE_STREAM + detect_async).
- aerotouch/metrics.py (35) — Agregasi latensi p50/p95/p99 per N frame (PRD §10.10).
- aerotouch/one_euro.py (37) — One Euro Filter (Casiez et al., 2012). Waktu dalam detik.
- aerotouch/overlay.py (110) — Overlay status kecil, always-on-top dan tembus klik (FR-09).
- aerotouch/pipeline.py (207) — Wiring tiga thread (PRD §9.2): capture -> inference -> control loop (thread utama).
- aerotouch/queues.py (19) — Antrean 'latest wins' (PRD §9.2: buffer tunggal, frame lama dibuang).
- aerotouch/selfcheck.py (84) — Verifikasi tanpa kamera: impor dependensi, muat model, deteksi pada gambar kosong.
- aerotouch/settings.py (101) — Pengaturan pengguna (FR-11): menonaktifkan gestur, sensitivitas kursor, kecepatan scroll/zoom.
- aerotouch/state_machine.py (292) — State machine gestur -> perintah abstrak (ActionCommand).
- aerotouch/swipe.py (48) — Swipe horizontal (PRD fase 3): telapak terbuka disapukan cepat ke kiri/kanan -> tombol panah.
- aerotouch/tray.py (83) — Ikon system tray (FR-09): warna ikon = status, menu = freeze, pengaturan, keluar.
- aerotouch/types.py (49) — Kontrak antarmuka inti (PRD §15) + field tambahan untuk latensi/debug.
- aerotouch/zoom.py (80) — Zoom dengan pinch dua tangan (FR-07): jarak kedua titik pinch berubah -> Ctrl + scroll.
- cek-instalasi.bat (6)
- jalankan-dryrun.bat (7)
- jalankan.bat (7)
- kalibrasi.bat (7)
- packaging/AeroTouch-DryRun.bat (6)
- packaging/AeroTouch-Kalibrasi.bat (6)
- packaging/AeroTouch-Pengaturan.bat (3)
- packaging/AeroTouch.bat (5)
- packaging/BACA-DULU.txt (41)
- packaging/Cek-Instalasi.bat (5)
- pengaturan.bat (4)
- requirements.txt (7)
- run_aerotouch.py (5) — Titik masuk untuk PyInstaller (setara `python -m aerotouch`).
- scripts/download_model.py (17) — Unduh hand_landmarker.task ke models/ (sekali saja; setelah itu 100% offline).
- setup.bat (62)

## Relasi antarfile utama
- aerotouch/__main__.py -> aerotouch/backends/__init__.py, aerotouch/calibration.py, aerotouch/config.py, aerotouch/pipeline.py, aerotouch/selfcheck.py, aerotouch/settings.py
- aerotouch/backends/__init__.py -> aerotouch/backends/macos.py, aerotouch/backends/windows.py
- aerotouch/backends/macos.py -> aerotouch/backends/__init__.py
- aerotouch/backends/windows.py -> aerotouch/backends/__init__.py, aerotouch/backends/monitors.py
- aerotouch/calibration.py -> aerotouch/capture.py, aerotouch/classifier.py, aerotouch/config.py, aerotouch/inference.py
- aerotouch/capture.py -> aerotouch/config.py, aerotouch/queues.py
- aerotouch/classifier.py -> aerotouch/config.py, aerotouch/types.py
- aerotouch/config.py -> aerotouch/types.py
- aerotouch/cursor_mapper.py -> aerotouch/config.py, aerotouch/one_euro.py
- aerotouch/debug_view.py -> aerotouch/config.py, aerotouch/types.py
- aerotouch/guard.py -> aerotouch/config.py
- aerotouch/inference.py -> aerotouch/capture.py, aerotouch/config.py, aerotouch/queues.py, aerotouch/types.py
- aerotouch/pipeline.py -> aerotouch/backends/__init__.py, aerotouch/capture.py, aerotouch/classifier.py, aerotouch/config.py, aerotouch/cursor_mapper.py, aerotouch/debug_view.py, aerotouch/guard.py, aerotouch/inference.py, aerotouch/metrics.py, aerotouch/overlay.py, aerotouch/state_machine.py, aerotouch/swipe.py, aerotouch/tray.py, aerotouch/types.py, aerotouch/zoom.py
- aerotouch/selfcheck.py -> aerotouch/backends/__init__.py, aerotouch/config.py
- aerotouch/settings.py -> aerotouch/calibration.py, aerotouch/config.py
- aerotouch/state_machine.py -> aerotouch/config.py, aerotouch/types.py
- aerotouch/swipe.py -> aerotouch/config.py, aerotouch/types.py
- aerotouch/tray.py -> aerotouch/overlay.py
- aerotouch/zoom.py -> aerotouch/config.py, aerotouch/types.py
- run_aerotouch.py -> aerotouch/__main__.py

## aerotouch/config.py
> Konfigurasi. Semua ambang batas di sini perlu di-tuning dengan kamera/tangan nyata.
- L16-20 _resource_root() -> Path  # Folder proyek saat dev; sys._MEIPASS saat dibundel PyInstaller (model ikut di sana).
- L27-155 class Config(camera_index: int, width: int, height: int, fps: int, fourcc: str, model_path: str…)
- L114-115 Config.aspect(self) -> float
- L118-119 Config.zoom_available(self) -> bool
- L122-130 Config.effective_region(self) -> tuple  # active_region dikecilkan di sekitar pusatnya sebesar cursor_sensitivity.
- L132-142 Config.validate(self) -> None
- L145-155 Config.from_json(cls, path: str) -> 'Config'

## aerotouch/types.py
> Kontrak antarmuka inti (PRD §15) + field tambahan untuk latensi/debug.
- L20-22 class HandLandmarks(points: np.ndarray, confidence: float)
- L26-33 class LandmarkFrame(timestamp_ms: int, hands: list[HandLandmarks], handedness: list[str], t_capture: float, t_landmarks: float, frame_bgr: Optional[np.ndarray])
- L37-42 class GestureEvent(timestamp_ms: int, label: str, confidence: float, hand_id: str, metadata: dict)
- L46-49 class ActionCommand(action: str, params: dict, timestamp_ms: int)

## aerotouch/backends/__init__.py
> Abstraksi injeksi input OS (PRD §10.7). Port macOS = implementasi InputBackend baru.
- L11-50 class InputBackend
- L15-15 InputBackend.screen_size(self) -> tuple[int, int]
- L17-17 InputBackend.move(self, x: int, y: int) -> None
- L19-20 InputBackend.button(self, button: str, down: bool) -> None  # Tekan (down=True) atau lepas (down=False) tombol 'left' / 'right'.
- L22-23 InputBackend.scroll(self, notches: float) -> None  # notches > 0 = scroll naik. 1.0 = satu 'klik' roda mouse.
- L26-27 InputBackend.tap_key(self, name: str) -> None  # Tekan lalu lepas satu tombol navigasi: left, right, up, down, pageup, pagedown, home, end, esc.
- L30-31 InputBackend.ctrl(self, down: bool) -> None  # Tekan/lepas tombol Ctrl (dipakai zoom).
- L33-39 InputBackend.zoom(self, notches: float) -> None  # Ctrl + scroll. notches > 0 = zoom in.
- L41-43 InputBackend.physical_cursor_moved(self, tol: int) -> bool  # True bila kursor tidak berada di tempat terakhir kita menaruhnya (mouse asli digeser).
- L45-47 InputBackend.click(self, button: str='left') -> None
- L49-50 InputBackend.close(self) -> None
- L53-73 class DryRunBackend  # Tidak menyentuh OS: hanya mencatat. Aman untuk uji pertama & untuk non-Windows.
- L58-60 DryRunBackend.__init__(self, size: tuple[int, int]=(1920, 1080))
- L62-62 DryRunBackend.screen_size(self)
- L63-63 DryRunBackend.move(self, x, y)
- L64-65 DryRunBackend.button(self, button, down)
- L66-67 DryRunBackend.click(self, button='left')
- L68-69 DryRunBackend.scroll(self, notches)
- L70-70 DryRunBackend.ctrl(self, down)
- L71-71 DryRunBackend.tap_key(self, name)
- L72-73 DryRunBackend.zoom(self, notches)
- L76-93 get_backend(name: str='auto', monitor: int=0) -> InputBackend
- panggil: get_backend -> aerotouch/backends/macos.py:MacOSBackend
- panggil: get_backend -> aerotouch/backends/windows.py:WindowsBackend

## aerotouch/capture.py
> Thread 1: capture kamera. Frame di-flip (cermin) dan ditaruh di buffer tunggal.
- L21-23 class CapturedFrame(frame_bgr: np.ndarray, t_capture: float)
- L26-64 class CaptureThread
- L27-30 CaptureThread.__init__(self, cfg: Config, out_q: 'queue.Queue[CapturedFrame]', stop: threading.Event)
- L32-64 CaptureThread.run(self) -> None
- panggil: CaptureThread.run -> aerotouch/queues.py:put_latest

## aerotouch/calibration.py
> Kalibrasi per pengguna (FR-10), sepenuhnya on-device.
- L38-42 default_profile_path() -> Path
- L45-47 load_profile(path: Optional[Path]=None) -> dict
- L50-57 save_profile(overrides: dict, path: Optional[Path]=None, merge: bool=True) -> Path  # Simpan override konfigurasi. merge=True mempertahankan kunci lain yang sudah ada.
- L61-62 _pct(values: list[float], q: float) -> float
- L65-103 derive_thresholds(samples: dict[str, list[dict]], min_samples: int=MIN_SAMPLES) -> tuple[dict, list[str]]  # samples: gestur -> daftar `GestureEvent.metadata`. Mengembalikan (override config, catatan).
- L107-180 run_wizard(cfg: Config, profile_path: Optional[Path]=None) -> int
- panggil: run_wizard -> aerotouch/capture.py:CaptureThread
- panggil: run_wizard -> aerotouch/classifier.py:HeuristicClassifier
- panggil: run_wizard -> aerotouch/inference.py:InferenceThread

## aerotouch/classifier.py
> Klasifikasi gestur statis berbasis heuristik geometri landmark (tanpa ML).
- L38-118 class HeuristicClassifier
- L39-41 HeuristicClassifier.__init__(self, cfg: Config)
- L43-118 HeuristicClassifier.classify(self, hand: HandLandmarks, timestamp_ms: int, hand_id: str='0') -> GestureEvent
- panggil: HeuristicClassifier.classify -> aerotouch/types.py:GestureEvent

## aerotouch/inference.py
> Thread 2: MediaPipe HandLandmarker (LIVE_STREAM + detect_async).
- L23-89 class InferenceThread
- L24-49 InferenceThread.__init__(self, cfg: Config, in_q: 'queue.Queue[CapturedFrame]', out_q: 'queue.Queue[LandmarkFrame]', stop: threading.Event)
- L53-68 InferenceThread._on_result(self, result, output_image, timestamp_ms: int) -> None
- L70-89 InferenceThread.run(self) -> None
- panggil: InferenceThread._on_result -> aerotouch/queues.py:put_latest
- panggil: InferenceThread._on_result -> aerotouch/types.py:HandLandmarks
- panggil: InferenceThread._on_result -> aerotouch/types.py:LandmarkFrame

## aerotouch/overlay.py
> Overlay status kecil, always-on-top dan tembus klik (FR-09).
- L24-30 class OverlayStatus(state: str, gesture: str, camera: str, zoom: bool, guard: bool, presentation: bool)
- L33-54 describe(st: OverlayStatus) -> tuple[str, str, str]  # -> (baris 1, baris 2, warna hex).
- L57-110 class StatusOverlay
- L58-60 StatusOverlay.__init__(self, get_status: Callable[[], OverlayStatus], stop: threading.Event)
- L62-95 StatusOverlay.run(self) -> None
- L98-110 StatusOverlay._click_through(root) -> None

## aerotouch/queues.py
> Antrean 'latest wins' (PRD §9.2: buffer tunggal, frame lama dibuang).
- L8-19 put_latest(q: 'queue.Queue[Any]', item: Any) -> None

## aerotouch/__main__.py
> Titik masuk: python -m aerotouch [--dry-run] [--no-preview] [--config profil.json]
- L14-75 main() -> None
- panggil: main -> aerotouch/backends/__init__.py:get_backend
- panggil: main -> aerotouch/calibration.py:default_profile_path
- panggil: main -> aerotouch/calibration.py:run_wizard
- panggil: main -> aerotouch/config.py:Config
- panggil: main -> aerotouch/pipeline.py:Pipeline
- panggil: main -> aerotouch/selfcheck.py:run
- panggil: main -> aerotouch/settings.py:open_settings

## aerotouch/backends/macos.py
> Backend macOS (Quartz / CoreGraphics), butuh `pyobjc-framework-Quartz`.
- L26-125 class MacOSBackend
- L27-37 MacOSBackend.__init__(self) -> None
- L39-40 MacOSBackend.screen_size(self) -> tuple[int, int]
- L42-43 MacOSBackend._post(self, ev) -> None
- L45-57 MacOSBackend.move(self, x: int, y: int) -> None
- L59-66 MacOSBackend.physical_cursor_moved(self, tol: int) -> bool
- L68-78 MacOSBackend._click_count(self, button: str) -> int
- L80-92 MacOSBackend.button(self, button: str, down: bool) -> None
- L94-102 MacOSBackend._scroll_event(self, notches: float, flags: int | None=None) -> None
- L104-105 MacOSBackend.scroll(self, notches: float) -> None
- L110-113 MacOSBackend.tap_key(self, name: str) -> None
- L115-116 MacOSBackend.ctrl(self, down: bool) -> None  # Tidak dipakai: modifier zoom dipasang langsung pada event scroll (lihat zoom).
- L118-121 MacOSBackend.zoom(self, notches: float) -> None
- L123-125 MacOSBackend.close(self) -> None

## aerotouch/backends/monitors.py
> Pemilihan monitor (murni, diuji tanpa OS).
- L15-19 order_monitors(monitors: list[tuple[Rect, bool]]) -> list[Rect]  # monitors: [(rect, is_primary)] dalam urutan enumerasi OS -> daftar rect berurutan.
- L22-29 select_monitor(rects: list[Rect], index: int) -> Rect  # Rect monitor ke-`index`; indeks di luar daftar kembali ke monitor utama (dengan peringatan).

## aerotouch/backends/windows.py
> Backend Windows murni ctypes (tanpa pynput untuk output -> latensi rendah, dependensi sedikit).
- L31-33 class _MONITORINFO
- L36-53 list_monitors() -> list[Rect]  # Semua monitor (utama dulu, lalu kiri ke kanan) dalam koordinat desktop virtual.
- L56-125 class WindowsBackend
- L57-76 WindowsBackend.__init__(self, monitor: int=0) -> None
- L78-79 WindowsBackend.screen_size(self) -> tuple[int, int]
- L81-85 WindowsBackend.move(self, x: int, y: int) -> None
- L87-96 WindowsBackend.physical_cursor_moved(self, tol: int) -> bool
- L98-102 WindowsBackend.tap_key(self, name: str) -> None
- L104-106 WindowsBackend.ctrl(self, down: bool) -> None
- L108-114 WindowsBackend.button(self, button: str, down: bool) -> None
- L116-119 WindowsBackend.scroll(self, notches: float) -> None
- L121-125 WindowsBackend.close(self) -> None
- panggil: WindowsBackend.__init__ -> aerotouch/backends/monitors.py:select_monitor
- panggil: list_monitors -> aerotouch/backends/monitors.py:order_monitors

## aerotouch/cursor_mapper.py
> Peta koordinat tangan (ternormalisasi) -> piksel layar, lalu One Euro Filter di ruang piksel.
- L8-29 class CursorMapper
- L9-14 CursorMapper.__init__(self, cfg: Config, screen_w: int, screen_h: int)
- L16-19 CursorMapper.reset(self) -> None
- L21-29 CursorMapper.map(self, nx: float, ny: float, t: float) -> tuple[int, int]
- panggil: CursorMapper.__init__ -> aerotouch/one_euro.py:OneEuroFilter

## aerotouch/debug_view.py
> Jendela preview debug: skeleton tangan, region aktif, label & rasio untuk tuning.
- L13-42 draw(lf: LandmarkFrame, event: GestureEvent | None, state: str, stable: str, cfg: Config, total_ms: float)

## aerotouch/guard.py
> Guard input fisik (FR-12): sentuhan pada mouse/keyboard asli menjeda output gestur.
- L28-85 class PhysicalInputGuard
- L29-34 PhysicalInputGuard.__init__(self, cfg: Config, on_input: Callable[[], None])
- L36-39 PhysicalInputGuard.notify(self) -> None
- L41-45 PhysicalInputGuard.poll(self, backend) -> None  # Dipanggil dari control loop tiap frame.
- L47-77 PhysicalInputGuard.start(self, backend) -> None
- L79-85 PhysicalInputGuard.stop(self) -> None

## aerotouch/metrics.py
> Agregasi latensi p50/p95/p99 per N frame (PRD §10.10).
- L12-35 class LatencyStats
- L13-17 LatencyStats.__init__(self, window: int=100)
- L19-20 LatencyStats.record(self, name: str, ms: float) -> None
- L22-25 LatencyStats.tick(self) -> None
- L27-35 LatencyStats.report(self) -> None

## aerotouch/one_euro.py
> One Euro Filter (Casiez et al., 2012). Waktu dalam detik.
- L7-9 _alpha(cutoff: float, dt: float) -> float
- L12-37 class OneEuroFilter
- L13-17 OneEuroFilter.__init__(self, min_cutoff: float=1.0, beta: float=0.02, d_cutoff: float=1.0)
- L19-23 OneEuroFilter.reset(self) -> None
- L25-37 OneEuroFilter.__call__(self, x: float, t: float) -> float

## aerotouch/pipeline.py
> Wiring tiga thread (PRD §9.2): capture -> inference -> control loop (thread utama).
- L26-207 class Pipeline
- L27-45 Pipeline.__init__(self, cfg: Config, backend: InputBackend)
- L48-49 Pipeline.presentation(self) -> bool
- L51-57 Pipeline.toggle_presentation(self) -> None  # Aman dipanggil dari thread lain (hotkey / tray).
- L59-66 Pipeline._classify_all(self, lf: LandmarkFrame) -> list[GestureEvent]
- L69-103 Pipeline.process(self, lf: LandmarkFrame) -> float
- L105-131 Pipeline._execute(self, cmds: list[ActionCommand]) -> None
- L133-138 Pipeline.current_status(self) -> OverlayStatus  # Dibaca thread overlay; hanya membaca atribut sederhana.
- L141-193 Pipeline.run(self) -> None
- L195-207 Pipeline._start_hotkeys(self)
- panggil: Pipeline.__init__ -> aerotouch/classifier.py:HeuristicClassifier
- panggil: Pipeline.__init__ -> aerotouch/cursor_mapper.py:CursorMapper
- panggil: Pipeline.__init__ -> aerotouch/guard.py:PhysicalInputGuard
- panggil: Pipeline.__init__ -> aerotouch/metrics.py:LatencyStats
- panggil: Pipeline.__init__ -> aerotouch/state_machine.py:GestureStateMachine
- panggil: Pipeline.__init__ -> aerotouch/swipe.py:SwipeDetector
- panggil: Pipeline.__init__ -> aerotouch/zoom.py:ZoomGesture
- panggil: Pipeline.current_status -> aerotouch/overlay.py:OverlayStatus
- panggil: Pipeline.run -> aerotouch/capture.py:CaptureThread
- panggil: Pipeline.run -> aerotouch/debug_view.py:draw
- panggil: Pipeline.run -> aerotouch/inference.py:InferenceThread
- panggil: Pipeline.run -> aerotouch/overlay.py:StatusOverlay
- panggil: Pipeline.run -> aerotouch/tray.py:StatusTray

## aerotouch/selfcheck.py
> Verifikasi tanpa kamera: impor dependensi, muat model, deteksi pada gambar kosong.
- L16-84 run(cfg: Config) -> int
- panggil: run -> aerotouch/backends/__init__.py:get_backend

## aerotouch/settings.py
> Pengaturan pengguna (FR-11): menonaktifkan gestur, sensitivitas kursor, kecepatan scroll/zoom.
- L38-42 values_from_config(cfg: Config) -> dict
- L45-56 build_overrides(values: dict) -> dict  # Nilai dari UI -> override config yang sudah divalidasi dan dibatasi ke rentang aman.
- L59-101 open_settings(path: Optional[Path]=None) -> int
- panggil: open_settings -> aerotouch/calibration.py:default_profile_path
- panggil: open_settings -> aerotouch/calibration.py:save_profile
- panggil: open_settings -> aerotouch/config.py:Config

## aerotouch/state_machine.py
> State machine gestur -> perintah abstrak (ActionCommand).
- L35-42 class State
- L45-46 _ms(t: float) -> int
- L49-292 class GestureStateMachine
- L50-71 GestureStateMachine.__init__(self, cfg: Config)
- L74-76 GestureStateMachine.request_freeze_toggle(self) -> None  # Aman dipanggil dari thread lain (mis. hotkey).
- L78-80 GestureStateMachine.request_physical_guard(self) -> None  # Aman dipanggil dari thread lain: ada input fisik (mouse/keyboard asli).
- L82-83 GestureStateMachine.guard_active(self, t: float) -> bool
- L86-87 GestureStateMachine.stable_label(self) -> str
- L90-91 GestureStateMachine.engaged(self) -> bool
- L93-115 GestureStateMachine.update(self, event: Optional[GestureEvent], t: float) -> list[ActionCommand]
- L118-129 GestureStateMachine._stabilize(self, raw: str, t: float) -> None
- L131-134 GestureStateMachine._force_stable(self, label: str, t: float) -> None
- L137-145 GestureStateMachine._update_freeze_gesture(self, t: float, cmds: list[ActionCommand]) -> None
- L147-151 GestureStateMachine._set_frozen(self, on: bool, t: float, cmds: list[ActionCommand]) -> None
- L153-159 GestureStateMachine._begin_guard(self, t: float, cmds: list[ActionCommand]) -> None
- L162-165 GestureStateMachine._release_button(self, t: float, cmds: list[ActionCommand]) -> None
- L167-168 GestureStateMachine._reset_scroll(self) -> None
- L171-172 GestureStateMachine._engaged_state_for(label: str) -> State
- L174-180 GestureStateMachine._enter(self, new: State, t: float, cmds: list[ActionCommand]) -> None
- L182-186 GestureStateMachine._engage(self, t: float, cmds: list[ActionCommand]) -> None
- L188-192 GestureStateMachine._exit_mode(self, t: float, cmds: list[ActionCommand]) -> None
- L195-255 GestureStateMachine._step(self, event: Optional[GestureEvent], t: float, cmds: list[ActionCommand]) -> None
- L257-261 GestureStateMachine._end_press(self, lab: str, t: float, cmds: list[ActionCommand], was_drag: bool) -> None
- L263-273 GestureStateMachine._emit_cursor(self, event: Optional[GestureEvent], t: float, cmds: list[ActionCommand], dragging: bool=False) -> None
- L275-292 GestureStateMachine._emit_scroll(self, event: Optional[GestureEvent], t: float, cmds: list[ActionCommand]) -> None  # Rate control: kecepatan scroll sebanding offset vertikal dari titik awal pose dua jari.
- panggil: GestureStateMachine._begin_guard -> aerotouch/types.py:ActionCommand
- panggil: GestureStateMachine._emit_cursor -> aerotouch/types.py:ActionCommand
- panggil: GestureStateMachine._emit_scroll -> aerotouch/types.py:ActionCommand
- panggil: GestureStateMachine._engage -> aerotouch/types.py:ActionCommand
- panggil: GestureStateMachine._enter -> aerotouch/types.py:ActionCommand
- panggil: GestureStateMachine._exit_mode -> aerotouch/types.py:ActionCommand
- panggil: GestureStateMachine._release_button -> aerotouch/types.py:ActionCommand
- panggil: GestureStateMachine._set_frozen -> aerotouch/types.py:ActionCommand
- panggil: GestureStateMachine._step -> aerotouch/types.py:ActionCommand

## aerotouch/swipe.py
> Swipe horizontal (PRD fase 3): telapak terbuka disapukan cepat ke kiri/kanan -> tombol panah.
- L17-48 class SwipeDetector
- L18-21 SwipeDetector.__init__(self, cfg: Config)
- L23-24 SwipeDetector.reset(self) -> None
- L26-48 SwipeDetector.update(self, event: Optional[GestureEvent], t: float, enabled: bool) -> list[ActionCommand]
- panggil: SwipeDetector.update -> aerotouch/types.py:ActionCommand

## aerotouch/tray.py
> Ikon system tray (FR-09): warna ikon = status, menu = freeze, pengaturan, keluar.
- L23-28 tray_state(st: OverlayStatus) -> tuple[str, str]  # -> (warna hex ikon, tooltip). Warna mengikuti `describe` agar overlay dan tray selalu sama.
- L31-38 make_image(color: str, size: int=64)
- L41-83 class StatusTray
- L42-46 StatusTray.__init__(self, get_status: Callable[[], OverlayStatus], on_toggle_freeze: Callable[[], None], stop: threading.Event, on_toggle_presentation: Callable[[], None] | None=None)
- L48-83 StatusTray.run(self) -> None
- panggil: tray_state -> aerotouch/overlay.py:describe

## aerotouch/zoom.py
> Zoom dengan pinch dua tangan (FR-07): jarak kedua titik pinch berubah -> Ctrl + scroll.
- L19-80 class ZoomGesture
- L20-22 ZoomGesture.__init__(self, cfg: Config)
- L24-30 ZoomGesture.reset(self) -> None
- L33-34 ZoomGesture.active(self) -> bool
- L36-39 ZoomGesture._distance(self, a: GestureEvent, b: GestureEvent) -> float
- L41-80 ZoomGesture.update(self, events: list[GestureEvent], t: float, enabled: bool) -> list[ActionCommand]
- panggil: ZoomGesture.update -> aerotouch/types.py:ActionCommand

## Ringkasan tes
- tests/__init__.py (0 baris)
- tests/synth.py (36 baris) -> aerotouch/types.py
- tests/test_backends_tray.py (168 baris, 15 tes) -> aerotouch/backends/__init__.py, aerotouch/backends/macos.py, aerotouch/backends/monitors.py, aerotouch/config.py, aerotouch/overlay.py, aerotouch/tray.py, aerotouch/types.py
- tests/test_calibration.py (72 baris, 6 tes) -> aerotouch/calibration.py, aerotouch/classifier.py, aerotouch/config.py, aerotouch/types.py
- tests/test_classifier.py (85 baris, 14 tes) -> aerotouch/classifier.py, aerotouch/config.py, aerotouch/types.py
- tests/test_config.py (38 baris, 5 tes) -> aerotouch/__init__.py, aerotouch/config.py
- tests/test_guard.py (125 baris, 10 tes) -> aerotouch/backends/__init__.py, aerotouch/config.py, aerotouch/guard.py, aerotouch/pipeline.py, aerotouch/state_machine.py, aerotouch/types.py
- tests/test_one_euro.py (35 baris, 4 tes) -> aerotouch/one_euro.py
- tests/test_pipeline_smoke.py (65 baris, 3 tes) -> aerotouch/backends/__init__.py, aerotouch/config.py, aerotouch/pipeline.py, aerotouch/types.py
- tests/test_settings_overlay.py (96 baris, 10 tes) -> aerotouch/backends/__init__.py, aerotouch/calibration.py, aerotouch/classifier.py, aerotouch/config.py, aerotouch/cursor_mapper.py, aerotouch/overlay.py, aerotouch/pipeline.py, aerotouch/settings.py, aerotouch/types.py
- tests/test_state_machine.py (305 baris, 32 tes) -> aerotouch/config.py, aerotouch/cursor_mapper.py, aerotouch/state_machine.py, aerotouch/types.py
- tests/test_swipe_presentation.py (129 baris, 14 tes) -> aerotouch/backends/__init__.py, aerotouch/config.py, aerotouch/overlay.py, aerotouch/pipeline.py, aerotouch/swipe.py, aerotouch/types.py
- tests/test_zoom.py (106 baris, 11 tes) -> aerotouch/backends/__init__.py, aerotouch/config.py, aerotouch/pipeline.py, aerotouch/types.py, aerotouch/zoom.py
