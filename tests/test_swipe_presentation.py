import unittest

from aerotouch.backends import DryRunBackend
from aerotouch.config import Config
from aerotouch.overlay import OverlayStatus, describe
from aerotouch.pipeline import Pipeline
from aerotouch.swipe import SwipeDetector
from aerotouch.types import OPEN_PALM, PINCH, LandmarkFrame
from tests.synth import ev, make_hand

FPS = 30


def sweep(det, x0, x1, frames, y=0.5, t0=0.0, label=OPEN_PALM, enabled=True):
    out = []
    for i in range(frames):
        x = x0 + (x1 - x0) * i / (frames - 1)
        out += det.update(ev(label, palm=(x, y), t=t0 + i / FPS), t0 + i / FPS, enabled)
    return [c.params["name"] for c in out if c.action == "key"], t0 + frames / FPS


class SwipeTests(unittest.TestCase):
    def test_right_and_left(self):
        self.assertEqual(sweep(SwipeDetector(Config()), 0.3, 0.6, 8)[0], ["right"])
        self.assertEqual(sweep(SwipeDetector(Config()), 0.6, 0.3, 8)[0], ["left"])

    def test_invert(self):
        self.assertEqual(sweep(SwipeDetector(Config(swipe_invert=True)), 0.3, 0.6, 8)[0], ["left"])

    def test_slow_drift_is_not_a_swipe(self):
        self.assertEqual(sweep(SwipeDetector(Config()), 0.3, 0.6, 60)[0], [])

    def test_short_move_is_not_a_swipe(self):
        self.assertEqual(sweep(SwipeDetector(Config()), 0.45, 0.55, 6)[0], [])

    def test_vertical_move_is_not_a_swipe(self):
        det = SwipeDetector(Config())
        out = []
        for i in range(8):                                  # diagonal curam: vertikal mendominasi
            t = i / FPS
            out += det.update(ev(OPEN_PALM, palm=(0.3 + 0.04 * i, 0.2 + 0.08 * i), t=t), t, True)
        self.assertEqual(out, [])

    def test_return_stroke_inside_cooldown_is_ignored(self):
        det = SwipeDetector(Config())
        first, t = sweep(det, 0.3, 0.6, 8)
        back, t = sweep(det, 0.6, 0.3, 8, t0=t)             # < swipe_cooldown_s
        later, _ = sweep(det, 0.6, 0.3, 8, t0=t + 1.0)
        self.assertEqual((first, back, later), (["right"], [], ["left"]))

    def test_only_with_open_palm_and_when_enabled(self):
        self.assertEqual(sweep(SwipeDetector(Config()), 0.3, 0.6, 8, label=PINCH)[0], [])
        self.assertEqual(sweep(SwipeDetector(Config()), 0.3, 0.6, 8, enabled=False)[0], [])

    def test_hand_lost_clears_history(self):
        det = SwipeDetector(Config())
        for i in range(4):
            det.update(ev(OPEN_PALM, palm=(0.3 + 0.03 * i, 0.5), t=i / FPS), i / FPS, True)
        det.update(None, 4 / FPS, True)
        out = det.update(ev(OPEN_PALM, palm=(0.6, 0.5), t=5 / FPS), 5 / FPS, True)
        self.assertEqual(out, [])


class PresentationPipelineTests(unittest.TestCase):
    def feed(self, p, hand, k, t0):
        for i in range(k):
            t = t0 + i / FPS
            p.process(LandmarkFrame(int(t * 1000), [hand], ["Right"], t_capture=t, t_landmarks=t))
        return t0 + k / FPS

    def engaged(self, **cfg):
        be = DryRunBackend()
        p = Pipeline(Config(preview=False, **cfg), be)
        t = self.feed(p, make_hand(), 25, 0.0)
        return be, p, t

    def sweep_hands(self, p, t, dx0, dx1, frames=9):
        for i in range(frames):
            self.feed(p, make_hand(dx=dx0 + (dx1 - dx0) * i / (frames - 1)), 1, t)
            t += 1 / FPS
        return t

    def test_swipe_sends_arrow_keys_and_locks_cursor(self):
        be, p, t = self.engaged()
        p.toggle_presentation()
        n = len(be.calls)
        t = self.sweep_hands(p, t, -0.15, 0.15)
        self.assertIn(("key", "right"), be.calls[n:])
        self.assertEqual([c for c in be.calls[n:] if c[0] == "move"], [])
        t = self.feed(p, make_hand(dx=0.15), 40, t)         # diam: tanpa kursor, tanpa key
        t = self.sweep_hands(p, t, 0.15, -0.15)
        self.assertEqual([c[1] for c in be.calls[n:] if c[0] == "key"], ["right", "left"])

    def test_no_swipe_outside_presentation(self):
        be, p, t = self.engaged()
        self.sweep_hands(p, t, -0.15, 0.15)
        self.assertEqual([c for c in be.calls if c[0] == "key"], [])
        self.assertTrue([c for c in be.calls if c[0] == "move"])

    def test_pinch_ignored_in_presentation(self):
        be, p, t = self.engaged()
        p.toggle_presentation()
        self.feed(p, make_hand(pinch=True), 15, t)
        self.assertEqual([c for c in be.calls if c[0] in ("down", "click")], [])

    def test_swipe_needs_engaged_mode(self):
        be = DryRunBackend()
        p = Pipeline(Config(preview=False, presentation=True), be)   # belum masuk mode (telapak belum ditahan)
        self.sweep_hands(p, 0.0, -0.15, 0.15)
        self.assertEqual([c for c in be.calls if c[0] == "key"], [])

    def test_toggle_and_status(self):
        p = Pipeline(Config(preview=False), DryRunBackend())
        self.assertFalse(p.presentation)
        p.toggle_presentation()
        self.assertTrue(p.current_status().presentation)
        p.toggle_presentation()
        self.assertFalse(p.presentation)
        self.assertTrue(Pipeline(Config(preview=False, presentation=True), DryRunBackend()).presentation)

    def test_overlay_text(self):
        on = lambda state: describe(OverlayStatus(state=state, camera="ok", presentation=True))[0]
        self.assertEqual(on("CURSOR_ACTIVE"), "PRESENTASI")
        self.assertEqual(on("IDLE"), "SIAGA (presentasi)")
        self.assertEqual(describe(OverlayStatus(state="FROZEN", camera="ok", presentation=True))[0], "FREEZE")


if __name__ == "__main__":
    unittest.main()
