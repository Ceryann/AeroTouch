# Graph Report - AeroTouch  (2026-12-19)

## Corpus Check
- 36 files · ~14,910 words
- Verdict: corpus is large enough that graph structure adds value.

## Summary
- 376 nodes · 876 edges · 20 communities (12 shown, 8 thin omitted)
- Extraction: 70% EXTRACTED · 30% INFERRED · 0% AMBIGUOUS · INFERRED: 259 edges (avg confidence: 0.65)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `bd9ae558`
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

## God Nodes (most connected - your core abstractions)
1. `Config` - 71 edges
2. `Driver` - 50 edges
3. `Pipeline` - 40 edges
4. `GestureStateMachine` - 33 edges
5. `make_hand()` - 25 edges
6. `ZoomGesture` - 21 edges
7. `CursorMapper` - 21 edges
8. `HeuristicClassifier` - 20 edges
9. `ClassifierTests` - 19 edges
10. `LandmarkFrame` - 18 edges

## Surprising Connections (you probably didn't know these)
- `CursorMapperTests` --uses--> `State`  [INFERRED]
  tests/test_state_machine.py → aerotouch/state_machine.py
- `GuardStateMachineTests` --uses--> `State`  [INFERRED]
  tests/test_guard.py → aerotouch/state_machine.py
- `_MovedOnce` --uses--> `State`  [INFERRED]
  tests/test_guard.py → aerotouch/state_machine.py
- `GuardObjectTests` --uses--> `State`  [INFERRED]
  tests/test_guard.py → aerotouch/state_machine.py
- `GuardPipelineTests` --uses--> `State`  [INFERRED]
  tests/test_guard.py → aerotouch/state_machine.py

## Communities (20 total, 8 thin omitted)

### Community 0 - "Community 0"
Cohesion: 0.07
Nodes (22): CapturedFrame, CaptureThread, Thread 1: capture kamera. Frame di-flip (cermin) dan ditaruh di buffer tunggal., InferenceThread, Thread 2: MediaPipe HandLandmarker (LIVE_STREAM + detect_async)., _click_through(), describe(), OverlayStatus (+14 more)

### Community 1 - "Community 1"
Cohesion: 0.17
Nodes (9): State, Driver, FreezeTests, LeftButtonTests, ModeTests, Menyuapi state machine pada 30 fps dan mengumpulkan perintah., Masuk mode kursor: telapak terbuka ditahan > engage_hold_s., RightClickTests (+1 more)

### Community 2 - "Community 2"
Cohesion: 0.06
Nodes (13): ABC, Verifikasi tanpa kamera: impor dependensi, muat model, deteksi pada gambar koson, run(), DryRunBackend, get_backend(), InputBackend, Abstraksi injeksi input OS (PRD §10.7). Port macOS = implementasi InputBackend b, Ctrl + scroll. notches > 0 = zoom in. (+5 more)

### Community 3 - "Community 3"
Cohesion: 0.1
Nodes (10): Config, CursorMapper, ZoomGesture, ConfigTests, ConfigUserSettingsTests, CursorMapperTests, pair(), Dua event pinch dengan jarak horizontal `gap` (satuan lebar frame). (+2 more)

### Community 4 - "Community 4"
Cohesion: 0.1
Nodes (22): default_profile_path(), derive_thresholds(), load_profile(), _pct(), Kalibrasi per pengguna (FR-10), sepenuhnya on-device.  Wizard merekam ~25 sampel, Simpan override konfigurasi. merge=True mempertahankan kunci lain yang sudah ada, samples: gestur -> daftar `GestureEvent.metadata`. Mengembalikan (override confi, run_wizard() (+14 more)

### Community 5 - "Community 5"
Cohesion: 0.17
Nodes (8): _engaged_state_for(), GestureStateMachine, _ms(), State machine gestur -> perintah abstrak (ActionCommand).  Semua waktu `t` adala, Rate control: kecepatan scroll sebanding offset vertikal dari titik awal pose du, Aman dipanggil dari thread lain (mis. hotkey)., Aman dipanggil dari thread lain: ada input fisik (mouse/keyboard asli)., ActionCommand

### Community 6 - "Community 6"
Cohesion: 0.07
Nodes (27): 1. Klasifikasi gestur (tanpa machine learning), 2. State machine: mode kursor, 3. Dari tangan ke kursor, 4. Injeksi input, 🖐️ AeroTouch, Alur data, Bagaimana sistem bekerja, Batasan pengukuran latensi (+19 more)

### Community 7 - "Community 7"
Cohesion: 0.1
Nodes (13): Klasifikasi gestur statis berbasis heuristik geometri landmark (tanpa ML).  Semu, from_json(), Konfigurasi. Semua ambang batas di sini perlu di-tuning dengan kamera/tangan nya, Folder proyek saat dev; sys._MEIPASS saat dibundel PyInstaller (model ikut di sa, _resource_root(), Peta koordinat tangan (ternormalisasi) -> piksel layar, lalu One Euro Filter di, draw(), Jendela preview debug: skeleton tangan, region aktif, label & rasio untuk tuning (+5 more)

### Community 8 - "Community 8"
Cohesion: 0.14
Nodes (7): PhysicalInputGuard, Dipanggil dari control loop tiap frame., DryRunBackend, GuardObjectTests, GuardPipelineTests, GuardStateMachineTests, _MovedOnce

### Community 9 - "Community 9"
Cohesion: 0.22
Nodes (4): ev(), make_hand(), Generator landmark tangan sintetis (tangan menghadap kamera, jari ke atas, y ke, ClassifierTests

### Community 10 - "Community 10"
Cohesion: 0.21
Nodes (4): _alpha(), OneEuroFilter, One Euro Filter (Casiez et al., 2012). Waktu dalam detik., OneEuroTests

## Knowledge Gaps
- **64 isolated node(s):** `Titik masuk untuk PyInstaller (setara `python -m aerotouch`).`, `Pengaturan pengguna (FR-11): menonaktifkan gestur, sensitivitas kursor, kecepata`, `Nilai dari UI -> override config yang sudah divalidasi dan dibatasi ke rentang a`, `State machine gestur -> perintah abstrak (ActionCommand).  Semua waktu `t` adala`, `Aman dipanggil dari thread lain (mis. hotkey).` (+59 more)
  These have ≤1 connection - possible missing edges or undocumented components.
- **8 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Config` connect `Community 3` to `Community 0`, `Community 1`, `Community 4`, `Community 5`, `Community 7`, `Community 8`, `Community 9`?**
  _High betweenness centrality (0.393) - this node is a cross-community bridge._
- **Why does `main()` connect `Community 4` to `Community 0`, `Community 2`, `Community 3`, `Community 7`?**
  _High betweenness centrality (0.165) - this node is a cross-community bridge._
- **Why does `get_backend()` connect `Community 2` to `Community 4`?**
  _High betweenness centrality (0.160) - this node is a cross-community bridge._
- **Are the 67 inferred relationships involving `Config` (e.g. with `State` and `GestureStateMachine`) actually correct?**
  _`Config` has 67 INFERRED edges - model-reasoned connections that need verification._
- **Are the 14 inferred relationships involving `Driver` (e.g. with `Config` and `CursorMapper`) actually correct?**
  _`Driver` has 14 INFERRED edges - model-reasoned connections that need verification._
- **Are the 31 inferred relationships involving `Pipeline` (e.g. with `HeuristicClassifier` and `Config`) actually correct?**
  _`Pipeline` has 31 INFERRED edges - model-reasoned connections that need verification._
- **Are the 12 inferred relationships involving `GestureStateMachine` (e.g. with `Config` and `ActionCommand`) actually correct?**
  _`GestureStateMachine` has 12 INFERRED edges - model-reasoned connections that need verification._