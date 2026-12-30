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
| **Kursor bergetar** | One Euro Filter pada koordinat piksel layar: halus saat tangan diam, tetap responsif saat bergerak cepat |
| **Gestur salah picu** | *Mode kursor*: di luar mode semua gestur diabaikan, ditambah debounce, hysteresis, dan ambang keyakinan |
| **Capek dan sulit dipelajari** | Metafora touchpad: gestur yang sama dengan yang sudah dikenal tangan kita |

---

## Gestur

Semua gestur **diabaikan** sampai kamu masuk ke *mode kursor*, jadi tangan boleh bebas melintas di depan kamera.

| | Gestur | Aksi |
|:-:|---|---|
| ✋ | **Telapak terbuka**, ditahan 0,5 dtk | **Masuk mode kursor** |
| ✋ | Telapak terbuka (di dalam mode) | Kursor bergerak mengikuti pusat telapak |
| 🤏 | Pinch ibu jari + telunjuk | **Klik kiri** (tombol turun saat pinch, naik saat dilepas) |
| 🤏🤏 | Pinch dua kali cepat | **Double-click** |
| 🤏➡️ | Pinch ditahan > 0,35 dtk, lalu gerakkan tangan | **Drag** |
| 🤏 | Pinch ibu jari + **jari tengah** | **Klik kanan** |
| ✌️ | Dua jari (telunjuk + tengah), naik/turun | **Scroll** (makin jauh dari titik awal, makin cepat) |
| ✊ | Kepalan, ditahan 0,5 dtk (atau tangan hilang > 1 dtk) | **Keluar mode kursor** |
| 🤌🤌 | **Pinch dengan dua tangan**, jauhkan / dekatkan | **Zoom in / out** (`Ctrl` + scroll) |
| 🤙 | **Shaka** (ibu jari + kelingking), ditahan 2 dtk | **Freeze / unfreeze**, aktif kapan saja |

**Zoom:** saat dua tangan terlihat di dalam mode, aksi satu tangan dijeda (supaya pinch yang sedang terbentuk tidak jadi klik); zoom aktif bila kedua tangan pinch. Mematikan zoom (`zoom_enabled` atau `num_hands: 1`) mengembalikan perilaku satu tangan dan menghemat CPU.

**Guard input fisik:** begitu mouse atau keyboard asli dipakai, tombol gestur dilepas, mode kursor ditutup, dan output gestur dijeda 0,4 dtk (`physical_guard_s`). Untuk kembali, tahan telapak terbuka. Gerak mouse asli dideteksi dari selisih posisi kursor; klik, roda, dan tombol keyboard lewat listener global yang mengabaikan event injeksi AeroTouch sendiri. Tidak aktif di mode `--dry-run`.

**Mode presentasi** (`Ctrl+Alt+P`, menu tray, atau `--presentation`): setelah masuk mode kursor, **swipe telapak terbuka** ke kanan menekan panah kanan (slide berikutnya) dan ke kiri menekan panah kiri (sebelumnya). Selama mode ini kursor dikunci dan pinch/dua jari/zoom diabaikan, jadi tangan yang bergerak tidak mengklik atau men-scroll slide. Swipe harus melewati 22% lebar frame dalam 0,4 dtk, dominan horizontal, dengan jeda 0,8 dtk agar gerak kembali tangan tidak dihitung swipe sebaliknya. `swipe_invert` membalik arah.

Pose yang tidak dikenali di dalam mode hanya ditahan: tidak keluar mode dan tidak menghasilkan aksi. Tombol mouse yang sedang tertekan **selalu dilepas** bila pinch hilang, tangan hilang lebih dari 0,2 dtk, freeze, keluar mode, atau program ditutup, jadi tombol tidak akan nyangkut.

---

## Bagaimana sistem bekerja

### Alur data

```mermaid
flowchart LR
    CAM["📷 Webcam<br/>640×480 · 30 fps"]

    subgraph T1["Thread 1 · Capture"]
        direction TB
        CAP["OpenCV<br/>baca frame + flip cermin"]
    end

    subgraph T2["Thread 2 · Inference"]
        direction TB
        MP["MediaPipe HandLandmarker<br/>21 landmark 3D per tangan"]
    end

    subgraph T3["Thread 3 · Control loop (thread utama)"]
        direction TB
        CLS["Classifier<br/>heuristik geometri"] --> SM["State machine<br/>mode kursor"]
        SM -->|cursor_target| MAP["Cursor mapper<br/>+ One Euro Filter"]
        SM -->|mouse_down · mouse_up<br/>click · scroll| EXE["Eksekutor aksi"]
        MAP --> EXE
    end

    BE["InputBackend<br/>Windows: ctypes"]
    APP["🖥️ Aplikasi di layar"]

    CAM --> CAP
    CAP -- "buffer 1 frame<br/>(frame lama dibuang)" --> MP
    MP -- "buffer 1 frame" --> CLS
    EXE --> BE --> APP
```

| Tahap | Tugas | Berkas |
|---|---|---|
| **Capture** | Membaca kamera (MJPG untuk 30 fps stabil), membalik gambar seperti cermin | `capture.py` |
| **Inference** | Menjalankan MediaPipe mode `LIVE_STREAM` secara asinkron, menghasilkan 21 titik tangan | `inference.py` |
| **Classifier** | Mengubah landmark menjadi label gestur (`open_palm`, `pinch`, `pinch_middle`, `two_finger`, `fist`, `shaka`) | `classifier.py` |
| **State machine** | Memutuskan kapan gestur boleh menjadi aksi; menghasilkan perintah abstrak (`ActionCommand`) | `state_machine.py` |
| **Cursor mapper** | Memetakan posisi tangan ke piksel layar, lalu menghaluskannya | `cursor_mapper.py`, `one_euro.py` |
| **Backend** | Menyuntikkan event ke OS lewat antarmuka `InputBackend` | `backends/` |

### 1. Klasifikasi gestur (tanpa machine learning)

Classifier murni geometri, sehingga cepat dan mudah di-debug:

- **Jari terulur** bila jarak ujung jari ke pergelangan dibagi jarak pangkal jari ke pergelangan melebihi `ext_ratio` (1,4). Karena yang dibandingkan adalah *jarak ke pergelangan* (bukan sumbu Y), tangan yang miring tetap terbaca.
- Semua ukuran dinormalisasi terhadap ukuran tangan dan dikoreksi rasio aspek, jadi hasilnya tidak bergantung pada jarak ke kamera.
- **Pinch** punya *hysteresis*: masuk di rasio 0,28, baru keluar di 0,42, sehingga tidak berkedip di ambang batas. Pinch telunjuk dan pinch jari tengah dibedakan dari ujung jari mana yang disentuh ibu jari (yang lebih dekat menang).
- Label dengan keyakinan di bawah `min_confidence` (0,8) dianggap tidak dikenali.

### 2. State machine: mode kursor

```mermaid
stateDiagram-v2
    [*] --> IDLE
    IDLE --> CURSOR_ACTIVE: telapak terbuka ditahan 0,5 dtk

    CURSOR_ACTIVE --> SCROLL_ACTIVE: dua jari
    SCROLL_ACTIVE --> CURSOR_ACTIVE: telapak terbuka

    CURSOR_ACTIVE --> CLICK_PENDING: pinch telunjuk, tombol kiri turun
    CLICK_PENDING --> CURSOR_ACTIVE: pinch dilepas, tombol naik
    CLICK_PENDING --> DRAG_ACTIVE: pinch ditahan lebih dari 0,35 dtk
    DRAG_ACTIVE --> CURSOR_ACTIVE: pinch dilepas, tombol naik

    CURSOR_ACTIVE --> RIGHT_WAIT: pinch jari tengah, klik kanan
    RIGHT_WAIT --> CURSOR_ACTIVE: pinch dilepas

    CURSOR_ACTIVE --> IDLE: kepalan 0,5 dtk atau tangan hilang 1 dtk
    SCROLL_ACTIVE --> IDLE: kepalan 0,5 dtk atau tangan hilang 1 dtk

    IDLE --> FROZEN: shaka 2 dtk atau Ctrl+Alt+F
    FROZEN --> IDLE: shaka 2 dtk atau Ctrl+Alt+F
```

Beberapa mekanisme yang membuatnya andal:

- **Debounce label**: sebuah gestur baru dianggap stabil setelah 3 frame berturut-turut (2 frame untuk pinch agar klik tetap cepat).
- **Toleransi tangan hilang** 0,2 dtk untuk kedipan deteksi; tombol yang sedang ditekan langsung dilepas setelah itu.
- **Kursor dikunci** saat pinch mulai terbentuk dan 0,4 dtk setelah klik, supaya klik dan double-click tidak menggeser target.
- **Scroll mutually exclusive** dengan gerak kursor; scroll memakai *rate control* (kecepatan sebanding offset vertikal dari titik awal pose dua jari, dengan deadzone dan batas maksimum).
- **Freeze** bisa dipicu dari gestur maupun hotkey, dan selalu melepas tombol yang tertekan.

State machine tidak menyentuh OS. Ia hanya menghasilkan `ActionCommand`, sehingga seluruh logikanya diuji otomatis tanpa kamera.

### 3. Dari tangan ke kursor

```text
pusat telapak (0..1) ─► active_region ─► piksel layar ─► One Euro Filter ─► SetCursorPos
```

- **Titik acuan = pusat telapak** (rata-rata pergelangan dan empat pangkal jari), bukan ujung jari, karena lebih stabil saat pinch.
- **`active_region`** (default 0,2–0,8 horizontal, 0,15–0,75 vertikal dari frame) dipetakan ke seluruh layar, jadi tangan tidak perlu menjangkau tepi gambar kamera.
- **One Euro Filter** diterapkan di *piksel layar*, bukan koordinat ternormalisasi, agar parameternya bermakna (piksel per detik). Filter di-reset saat mode berubah atau ada jeda panjang.

### 4. Injeksi input

`InputBackend` adalah antarmuka kecil (`move`, `button`, `scroll`, `screen_size`). Implementasi Windows memakai `ctypes` murni (`SetCursorPos` dan `mouse_event`) tanpa library tambahan di jalur output, dengan `SetProcessDPIAware()` agar koordinat tidak meleset di layar DPI tinggi. Ada juga `DryRunBackend` yang hanya mencatat, aman untuk uji pertama. Platform lain cukup menambah satu implementasi `InputBackend`.

---

## Mulai cepat

### Dari kode sumber (disarankan)

Cocok untuk semua kasus, termasuk bila **Smart App Control** memblokir `.exe`/DLL hasil bundle. Butuh Python 3.10–3.12.

```bat
git clone https://github.com/Ceryann/AeroTouch.git
cd AeroTouch
setup.bat
```

`setup.bat` (sekali saja) membuat `.venv`, memasang dependensi, mengunduh model tangan, lalu menjalankan cek instalasi. Setelah itu:

| Berkas | Fungsi |
|---|---|
| **`jalankan-dryrun.bat`** | Mode uji: hanya preview, **mouse asli tidak disentuh** |
| **`jalankan.bat`** | Mengontrol mouse sungguhan |
| `cek-instalasi.bat` | Diagnosis dependensi dan model |

> **Mulai dari dry-run.** Pastikan label di jendela preview stabil dan benar sebelum menyalakan kontrol mouse sungguhan.

Semua yang dipasang (`.venv`, `models`, `.cache`) berada di dalam folder proyek. **Menghapus folder = menghapus semuanya**; di luar folder hanya Python itu sendiri dan file sementara Windows.

Bila memakai zip unduhan: klik kanan zip → Properties → **Unblock** sebelum diekstrak.

### Perintah manual

```bat
python -m venv .venv && .venv\Scripts\activate
pip install -r requirements.txt
python scripts\download_model.py        :: sekali saja; setelah itu offline
python -m aerotouch --dry-run        :: preview saja
python -m aerotouch                  :: kontrol mouse sungguhan
python -m aerotouch --no-preview     :: ukur latensi tanpa beban jendela preview
python -m aerotouch --presentation  :: mulai di mode presentasi (swipe = slide)
python -m aerotouch --monitor 1      :: kontrol monitor kedua (0 = utama, 1.. = lainnya dari kiri ke kanan)
python -m aerotouch --selfcheck      :: verifikasi dependensi + model tanpa kamera
python -m aerotouch --print-config   :: tampilkan konfigurasi efektif
```

### Kalibrasi dan pengaturan

| Berkas | Fungsi |
|---|---|
| **`kalibrasi.bat`** | Wizard ~1 menit: merekam 25 sampel telapak terbuka, kepalan, pinch telunjuk, dan pinch jari tengah, lalu menurunkan `ext_ratio`, `pinch_on`, `pinch_off` dari tanganmu |
| **`pengaturan.bat`** | Sensitivitas kursor, kecepatan scroll/zoom, balik arah, overlay, jeda input fisik, dan menonaktifkan gestur (klik, klik kanan, scroll, zoom) |

Keduanya menulis **profil JSON lokal** (`%APPDATA%\AeroTouch\profile.json`) yang dimuat otomatis; `--no-profile` mengabaikannya dan `--config` menimpanya. Kalibrasi ini **menyetel ambang classifier heuristik**, bukan melatih model ML. `open_palm`, `fist`, dan `shaka` sengaja tidak bisa dimatikan karena menjadi jalur masuk, keluar, dan pengaman. Pengaturan baru berlaku saat AeroTouch dijalankan ulang.

### Build `.exe` portabel (GitHub Actions)

Workflow `build-windows.yml` menjalankan tes, membangun `AeroTouch.exe` dengan PyInstaller (model sudah terbundel), lalu menjalankan `--selfcheck` pada hasil build.

1. Push ke `main`, buka tab **Actions** → **Build Windows** (±5–10 menit).
2. Unduh artifact **AeroTouch-windows-x64**, ekstrak, jalankan `AeroTouch-DryRun.bat`.
3. Rilis permanen: `git tag v0.1.0 && git push origin v0.1.0` → zip otomatis muncul di **Releases**.

---

## Pengaman

| Cara | Efek |
|---|---|
| `Ctrl` + `Alt` + `F` | Freeze / unfreeze |
| `Ctrl` + `Alt` + `P` | Mode presentasi on/off |
| `Ctrl` + `Alt` + `Q` | Keluar |
| Klik kanan ikon tray | Freeze / lanjut, Pengaturan, Keluar |
| `q` / `ESC` di jendela preview | Keluar |
| `Ctrl` + `C` di terminal | Keluar |
| Gestur shaka 2 dtk | Freeze / unfreeze |

---

## Konfigurasi dan tuning

Semua ambang batas ada di `aerotouch/config.py`. Untuk menimpanya, buat berkas JSON berisi kunci yang ingin diubah lalu jalankan dengan `--config profil.json`. Jendela preview menampilkan angka mentah (`ext i/m/r/p`, `pinch=`, `pinchM=`) untuk membantu tuning.

| Parameter | Default | Efek |
|---|:-:|---|
| `engage_hold_s` | 0,5 | Lama telapak terbuka ditahan untuk masuk mode |
| `exit_hold_s` | 0,5 | Lama kepalan ditahan untuk keluar mode |
| `mode_lost_s` | 1,0 | Tangan hilang selama ini → keluar mode |
| `pinch_on` / `pinch_off` | 0,28 / 0,42 | Ambang masuk / keluar pinch (hysteresis) |
| `pinch_middle_min_ratio` | 0,9 | Jari tengah harus cukup terulur agar dihitung klik kanan |
| `drag_hold_s` | 0,35 | Lama pinch ditahan sebelum kursor ikut bergerak (drag) |
| `post_click_lock_s` | 0,4 | Kunci kursor setelah klik agar double-click tidak meleset |
| `one_euro_min_cutoff` | 1,0 | Naik = lebih responsif, lebih bergetar |
| `one_euro_beta` | 0,02 | Naik = lag saat gerak cepat berkurang |
| `scroll_deadzone` / `scroll_gain` / `scroll_max_rate` | 0,04 / 120 / 30 | Zona mati, penguatan, dan batas kecepatan scroll |
| `scroll_invert` | `false` | Balik arah scroll |
| `active_region` | (0,2 · 0,15 · 0,8 · 0,75) | Area frame yang dipetakan ke seluruh layar |
| `min_confidence` | 0,8 | Keyakinan minimum sebuah label gestur |
| `freeze_hold_s` | 2,0 | Lama shaka ditahan untuk freeze |
| `cursor_sensitivity` | 1,0 | Naik = region aktif mengecil, tangan bergerak lebih sedikit |
| `zoom_gain` / `zoom_deadzone` / `zoom_invert` | 25 / 0,004 / `false` | Kecepatan, zona mati, dan arah zoom |
| `physical_guard` / `physical_guard_s` | `true` / 0,4 | Jeda gestur saat mouse atau keyboard asli dipakai |
| `disabled_gestures` | `[]` | Subset dari `pinch`, `pinch_middle`, `two_finger`, `zoom` |
| `overlay` | `true` | Overlay status (`--no-overlay` untuk menyembunyikan) |
| `tray` | `true` | Ikon system tray; warna = status (`--no-tray` untuk mematikan) |
| `monitor` | 0 | Monitor yang dikontrol: 0 = utama, 1.. = lainnya dari kiri ke kanan |
| `presentation` | `false` | Mulai langsung di mode presentasi |
| `swipe_min_dist` / `swipe_window_s` / `swipe_cooldown_s` | 0,22 / 0,4 / 0,8 | Jarak (lebar frame), jendela waktu, dan jeda swipe |
| `swipe_invert` | `false` | Balik arah swipe |

Urutan tuning yang disarankan: (1) pastikan label benar di `--dry-run`, (2) atur masuk/keluar mode, (3) atur pinch dan drag, (4) atur kehalusan kursor, (5) atur scroll, (6) baca log latensi.

---

## Struktur proyek

```text
AeroTouch/
├── aerotouch/
│   ├── __main__.py          # titik masuk CLI
│   ├── pipeline.py          # menyambung 3 thread + eksekusi aksi
│   ├── capture.py           # thread 1: kamera
│   ├── inference.py         # thread 2: MediaPipe HandLandmarker
│   ├── classifier.py        # landmark → label gestur
│   ├── state_machine.py     # label → ActionCommand (mode kursor)
│   ├── zoom.py              # pinch dua tangan → Ctrl + scroll
│   ├── swipe.py             # swipe horizontal → panah (mode presentasi)
│   ├── guard.py             # deteksi mouse/keyboard asli (jeda gestur)
│   ├── overlay.py           # overlay status always-on-top (tkinter)
│   ├── tray.py              # ikon system tray (pystray, opsional)
│   ├── calibration.py       # wizard kalibrasi + profil pengguna
│   ├── settings.py          # jendela pengaturan
│   ├── cursor_mapper.py     # posisi tangan → piksel layar
│   ├── one_euro.py          # filter penghalus
│   ├── config.py            # semua ambang batas
│   ├── types.py             # kontrak data (LandmarkFrame, GestureEvent, ActionCommand)
│   ├── queues.py            # antrean "yang terbaru menang"
│   ├── metrics.py           # latensi p50 / p95 / p99
│   ├── debug_view.py        # jendela preview
│   ├── selfcheck.py         # verifikasi instalasi
│   └── backends/
│       ├── __init__.py      # InputBackend + DryRunBackend
│       ├── monitors.py      # urutan dan pemilihan monitor
│       ├── windows.py       # injeksi input Windows (ctypes)
│       └── macos.py         # injeksi input macOS (Quartz, belum diverifikasi)
├── tests/                   # tes otomatis tanpa kamera
├── scripts/download_model.py
├── packaging/               # launcher dan petunjuk untuk build .exe
├── .github/workflows/       # build Windows + peta kode otomatis
├── setup.bat · jalankan.bat · jalankan-dryrun.bat · cek-instalasi.bat · kalibrasi.bat · pengaturan.bat
└── requirements.txt
```

Peta kode otomatis (komunitas dan hubungan antarmodul) dibuat oleh workflow `graph.yml` di [`graphify-out/GRAPH_REPORT.md`](graphify-out/GRAPH_REPORT.md).

---

## Keputusan desain

1. **Mode kursor** mencegah false trigger saat tangan sekadar melintas: gestur hanya bekerja setelah telapak terbuka ditahan, dan kepalan ditahan keluar dari mode.
2. **Satu gestur untuk klik, double-click, dan drag.** Tombol kiri turun saat pinch dan naik saat dilepas, persis seperti touchpad. Double-click dibentuk oleh Windows dari dua pinch cepat.
3. **Freeze memakai shaka**, bukan telapak tertutup: telapak tertutup mirip kepalan, dan kepalan sudah dipakai untuk keluar mode.
4. **Titik kursor = pusat telapak**, bukan pergelangan atau ujung jari: lebih stabil saat pinch.
5. **One Euro Filter di ruang piksel**, agar `beta` dan `min_cutoff` bermakna secara fisik.
6. **Scroll rate control**, bukan berbasis delta, sehingga tidak ada masalah "gerakan balik" saat tangan kembali ke posisi awal.
7. **Output mouse via ctypes murni**; `pynput` hanya dipakai untuk hotkey global.
8. **Tombol tidak boleh nyangkut**: setiap jalur keluar (pinch hilang, tangan hilang, freeze, keluar mode, program ditutup) melepas tombol yang sedang tertekan.

---

## Batasan pengukuran latensi

Metrik `frame_total` dan `pinch->click` dihitung sejak `cap.read()` kembali. **Latensi sensor kamera dan driver USB (sering 30–80 ms) serta latensi tampilan layar tidak ikut terukur.** Untuk mengukur latensi end-to-end yang sebenarnya, rekam tangan dan layar sekaligus dengan kamera eksternal (mis. video 240 fps dari ponsel). Log p50/p95/p99 dicetak setiap 100 frame.

---

## Status pengujian

- **Otomatis (124 tes, tanpa kamera):** One Euro Filter, classifier dengan landmark sintetis, state machine (mode kursor, klik, drag, klik kanan, scroll, freeze, pelepasan tombol, jeda input fisik), zoom dua tangan, swipe dan mode presentasi, pemilihan monitor, backend macOS dengan modul Quartz tiruan, logika tray, penurunan ambang kalibrasi, profil dan pengaturan, pemetaan kursor, dan pipeline end-to-end dengan backend dry-run.
- **Manual (sudah dicoba):** kamera, MediaPipe, dan klasifikasi gestur di laptop Windows dalam mode dry-run.
- **Belum pernah dijalankan di perangkat nyata:** injeksi mouse sungguhan (tombol turun/naik, drag, klik kanan), zoom (`keybd_event` Ctrl), swipe dan mode presentasi (`keybd_event` panah, termasuk di PowerPoint/Slides sungguhan), guard input fisik (hook pynput dan deteksi selisih posisi kursor), overlay tkinter (termasuk tembus klik), ikon tray, pemilihan monitor kedua, wizard kalibrasi, dan jendela pengaturan. Logikanya diuji otomatis; lapisan OS dan GUI-nya belum.
- **Backend macOS belum pernah dijalankan di Mac sama sekali.** Izin Aksesibilitas dan Kamera, satuan scroll, dan pilihan modifier zoom (Command) perlu diuji.
- Semua ambang klasifikasi adalah nilai awal dan perlu disesuaikan dengan tangan dan kamera masing-masing.

---

## Rencana

- Verifikasi di perangkat nyata untuk semua butir "belum pernah dijalankan" di atas
- Integrasi aplikasi populer untuk presentasi (PRD fase 3), mis. laser pointer dan penunjuk slide
- Kalibrasi berbasis ML bila penyetelan ambang tidak cukup
