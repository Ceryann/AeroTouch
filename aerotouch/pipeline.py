"""Wiring tiga thread (PRD §9.2): capture -> inference -> control loop (thread utama)."""
from __future__ import annotations

import dataclasses
import logging
import queue
import threading
import time

from .backends import InputBackend
from .classifier import HeuristicClassifier
from .config import Config
from .cursor_mapper import CursorMapper
from .guard import PhysicalInputGuard
from .metrics import LatencyStats
from .overlay import OverlayStatus
from .state_machine import GestureStateMachine
from .swipe import SwipeDetector
from .types import (NONE, PINCH, PINCH_MIDDLE, TWO_FINGER, ActionCommand, GestureEvent,
                    LandmarkFrame)
from .zoom import ZoomGesture

log = logging.getLogger(__name__)


class Pipeline:
    def __init__(self, cfg: Config, backend: InputBackend):
        self.cfg, self.backend = cfg, backend
        self.stop = threading.Event()
        self.frame_q: queue.Queue = queue.Queue(maxsize=1)
        self.landmark_q: queue.Queue = queue.Queue(maxsize=1)
        sw, sh = backend.screen_size()
        self.classifier = HeuristicClassifier(cfg)
        self.sm = GestureStateMachine(cfg)
        self.mapper = CursorMapper(cfg, sw, sh)
        self.zoom = ZoomGesture(cfg)
        self.swipe = SwipeDetector(cfg)
        self._presentation = threading.Event()
        if cfg.presentation:
            self._presentation.set()
        self.guard = PhysicalInputGuard(cfg, self.sm.request_physical_guard)
        self.stats = LatencyStats()
        self.last_event = None
        self._got_frame = False
        self._camera_error = False

    @property
    def presentation(self) -> bool:
        return self._presentation.is_set()

    def toggle_presentation(self) -> None:
        """Aman dipanggil dari thread lain (hotkey / tray)."""
        if self._presentation.is_set():
            self._presentation.clear()
        else:
            self._presentation.set()
        log.info("MODE PRESENTASI %s", "AKTIF (swipe = slide, kursor dikunci)" if self.presentation else "nonaktif")

    def _classify_all(self, lf: LandmarkFrame) -> list[GestureEvent]:
        hands = lf.hands[:2]
        if len(hands) == 1:
            ids = ["0"]
        else:  # dua tangan: pakai handedness bila unik agar hysteresis pinch tidak tertukar
            names = lf.handedness[:2]
            ids = names if len(names) == len(hands) and len(set(names)) == len(hands) else [str(i) for i in range(len(hands))]
        return [self.classifier.classify(h, lf.timestamp_ms, hand_id=hid) for h, hid in zip(hands, ids)]

    # ---- satu frame: klasifikasi -> state machine -> eksekusi ----
    def process(self, lf: LandmarkFrame) -> float:
        self._got_frame = True
        t0 = time.perf_counter()
        events = self._classify_all(lf)
        event = events[0] if events else None
        self.last_event = event
        t1 = time.perf_counter()
        # Dua tangan terlihat = mode zoom: aksi satu tangan dijeda (label dianggap NONE) supaya
        # pinch yang sedang terbentuk tidak menjadi klik. Mati bila zoom dinonaktifkan.
        pres = self.presentation
        two_hands = self.cfg.zoom_available and len(events) >= 2 and not pres
        sm_event = dataclasses.replace(event, label=NONE) if (two_hands and event) else event
        if pres and event and event.label in (PINCH, PINCH_MIDDLE, TWO_FINGER):
            sm_event = dataclasses.replace(event, label=NONE)  # presentasi: tanpa klik/scroll tak sengaja
        self.guard.poll(self.backend)
        cmds = self.sm.update(sm_event, lf.t_capture)
        if pres:
            cmds = [c for c in cmds if c.action != "cursor_target"]  # kursor dikunci selama presentasi
        cmds += self.zoom.update(events if two_hands else [], lf.t_capture, self.sm.engaged)
        cmds += self.swipe.update(event, lf.t_capture, pres and self.sm.engaged)
        t2 = time.perf_counter()
        self._execute(cmds)
        t3 = time.perf_counter()

        total_ms = (t3 - lf.t_capture) * 1000
        if lf.t_landmarks:
            self.stats.record("capture->landmarks", (lf.t_landmarks - lf.t_capture) * 1000)
        self.stats.record("classify+state", (t2 - t0) * 1000)
        self.stats.record("execute", (t3 - t2) * 1000)
        self.stats.record("frame_total", total_ms)
        for c in cmds:
            if c.action in ("click", "mouse_down"):  # latensi dari frame PERTAMA pinch (termasuk debounce)
                self.stats.record("pinch->click", (t3 - c.params["t_origin"]) * 1000)
        self.stats.tick()
        return total_ms

    def _execute(self, cmds: list[ActionCommand]) -> None:
        for c in cmds:
            a, p = c.action, c.params
            if a == "cursor_target":
                self.backend.move(*self.mapper.map(p["x"], p["y"], p["t"]))
            elif a == "reset_smoothing":
                self.mapper.reset()
            elif a == "mouse_down":
                self.backend.button(p["button"], True)
                log.info("MOUSE DOWN %s", p["button"])
            elif a == "mouse_up":
                self.backend.button(p["button"], False)
                log.info("MOUSE UP %s", p["button"])
            elif a == "click":
                self.backend.click(p["button"])
                log.info("CLICK %s", p["button"])
            elif a == "scroll":
                self.backend.scroll(p["notches"])
            elif a == "zoom":
                self.backend.zoom(p["notches"])
            elif a == "key":
                self.backend.tap_key(p["name"])
                log.info("KEY %s", p["name"])
            elif a == "mode":
                log.info("MODE KURSOR %s", "AKTIF" if p["on"] else "nonaktif (gestur diabaikan)")
            elif a == "freeze":
                log.warning("FREEZE %s", "AKTIF (input gestur dihentikan)" if p["on"] else "dilepas")

    def current_status(self) -> OverlayStatus:
        """Dibaca thread overlay; hanya membaca atribut sederhana."""
        camera = "error" if self._camera_error else ("ok" if self._got_frame else "waiting")
        return OverlayStatus(state=self.sm.state.value, gesture=self.sm.stable_label, camera=camera,
                             zoom=self.zoom.active, guard=self.sm.guard_active(time.perf_counter()),
                             presentation=self.presentation)

    # ---- siklus hidup ----
    def run(self) -> None:
        from .capture import CaptureThread
        from .inference import InferenceThread

        # InferenceThread dibuat di thread utama agar error model/mediapipe langsung terlihat.
        inf = InferenceThread(self.cfg, self.frame_q, self.landmark_q, self.stop)
        cap = CaptureThread(self.cfg, self.frame_q, self.stop)
        hotkeys = self._start_hotkeys()
        self.guard.start(self.backend)
        overlay = None
        if self.cfg.overlay:
            from .overlay import StatusOverlay
            overlay = StatusOverlay(self.current_status, self.stop)
            overlay.start()
        if self.cfg.tray:
            from .tray import StatusTray
            StatusTray(self.current_status, self.sm.request_freeze_toggle, self.stop,
                       self.toggle_presentation).start()
        cap.start()
        inf.start()
        log.info("Berjalan. Masuk mode kursor: tahan telapak terbuka %.1f dtk. Freeze: %s | Keluar: %s%s",
                 self.cfg.engage_hold_s, self.cfg.hotkey_freeze, self.cfg.hotkey_quit,
                 " | q/ESC di jendela preview" if self.cfg.preview else " | Ctrl+C")
        try:
            while not self.stop.is_set():
                try:
                    lf = self.landmark_q.get(timeout=0.1)
                except queue.Empty:
                    continue
                total_ms = self.process(lf)
                if self.cfg.preview and lf.frame_bgr is not None:
                    from .debug_view import draw
                    key = draw(lf, self.last_event, self.sm.state.value, self.sm.stable_label,
                               self.cfg, total_ms)
                    if key in (27, ord("q")):
                        break
        except KeyboardInterrupt:
            pass
        finally:
            self._camera_error = bool(cap.error)
            self.stop.set()
            if hotkeys:
                hotkeys.stop()
            self.guard.stop()
            cap.join(timeout=1.0)
            inf.join(timeout=1.0)
            self.backend.close()  # melepas tombol mouse yang masih tertekan
            if self.cfg.preview:
                import cv2
                cv2.destroyAllWindows()
            self.stats.report()
        if cap.error:
            raise RuntimeError(cap.error)

    def _start_hotkeys(self):
        try:
            from pynput import keyboard
        except Exception as exc:  # pragma: no cover
            log.warning("pynput tidak tersedia, hotkey nonaktif: %s", exc)
            return None
        hk = keyboard.GlobalHotKeys({
            self.cfg.hotkey_freeze: self.sm.request_freeze_toggle,
            self.cfg.hotkey_presentation: self.toggle_presentation,
            self.cfg.hotkey_quit: self.stop.set,
        })
        hk.start()
        return hk
