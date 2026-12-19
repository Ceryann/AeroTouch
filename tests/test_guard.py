import unittest

from aerotouch.backends import DryRunBackend
from aerotouch.config import Config
from aerotouch.guard import PhysicalInputGuard
from aerotouch.pipeline import Pipeline
from aerotouch.state_machine import State
from aerotouch.types import OPEN_PALM, PINCH, SHAKA, LandmarkFrame
from tests.synth import make_hand
from tests.test_state_machine import FPS, Driver


class GuardStateMachineTests(unittest.TestCase):
    def test_physical_input_releases_button_and_exits_mode(self):
        d = Driver().engage()
        d.feed(PINCH, 20)                                   # drag: tombol kiri tertekan
        self.assertEqual(d.sm.state, State.DRAG_ACTIVE)
        d.sm.request_physical_guard()
        d.feed(PINCH, 1)
        self.assertEqual(d.count("mouse_up"), 1)
        self.assertEqual(d.sm.state, State.IDLE)
        self.assertEqual([c.params["on"] for c in d.cmds if c.action == "mode"], [True, False])

    def test_output_paused_for_guard_duration_then_needs_reengage(self):
        cfg = Config()
        d = Driver(cfg).engage()
        d.sm.request_physical_guard()
        out = d.feed(OPEN_PALM, int(cfg.physical_guard_s * FPS) - 1)
        self.assertEqual([c.action for c in out], ["mode"])  # hanya penutupan mode di frame pertama; sisanya hening
        self.assertEqual([c.params["on"] for c in d.cmds if c.action == "mode"], [True, False])
        self.assertEqual(d.count("cursor_target", out), 0)
        self.assertEqual(d.sm.state, State.IDLE)
        out = d.feed(OPEN_PALM, 20)                         # telapak masih terbuka: masuk mode lagi
        self.assertEqual(d.sm.state, State.CURSOR_ACTIVE)

    def test_gestures_during_guard_are_ignored(self):
        d = Driver().engage()
        d.sm.request_physical_guard()
        d.feed(OPEN_PALM, 1)
        out = d.feed(PINCH, 8)                              # < physical_guard_s (0.4 s)
        self.assertEqual(d.count("mouse_down", out), 0)

    def test_guard_while_idle_blocks_engage_briefly(self):
        cfg = Config(engage_hold_s=0.1, physical_guard_s=0.5)
        d = Driver(cfg)
        d.feed(OPEN_PALM, 3)
        d.sm.request_physical_guard()
        d.feed(OPEN_PALM, 10)                               # 0.33 s < guard
        self.assertEqual(d.sm.state, State.IDLE)
        d.feed(OPEN_PALM, 10)
        self.assertEqual(d.sm.state, State.CURSOR_ACTIVE)

    def test_freeze_gesture_still_works_during_guard(self):
        d = Driver()
        d.sm.request_physical_guard()
        d.feed(SHAKA, int(2.5 * FPS))
        self.assertEqual(d.sm.state, State.FROZEN)

    def test_guard_ignored_when_frozen(self):
        d = Driver()
        d.sm.request_freeze_toggle()
        d.feed(OPEN_PALM, 1)
        d.sm.request_physical_guard()
        out = d.feed(OPEN_PALM, 1)
        self.assertEqual(d.sm.state, State.FROZEN)
        self.assertEqual(len(out), 0)


class _MovedOnce(DryRunBackend):
    injects_input = True

    def __init__(self):
        super().__init__()
        self.moved = True

    def physical_cursor_moved(self, tol):
        m, self.moved = self.moved, False
        return m


class GuardObjectTests(unittest.TestCase):
    def test_notify_calls_back(self):
        hits = []
        g = PhysicalInputGuard(Config(), lambda: hits.append(1))
        g.notify(); g.notify()
        self.assertEqual((len(hits), g.count), (2, 2))

    def test_poll_notifies_only_when_cursor_moved(self):
        hits = []
        g = PhysicalInputGuard(Config(), lambda: hits.append(1))
        be = _MovedOnce()
        g.poll(be); g.poll(be)
        self.assertEqual(len(hits), 1)

    def test_poll_skipped_for_dry_run_or_disabled(self):
        hits = []
        g = PhysicalInputGuard(Config(), lambda: hits.append(1))
        g.poll(DryRunBackend())
        g2 = PhysicalInputGuard(Config(physical_guard=False), lambda: hits.append(1))
        g2.poll(_MovedOnce())
        self.assertEqual(hits, [])


class GuardPipelineTests(unittest.TestCase):
    def feed(self, p, hand, k, t0):
        for i in range(k):
            t = t0 + i / 30
            p.process(LandmarkFrame(int(t * 1000), [hand], ["Right"], t_capture=t, t_landmarks=t))
        return t0 + k / 30

    def test_physical_move_stops_cursor_output(self):
        be = _MovedOnce()
        be.moved = False
        p = Pipeline(Config(preview=False), be)
        t = self.feed(p, make_hand(), 25, 0.0)               # masuk mode
        self.assertTrue([c for c in be.calls if c[0] == "move"])
        be.moved = True                                      # mouse asli digeser
        n = len(be.calls)
        self.feed(p, make_hand(), 8, t)                      # < 0.4 s
        self.assertEqual([c for c in be.calls[n:] if c[0] == "move"], [])
        self.assertEqual(p.sm.state, State.IDLE)


if __name__ == "__main__":
    unittest.main()
