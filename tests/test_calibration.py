import json
import tempfile
import unittest
from pathlib import Path

from aerotouch.calibration import derive_thresholds, load_profile, save_profile
from aerotouch.classifier import HeuristicClassifier
from aerotouch.config import Config
from aerotouch.types import FIST, OPEN_PALM, PINCH, PINCH_MIDDLE
from tests.synth import make_hand


def meta(hand):
    return HeuristicClassifier(Config()).classify(hand, 0).metadata


def samples(n=25):
    return {
        "open_palm": [meta(make_hand()) for _ in range(n)],
        "fist": [meta(make_hand(False, False, False, False, thumb=False)) for _ in range(n)],
        "pinch": [meta(make_hand(pinch=True)) for _ in range(n)],
        "pinch_middle": [meta(make_hand(pinch_middle=True)) for _ in range(n)],
    }


class DeriveTests(unittest.TestCase):
    def test_derived_thresholds_still_classify_the_four_gestures(self):
        out, notes = derive_thresholds(samples())
        self.assertEqual(set(out), {"ext_ratio", "pinch_on", "pinch_off"})
        self.assertLess(out["pinch_on"], out["pinch_off"])
        c = HeuristicClassifier(Config(**out))
        lab = lambda h: c.classify(h, 0).label
        self.assertEqual(lab(make_hand()), OPEN_PALM)
        self.assertEqual(lab(make_hand(False, False, False, False, thumb=False)), FIST)
        self.assertEqual(lab(make_hand(pinch=True)), PINCH)
        self.assertEqual(lab(make_hand(pinch_middle=True)), PINCH_MIDDLE)

    def test_too_few_samples_keeps_defaults(self):
        out, notes = derive_thresholds(samples(5))
        self.assertEqual(out, {})
        self.assertTrue(notes)

    def test_ambiguous_open_vs_fist_keeps_ext_ratio(self):
        s = samples()
        s["fist"] = list(s["open_palm"])                    # kepalan "terlihat" sama dengan telapak
        out, notes = derive_thresholds(s)
        self.assertNotIn("ext_ratio", out)
        self.assertTrue(any("ext_ratio dipertahankan" in n for n in notes))

    def test_pinch_too_close_to_rest_keeps_pinch_thresholds(self):
        s = samples()
        s["pinch"] = [dict(m, pinch_ratio=0.95) for m in s["pinch"]]
        out, _ = derive_thresholds(s)
        self.assertNotIn("pinch_on", out)


class ProfileTests(unittest.TestCase):
    def test_save_merges_and_loads_into_config(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "sub" / "profile.json"
            save_profile({"pinch_on": 0.3}, path)
            save_profile({"scroll_invert": True}, path)
            self.assertEqual(load_profile(path), {"pinch_on": 0.3, "scroll_invert": True})
            cfg = Config.from_json(str(path))
            self.assertEqual((cfg.pinch_on, cfg.scroll_invert), (0.3, True))

    def test_missing_profile_is_empty(self):
        self.assertEqual(load_profile(Path(tempfile.gettempdir()) / "tidak-ada-aerotouch.json"), {})


if __name__ == "__main__":
    unittest.main()
