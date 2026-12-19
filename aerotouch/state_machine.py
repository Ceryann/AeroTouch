"""State machine gestur -> perintah abstrak (ActionCommand).

Semua waktu `t` adalah detik (perf_counter) saat frame ditangkap, sehingga logika
deterministik dan bisa diuji tanpa kamera.

Model "mode kursor" (seperti touchpad):
  * Di luar mode (IDLE) semua gestur DIABAIKAN, kecuali:
      - telapak terbuka yang ditahan `engage_hold_s`  -> masuk mode kursor
      - shaka yang ditahan `freeze_hold_s`            -> freeze/unfreeze (pengaman, selalu aktif)
  * Di dalam mode:
      - telapak terbuka  : kursor bergerak           (CURSOR_ACTIVE)
      - pinch telunjuk   : tombol kiri ditekan saat pinch, dilepas saat pinch dilepas
                           (CLICK_PENDING); ditahan `drag_hold_s` -> kursor ikut bergerak
                           = drag (DRAG_ACTIVE). Dua pinch cepat = double-click (digabung OS).
      - pinch ibu jari + jari tengah : klik kanan satu kali (RIGHT_WAIT)
      - dua jari naik/turun : scroll rate control    (SCROLL_ACTIVE)
      - kepalan ditahan `exit_hold_s`, atau tangan hilang `mode_lost_s` -> keluar mode (IDLE)
  * Pose yang tidak dikenali di dalam mode ditahan saja (tidak keluar mode, tidak ada output).
  * Tombol yang sedang tertekan SELALU dilepas bila pinch hilang, tangan hilang, atau freeze.
  * Input fisik (mouse/keyboard asli, FR-12): tombol dilepas, mode kursor ditutup (IDLE), dan
    semua output gestur dijeda `physical_guard_s`. Freeze (shaka/hotkey) tetap aktif saat jeda.
"""
from __future__ import annotations

import enum
import math
import threading
from typing import Optional

from .config import Config
from .types import (FIST, NONE, OPEN_PALM, PINCH, PINCH_MIDDLE, SHAKA, TWO_FINGER,
                    ActionCommand, GestureEvent)


class State(enum.Enum):
    IDLE = "IDLE"
    CURSOR_ACTIVE = "CURSOR_ACTIVE"
    CLICK_PENDING = "CLICK_PENDING"   # tombol kiri tertekan; klik biasa atau awal drag
    DRAG_ACTIVE = "DRAG_ACTIVE"       # tombol kiri tertekan + kursor mengikuti tangan
    RIGHT_WAIT = "RIGHT_WAIT"         # klik kanan sudah dikirim; tunggu pinch dilepas
    SCROLL_ACTIVE = "SCROLL_ACTIVE"
    FROZEN = "FROZEN"


def _ms(t: float) -> int:
    return int(t * 1000)


class GestureStateMachine:
    def __init__(self, cfg: Config):
        self.cfg = cfg
        self.state = State.IDLE
        # debouncer label
        self._stable = NONE
        self._stable_since = 0.0   # waktu capture frame PERTAMA dari label stabil saat ini
        self._cand: Optional[str] = None
        self._cand_n = 0
        self._cand_t0 = 0.0
        self._last_seen: Optional[float] = None
        # freeze
        self._shaka_t0: Optional[float] = None
        self._shaka_latched = False
        self._toggle_request = threading.Event()  # diset dari thread hotkey
        self._guard_request = threading.Event()   # diset dari thread listener input fisik
        self._guard_until = -1e9
        # klik / drag / scroll
        self._click_t = -1e9       # waktu klik terakhir selesai -> kursor dikunci sebentar
        self._down_t = 0.0
        self._btn_down = False
        self._scroll_anchor: Optional[float] = None
        self._scroll_prev_t = 0.0

    # ---- API ----
    def request_freeze_toggle(self) -> None:
        """Aman dipanggil dari thread lain (mis. hotkey)."""
        self._toggle_request.set()

    def request_physical_guard(self) -> None:
        """Aman dipanggil dari thread lain: ada input fisik (mouse/keyboard asli)."""
        self._guard_request.set()

    def guard_active(self, t: float) -> bool:
        return t < self._guard_until

    @property
    def stable_label(self) -> str:
        return self._stable

    @property
    def engaged(self) -> bool:
        return self.state not in (State.IDLE, State.FROZEN)

    def update(self, event: Optional[GestureEvent], t: float) -> list[ActionCommand]:
        cmds: list[ActionCommand] = []
        if self._toggle_request.is_set():
            self._toggle_request.clear()
            self._set_frozen(self.state != State.FROZEN, t, cmds)
        if self._guard_request.is_set():
            self._guard_request.clear()
            if self.state != State.FROZEN:
                self._begin_guard(t, cmds)

        if event is None:
            if self._last_seen is not None and t - self._last_seen < self.cfg.lost_grace_s:
                return cmds  # tangan hilang sesaat: tahan keadaan
            self._force_stable(NONE, t)
        else:
            self._last_seen = t
            self._stabilize(event.label, t)

        self._update_freeze_gesture(t, cmds)
        if self.state == State.FROZEN or t < self._guard_until:
            return cmds
        self._step(event, t, cmds)
        return cmds

    # ---- debouncer ----
    def _stabilize(self, raw: str, t: float) -> None:
        if raw == self._stable:
            self._cand, self._cand_n = None, 0
            return
        if raw != self._cand:
            self._cand, self._cand_n, self._cand_t0 = raw, 1, t
        else:
            self._cand_n += 1
        need = self.cfg.pinch_confirm_frames if raw in (PINCH, PINCH_MIDDLE) else self.cfg.confirm_frames
        if self._cand_n >= need:
            self._stable, self._stable_since = raw, self._cand_t0
            self._cand, self._cand_n = None, 0

    def _force_stable(self, label: str, t: float) -> None:
        if self._stable != label:
            self._stable, self._stable_since = label, t
        self._cand, self._cand_n = None, 0

    # ---- freeze ----
    def _update_freeze_gesture(self, t: float, cmds: list[ActionCommand]) -> None:
        if self._stable != SHAKA:
            self._shaka_t0, self._shaka_latched = None, False
            return
        if self._shaka_t0 is None:
            self._shaka_t0 = t
        if not self._shaka_latched and t - self._shaka_t0 >= self.cfg.freeze_hold_s:
            self._shaka_latched = True  # satu toggle per tahanan
            self._set_frozen(self.state != State.FROZEN, t, cmds)

    def _set_frozen(self, on: bool, t: float, cmds: list[ActionCommand]) -> None:
        self._release_button(t, cmds)
        self._reset_scroll()
        self.state = State.FROZEN if on else State.IDLE
        cmds.append(ActionCommand("freeze", {"on": on}, _ms(t)))

    def _begin_guard(self, t: float, cmds: list[ActionCommand]) -> None:
        self._release_button(t, cmds)
        self._reset_scroll()
        if self.engaged:
            self.state = State.IDLE
            cmds.append(ActionCommand("mode", {"on": False}, _ms(t)))
        self._guard_until = t + self.cfg.physical_guard_s

    # ---- helper ----
    def _release_button(self, t: float, cmds: list[ActionCommand]) -> None:
        if self._btn_down:
            self._btn_down = False
            cmds.append(ActionCommand("mouse_up", {"button": "left"}, _ms(t)))

    def _reset_scroll(self) -> None:
        self._scroll_anchor = None

    @staticmethod
    def _engaged_state_for(label: str) -> State:
        return State.SCROLL_ACTIVE if label == TWO_FINGER else State.CURSOR_ACTIVE

    def _enter(self, new: State, t: float, cmds: list[ActionCommand]) -> None:
        if new == self.state:
            return
        if new == State.CURSOR_ACTIVE:
            cmds.append(ActionCommand("reset_smoothing", {}, _ms(t)))  # PRD §10.6
        self._reset_scroll()
        self.state = new

    def _engage(self, t: float, cmds: list[ActionCommand]) -> None:
        self._reset_scroll()
        self.state = State.CURSOR_ACTIVE
        cmds.append(ActionCommand("mode", {"on": True}, _ms(t)))
        cmds.append(ActionCommand("reset_smoothing", {}, _ms(t)))

    def _exit_mode(self, t: float, cmds: list[ActionCommand]) -> None:
        self._release_button(t, cmds)
        self._reset_scroll()
        self.state = State.IDLE
        cmds.append(ActionCommand("mode", {"on": False}, _ms(t)))

    # ---- transisi ----
    def _step(self, event: Optional[GestureEvent], t: float, cmds: list[ActionCommand]) -> None:
        lab, s, cfg = self._stable, self.state, self.cfg

        if s == State.IDLE:
            # satu-satunya jalan masuk: telapak terbuka yang ditahan (gestur lain diabaikan)
            if lab == OPEN_PALM and t - self._stable_since >= cfg.engage_hold_s:
                self._engage(t, cmds)
            return

        # --- tombol kiri sedang tertekan: pinch menentukan segalanya ---
        if s == State.CLICK_PENDING:
            if lab != PINCH:
                self._end_press(lab, t, cmds, was_drag=False)
            elif t - self._down_t >= cfg.drag_hold_s:
                self.state = State.DRAG_ACTIVE
                self._emit_cursor(event, t, cmds, dragging=True)
            return
        if s == State.DRAG_ACTIVE:
            if lab != PINCH:
                self._end_press(lab, t, cmds, was_drag=True)
            else:
                self._emit_cursor(event, t, cmds, dragging=True)
            return

        # --- di dalam mode, tanpa tombol tertahan: syarat keluar ---
        if event is None and self._last_seen is not None and t - self._last_seen >= cfg.mode_lost_s:
            self._exit_mode(t, cmds)
            return
        if lab == FIST and t - self._stable_since >= cfg.exit_hold_s:
            self._exit_mode(t, cmds)
            return

        if s == State.RIGHT_WAIT:
            if lab != PINCH_MIDDLE and t - self._click_t >= cfg.click_debounce_s:
                self._enter(self._engaged_state_for(lab), t, cmds)
            return

        if s == State.CURSOR_ACTIVE:
            if lab == PINCH:
                self._btn_down, self._down_t = True, t
                self.state = State.CLICK_PENDING
                cmds.append(ActionCommand(
                    "mouse_down", {"button": "left", "t_origin": self._stable_since}, _ms(t)))
            elif lab == PINCH_MIDDLE:
                self._click_t = t
                self.state = State.RIGHT_WAIT
                cmds.append(ActionCommand(
                    "click", {"button": "right", "t_origin": self._stable_since}, _ms(t)))
            elif lab == TWO_FINGER:
                self._enter(State.SCROLL_ACTIVE, t, cmds)
            elif lab == OPEN_PALM:
                self._emit_cursor(event, t, cmds)
            return  # pose lain (NONE/SHAKA/FIST belum cukup lama): tahan, tanpa output

        if s == State.SCROLL_ACTIVE:
            if lab == TWO_FINGER:
                self._emit_scroll(event, t, cmds)
            else:
                self._reset_scroll()  # anchor baru saat dua jari kembali
                if lab == OPEN_PALM:
                    self._enter(State.CURSOR_ACTIVE, t, cmds)

    def _end_press(self, lab: str, t: float, cmds: list[ActionCommand], was_drag: bool) -> None:
        self._release_button(t, cmds)
        # kursor dikunci sebentar setelah KLIK (bukan drag) agar double-click tidak meleset
        self._click_t = -1e9 if was_drag else t
        self._enter(self._engaged_state_for(lab), t, cmds)

    def _emit_cursor(self, event: Optional[GestureEvent], t: float, cmds: list[ActionCommand],
                     dragging: bool = False) -> None:
        if event is None:
            return
        if not dragging:
            if t - self._click_t < self.cfg.post_click_lock_s:
                return
            if event.label in (PINCH, PINCH_MIDDLE):  # pinch sedang terbentuk: jangan geser kursor
                return
        md = event.metadata
        cmds.append(ActionCommand("cursor_target", {"x": md["palm_x"], "y": md["palm_y"], "t": t}, _ms(t)))

    def _emit_scroll(self, event: Optional[GestureEvent], t: float, cmds: list[ActionCommand]) -> None:
        """Rate control: kecepatan scroll sebanding offset vertikal dari titik awal pose dua jari."""
        if event is None:
            return
        y = event.metadata["scroll_y"]
        if self._scroll_anchor is None:
            self._scroll_anchor, self._scroll_prev_t = y, t
            return
        dt = min(max(t - self._scroll_prev_t, 0.0), 0.1)
        self._scroll_prev_t = t
        off = self._scroll_anchor - y  # tangan naik => positif => scroll naik
        if self.cfg.scroll_invert:
            off = -off
        mag = abs(off) - self.cfg.scroll_deadzone
        if mag <= 0:
            return
        rate = min(mag * self.cfg.scroll_gain, self.cfg.scroll_max_rate)  # notch/detik
        cmds.append(ActionCommand("scroll", {"notches": math.copysign(rate * dt, off)}, _ms(t)))
