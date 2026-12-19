import unittest

from aerotouch.backends import DryRunBackend
from aerotouch.config import Config
from aerotouch.pipeline import Pipeline
from aerotouch.types import OPEN_PALM, PINCH, LandmarkFrame
from aerotouch.zoom import ZoomGesture
from tests.synth import ev, make_hand


def pair(gap, label=PINCH, y=0.5, t=0.0):
    """Dua event pinch dengan jarak horizontal `gap` (satuan lebar frame)."""
    return [ev(label, pinch_xy=(0.5 - gap / 2, y), t=t, hand_id="Left"),
            ev(label, pinch_xy=(0.5 + gap / 2, y), t=t, hand_id="Right")]


def run(z, gaps, enabled=True, label=PINCH):
    out = []
    for i, g in enumerate(gaps):
        out += z.update(pair(g, label), i / 30, enabled)
    return [c.params["notches"] for c in out if c.action == "zoom"]


class ZoomTests(unittest.TestCase):
    def test_spreading_hands_zooms_in(self):
        n = run(ZoomGesture(Config()), [0.2 + 0.01 * i for i in range(30)])
        self.assertTrue(n and all(x > 0 for x in n))
        self.assertGreater(sum(n), 3)

    def test_closing_hands_zooms_out(self):
        n = run(ZoomGesture(Config()), [0.6 - 0.01 * i for i in range(30)])
        self.assertTrue(n and all(x < 0 for x in n))

    def test_invert(self):
        n = run(ZoomGesture(Config(zoom_invert=True)), [0.2 + 0.01 * i for i in range(30)])
        self.assertTrue(n and all(x < 0 for x in n))

    def test_needs_confirm_frames_before_active(self):
        z = ZoomGesture(Config())
        run(z, [0.2, 0.22])                                  # 2 frame < zoom_confirm_frames
        self.assertFalse(z.active)
        run(z, [0.24, 0.26, 0.28])
        self.assertTrue(z.active)

    def test_jitter_in_deadzone_gives_no_output(self):
        gaps = [0.3 + (0.001 if i % 2 else -0.001) for i in range(40)]
        self.assertEqual(run(ZoomGesture(Config()), gaps), [])

    def test_notches_are_whole_and_capped(self):
        cfg = Config()
        n = run(ZoomGesture(cfg), [0.1 + 0.2 * i for i in range(10)])    # lompatan besar
        self.assertTrue(n)
        self.assertTrue(all(float(x).is_integer() and abs(x) <= cfg.zoom_max_notches for x in n))

    def test_requires_both_hands_pinching(self):
        self.assertEqual(run(ZoomGesture(Config()), [0.2 + 0.01 * i for i in range(30)], label=OPEN_PALM), [])

    def test_disabled_outside_mode_or_by_config(self):
        gaps = [0.2 + 0.01 * i for i in range(30)]
        self.assertEqual(run(ZoomGesture(Config()), gaps, enabled=False), [])
        self.assertEqual(run(ZoomGesture(Config(disabled_gestures=("zoom",))), gaps), [])
        self.assertEqual(run(ZoomGesture(Config(zoom_enabled=False)), gaps), [])
        self.assertEqual(run(ZoomGesture(Config(num_hands=1)), gaps), [])

    def test_release_resets_and_new_session_starts_without_jump(self):
        z = ZoomGesture(Config())
        run(z, [0.2 + 0.01 * i for i in range(10)])
        for i in range(4):
            z.update([pair(0.3)[0]], 1 + i / 30, True)      # satu tangan: lepas
        self.assertFalse(z.active)
        n = run(z, [0.8] * 10)                               # sesi baru, jarak jauh berbeda: tanpa lompatan
        self.assertEqual(n, [])


class ZoomPipelineTests(unittest.TestCase):
    def frame(self, p, hands, t):
        p.process(LandmarkFrame(int(t * 1000), hands, ["Left", "Right"][:len(hands)], t_capture=t, t_landmarks=t))

    def test_two_hand_pinch_zooms_without_clicking(self):
        be = DryRunBackend()
        p = Pipeline(Config(preview=False), be)
        t = 0.0
        for _ in range(25):                                  # masuk mode kursor dengan satu tangan
            self.frame(p, [make_hand()], t); t += 1 / 30
        for i in range(25):                                  # dua tangan pinch, saling menjauh
            gap = 0.08 + 0.008 * i
            self.frame(p, [make_hand(pinch=True, dx=-0.2 - gap), make_hand(pinch=True, dx=0.2 + gap)], t)
            t += 1 / 30
        zooms = [c[1] for c in be.calls if c[0] == "zoom"]
        self.assertTrue(zooms and all(z > 0 for z in zooms))
        self.assertEqual([c for c in be.calls if c[0] in ("down", "click")], [])

    def test_second_hand_ignored_when_zoom_disabled(self):
        be = DryRunBackend()
        p = Pipeline(Config(preview=False, zoom_enabled=False), be)
        t = 0.0
        for _ in range(25):
            self.frame(p, [make_hand()], t); t += 1 / 30
        for _ in range(10):                                  # tangan kedua terlihat: kursor tetap jalan
            self.frame(p, [make_hand(dx=0.01), make_hand(dx=-0.3)], t); t += 1 / 30
        self.assertTrue([c for c in be.calls if c[0] == "move"])
        self.assertEqual([c for c in be.calls if c[0] == "zoom"], [])


if __name__ == "__main__":
    unittest.main()
