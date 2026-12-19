import json
import tempfile
import unittest
from pathlib import Path

from aerotouch.backends import DryRunBackend
from aerotouch.calibration import save_profile
from aerotouch.classifier import HeuristicClassifier
from aerotouch.config import Config
from aerotouch.cursor_mapper import CursorMapper
from aerotouch.overlay import OverlayStatus, describe
from aerotouch.pipeline import Pipeline
from aerotouch.settings import build_overrides, values_from_config
from aerotouch.types import NONE, PINCH, TWO_FINGER
from tests.synth import make_hand


class ConfigUserSettingsTests(unittest.TestCase):
    def test_disabled_gesture_becomes_none(self):
        c = HeuristicClassifier(Config(disabled_gestures=(PINCH,)))
        self.assertEqual(c.classify(make_hand(pinch=True), 0).label, NONE)
        c = HeuristicClassifier(Config(disabled_gestures=(TWO_FINGER,)))
        self.assertEqual(c.classify(make_hand(True, True, False, False, thumb=False), 0).label, NONE)

    def test_cannot_disable_safety_gestures(self):
        for g in ("open_palm", "fist", "shaka", "bogus"):
            with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
                json.dump({"disabled_gestures": [g]}, f)
            with self.assertRaises(ValueError):
                Config.from_json(f.name)

    def test_from_json_converts_disabled_list(self):
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
            json.dump({"disabled_gestures": ["pinch", "zoom"]}, f)
        self.assertEqual(Config.from_json(f.name).disabled_gestures, ("pinch", "zoom"))

    def test_sensitivity_shrinks_active_region_around_center(self):
        cfg = Config(cursor_sensitivity=2.0)
        x0, y0, x1, y1 = cfg.active_region
        m = CursorMapper(cfg, 1000, 1000)
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        self.assertEqual(m.map(cx - (x1 - x0) / 4, cy, 0.0)[0], 0)      # setengah lebar region -> tepi layar
        m.reset()
        self.assertEqual(m.map(cx + (x1 - x0) / 4, cy, 0.0)[0], 999)
        with self.assertRaises(ValueError):
            Config(cursor_sensitivity=9.0).validate()

    def test_default_sensitivity_unchanged(self):
        cfg = Config()
        self.assertEqual(cfg.effective_region, tuple(cfg.active_region))


class SettingsTests(unittest.TestCase):
    def test_roundtrip_values_to_overrides(self):
        vals = values_from_config(Config(scroll_invert=True, disabled_gestures=("zoom",)))
        out = build_overrides(vals)
        cfg = Config(**{**out, "disabled_gestures": tuple(out["disabled_gestures"])})
        self.assertTrue(cfg.scroll_invert)
        self.assertEqual(cfg.disabled_gestures, ("zoom",))

    def test_overrides_clamped_to_safe_range(self):
        out = build_overrides({"cursor_sensitivity": 99, "scroll_gain": -5, "physical_guard_s": 5.0})
        self.assertEqual((out["cursor_sensitivity"], out["scroll_gain"], out["physical_guard_s"]), (2.5, 40.0, 0.5))
        Config(**out).validate()

    def test_saved_settings_load_back(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "p.json"
            vals = values_from_config(Config())
            vals["gestures"]["pinch_middle"] = False
            save_profile(build_overrides(vals), path)
            self.assertEqual(Config.from_json(str(path)).disabled_gestures, ("pinch_middle",))


class OverlayTests(unittest.TestCase):
    def test_priorities(self):
        s = OverlayStatus(state="CURSOR_ACTIVE", gesture="open_palm", camera="ok")
        self.assertEqual(describe(s)[0], "KURSOR")
        self.assertEqual(describe(OverlayStatus(camera="waiting"))[0], "Menunggu kamera...")
        self.assertEqual(describe(OverlayStatus(camera="error"))[0], "KAMERA ERROR")
        self.assertEqual(describe(OverlayStatus(state="FROZEN", camera="ok", zoom=True, guard=True))[0], "FREEZE")
        self.assertEqual(describe(OverlayStatus(state="CURSOR_ACTIVE", camera="ok", guard=True, zoom=True))[0], "JEDA")
        self.assertEqual(describe(OverlayStatus(state="CURSOR_ACTIVE", camera="ok", zoom=True))[0], "ZOOM")
        self.assertEqual(describe(OverlayStatus(state="IDLE", camera="ok"))[0], "SIAGA")

    def test_pipeline_status_before_and_after_first_frame(self):
        p = Pipeline(Config(preview=False), DryRunBackend())
        self.assertEqual(p.current_status().camera, "waiting")
        from aerotouch.types import LandmarkFrame
        p.process(LandmarkFrame(0, [], [], t_capture=1.0, t_landmarks=1.0))
        st = p.current_status()
        self.assertEqual((st.camera, st.state), ("ok", "IDLE"))


if __name__ == "__main__":
    unittest.main()
