# Graph Report - AeroTouch  (2026-12-20)

## Corpus Check
- 40 files · ~16,894 words
- Verdict: corpus is large enough that graph structure adds value.

## Summary
- 430 nodes · 979 edges · 21 communities (13 shown, 8 thin omitted)
- Extraction: 70% EXTRACTED · 30% INFERRED · 0% AMBIGUOUS · INFERRED: 289 edges (avg confidence: 0.65)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `8af9c03d`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- [[_COMMUNITY_Community 0|Community 0]]
- [[_COMMUNITY_Community 1|Community 1]]
- [[_COMMUNITY_Community 2|Community 2]]
- [[_COMMUNITY_Community 3|Community 3]]
- [[_COMMUNITY_Community 4|Community 4]]
- [[_COMMUNITY_Community 5|Community 5]]
- [[_COMMUNITY_Community 6|Community 6]]
- [[_COMMUNITY_Community 7|Community 7]]
- [[_COMMUNITY_Community 8|Community 8]]
- [[_COMMUNITY_Community 9|Community 9]]
- [[_COMMUNITY_Community 10|Community 10]]
- [[_COMMUNITY_Community 11|Community 11]]
- [[_COMMUNITY_Community 12|Community 12]]
- [[_COMMUNITY_Community 13|Community 13]]
- [[_COMMUNITY_Community 14|Community 14]]
- [[_COMMUNITY_Community 15|Community 15]]
- [[_COMMUNITY_Community 16|Community 16]]
- [[_COMMUNITY_Community 17|Community 17]]
- [[_COMMUNITY_Community 18|Community 18]]
- [[_COMMUNITY_Community 19|Community 19]]

## God Nodes (most connected - your core abstractions)
1. `Config` - 76 edges
2. `Driver` - 50 edges
3. `Pipeline` - 41 edges
4. `GestureStateMachine` - 33 edges
5. `make_hand()` - 25 edges
6. `MacOSBackend` - 22 edges
7. `ZoomGesture` - 21 edges
8. `CursorMapper` - 21 edges
9. `HeuristicClassifier` - 20 edges
10. `ClassifierTests` - 19 edges

## Surprising Connections (you probably didn't know these)
- `CursorMapperTests` --uses--> `State`  [INFERRED]
  tests/test_state_machine.py → aerotouch/state_machine.py
- `_MovedOnce` --uses--> `State`  [INFERRED]
  tests/test_guard.py → aerotouch/state_machine.py
- `GuardObjectTests` --uses--> `State`  [INFERRED]
  tests/test_guard.py → aerotouch/state_machine.py
- `GuardPipelineTests` --uses--> `State`  [INFERRED]
  tests/test_guard.py → aerotouch/state_machine.py
- `Driver` --uses--> `GestureStateMachine`  [INFERRED]
  tests/test_state_machine.py → aerotouch/state_machine.py

## Communities (21 total, 8 thin omitted)

### Community 0 - "Community 0"
Cohesion: 0.05
Nodes (16): ABC, Verifikasi tanpa kamera: impor dependensi, muat model, deteksi pada gambar koson, run(), DryRunBackend, get_backend(), InputBackend, Abstraksi injeksi input OS (PRD §10.7). Port macOS = implementasi InputBackend b, Ctrl + scroll. notches > 0 = zoom in. (+8 more)

### Community 1 - "Community 1"
Cohesion: 0.14
Nodes (10): State, GuardStateMachineTests, Driver, FreezeTests, LeftButtonTests, ModeTests, Menyuapi state machine pada 30 fps dan mengumpulkan perintah., Masuk mode kursor: telapak terbuka ditahan > engage_hold_s. (+2 more)

### Community 2 - "Community 2"
Cohesion: 0.08
Nodes (21): CaptureThread, _click_through(), describe(), OverlayStatus, Overlay status kecil, always-on-top dan tembus klik (FR-09).  Menampilkan status, -> (baris 1, baris 2, warna hex)., StatusOverlay, Pipeline (+13 more)

### Community 3 - "Community 3"
Cohesion: 0.07
Nodes (20): CapturedFrame, Thread 1: capture kamera. Frame di-flip (cermin) dan ditaruh di buffer tunggal., Klasifikasi gestur statis berbasis heuristik geometri landmark (tanpa ML).  Semu, from_json(), Konfigurasi. Semua ambang batas di sini perlu di-tuning dengan kamera/tangan nya, Folder proyek saat dev; sys._MEIPASS saat dibundel PyInstaller (model ikut di sa, _resource_root(), Peta koordinat tangan (ternormalisasi) -> piksel layar, lalu One Euro Filter di (+12 more)

### Community 4 - "Community 4"
Cohesion: 0.11
Nodes (13): Config, CursorMapper, build_overrides(), Nilai dari UI -> override config yang sudah divalidasi dan dibatasi ke rentang a, ZoomGesture, GuardPipelineTests, ConfigUserSettingsTests, SettingsTests (+5 more)

### Community 5 - "Community 5"
Cohesion: 0.11
Nodes (20): default_profile_path(), derive_thresholds(), load_profile(), _pct(), Kalibrasi per pengguna (FR-10), sepenuhnya on-device.  Wizard merekam ~25 sampel, Simpan override konfigurasi. merge=True mempertahankan kunci lain yang sudah ada, samples: gestur -> daftar `GestureEvent.metadata`. Mengembalikan (override confi, run_wizard() (+12 more)

### Community 6 - "Community 6"
Cohesion: 0.07
Nodes (27): 1. Klasifikasi gestur (tanpa machine learning), 2. State machine: mode kursor, 3. Dari tangan ke kursor, 4. Injeksi input, 🖐️ AeroTouch, Alur data, Bagaimana sistem bekerja, Batasan pengukuran latensi (+19 more)

### Community 7 - "Community 7"
Cohesion: 0.21
Nodes (7): _engaged_state_for(), GestureStateMachine, _ms(), Rate control: kecepatan scroll sebanding offset vertikal dari titik awal pose du, Aman dipanggil dari thread lain (mis. hotkey)., Aman dipanggil dari thread lain: ada input fisik (mouse/keyboard asli)., ActionCommand

### Community 8 - "Community 8"
Cohesion: 0.11
Nodes (12): order_monitors(), Pemilihan monitor (murni, diuji tanpa OS).  Daftar monitor diurutkan: monitor ut, monitors: [(rect, is_primary)] dalam urutan enumerasi OS -> daftar rect beruruta, Rect monitor ke-`index`; indeks di luar daftar kembali ke monitor utama (dengan, select_monitor(), list_monitors(), _MONITORINFO, Backend Windows murni ctypes (tanpa pynput untuk output -> latensi rendah, depen (+4 more)

### Community 9 - "Community 9"
Cohesion: 0.12
Nodes (7): PhysicalInputGuard, Dipanggil dari control loop tiap frame., LatencyStats, Agregasi latensi p50/p95/p99 per N frame (PRD §10.10)., DryRunBackend, GuardObjectTests, _MovedOnce

### Community 10 - "Community 10"
Cohesion: 0.22
Nodes (4): ev(), make_hand(), Generator landmark tangan sintetis (tangan menghadap kamera, jari ke atas, y ke, ClassifierTests

### Community 11 - "Community 11"
Cohesion: 0.21
Nodes (4): _alpha(), OneEuroFilter, One Euro Filter (Casiez et al., 2012). Waktu dalam detik., OneEuroTests

## Knowledge Gaps
- **73 isolated node(s):** `Titik masuk untuk PyInstaller (setara `python -m aerotouch`).`, `Pengaturan pengguna (FR-11): menonaktifkan gestur, sensitivitas kursor, kecepata`, `Nilai dari UI -> override config yang sudah divalidasi dan dibatasi ke rentang a`, `State machine gestur -> perintah abstrak (ActionCommand).  Semua waktu `t` adala`, `Aman dipanggil dari thread lain (mis. hotkey).` (+68 more)
  These have ≤1 connection - possible missing edges or undocumented components.
- **8 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Config` connect `Community 4` to `Community 0`, `Community 1`, `Community 2`, `Community 3`, `Community 5`, `Community 7`, `Community 8`, `Community 9`, `Community 10`, `Community 12`?**
  _High betweenness centrality (0.453) - this node is a cross-community bridge._
- **Why does `Pipeline` connect `Community 2` to `Community 1`, `Community 3`, `Community 4`, `Community 5`, `Community 7`, `Community 9`?**
  _High betweenness centrality (0.131) - this node is a cross-community bridge._
- **Why does `MacOSBackend` connect `Community 0` to `Community 8`, `Community 2`?**
  _High betweenness centrality (0.120) - this node is a cross-community bridge._
- **Are the 72 inferred relationships involving `Config` (e.g. with `State` and `GestureStateMachine`) actually correct?**
  _`Config` has 72 INFERRED edges - model-reasoned connections that need verification._
- **Are the 14 inferred relationships involving `Driver` (e.g. with `Config` and `CursorMapper`) actually correct?**
  _`Driver` has 14 INFERRED edges - model-reasoned connections that need verification._
- **Are the 32 inferred relationships involving `Pipeline` (e.g. with `HeuristicClassifier` and `Config`) actually correct?**
  _`Pipeline` has 32 INFERRED edges - model-reasoned connections that need verification._
- **Are the 12 inferred relationships involving `GestureStateMachine` (e.g. with `Config` and `ActionCommand`) actually correct?**
  _`GestureStateMachine` has 12 INFERRED edges - model-reasoned connections that need verification._