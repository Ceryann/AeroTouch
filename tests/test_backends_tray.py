import sys
import types
import unittest
from unittest import mock

from aerotouch.backends import DryRunBackend, get_backend
from aerotouch.backends.monitors import order_monitors, select_monitor
from aerotouch.config import Config
from aerotouch.overlay import OverlayStatus
from aerotouch.tray import AMBER, GRAY, GREEN, RED, tray_state


class MonitorTests(unittest.TestCase):
    # monitor utama di tengah, satu di kiri (koordinat negatif), satu di kanan
    MONS = [((1920, 0, 3840, 1080), False), ((0, 0, 1920, 1080), True), ((-1280, 100, 0, 1124), False)]

    def test_primary_first_then_left_to_right(self):
        self.assertEqual(order_monitors(self.MONS),
                         [(0, 0, 1920, 1080), (-1280, 100, 0, 1124), (1920, 0, 3840, 1080)])

    def test_select_by_index_and_fallback(self):
        rects = order_monitors(self.MONS)
        self.assertEqual(select_monitor(rects, 2), (1920, 0, 3840, 1080))
        self.assertEqual(select_monitor(rects, 9), rects[0])
        self.assertEqual(select_monitor(rects, -1), rects[0])
        with self.assertRaises(ValueError):
            select_monitor([], 0)

    def test_config_rejects_negative_monitor(self):
        with self.assertRaises(ValueError):
            Config(monitor=-1).validate()


class RoutingTests(unittest.TestCase):
    def test_dry_run_and_unknown(self):
        self.assertIsInstance(get_backend("dry-run"), DryRunBackend)
        with self.assertRaises(ValueError):
            get_backend("amiga")

    def test_platform_mismatch_raises(self):
        with mock.patch.object(sys, "platform", "linux"):
            with self.assertRaises(RuntimeError):
                get_backend("windows")
            with self.assertRaises(RuntimeError):
                get_backend("macos")
            self.assertIsInstance(get_backend("auto"), DryRunBackend)


def fake_quartz(width=1440, height=900, ox=0, oy=0):
    q = types.ModuleType("Quartz")
    q.calls = []
    names = ["kCGHIDEventTap", "kCGEventMouseMoved", "kCGEventLeftMouseDragged", "kCGEventRightMouseDragged",
             "kCGEventLeftMouseDown", "kCGEventLeftMouseUp", "kCGEventRightMouseDown", "kCGEventRightMouseUp",
             "kCGMouseButtonLeft", "kCGMouseButtonRight", "kCGMouseEventClickState", "kCGScrollEventUnitPixel",
             "kCGEventFlagMaskCommand", "kCGEventFlagMaskControl"]
    for i, n in enumerate(names):
        setattr(q, n, f"{n}")
    q.CGMainDisplayID = lambda: 1
    q.CGDisplayBounds = lambda _id: types.SimpleNamespace(
        origin=types.SimpleNamespace(x=ox, y=oy), size=types.SimpleNamespace(width=width, height=height))
    q.CGEventCreateMouseEvent = lambda src, etype, pos, btn: {"type": etype, "pos": pos, "btn": btn}
    q.CGEventCreateScrollWheelEvent = lambda src, unit, n, delta: {"type": "scroll", "delta": delta}
    q.CGEventSetIntegerValueField = lambda ev, field, v: ev.__setitem__("click", v)
    q.CGEventSetFlags = lambda ev, flags: ev.__setitem__("flags", flags)
    q.CGEventCreateKeyboardEvent = lambda src, code, down: {"type": "key", "code": code, "down": down}
    q.CGEventPost = lambda tap, ev: q.calls.append(dict(ev))
    q.cursor = types.SimpleNamespace(x=0.0, y=0.0)
    q.CGEventCreate = lambda src: "probe"
    q.CGEventGetLocation = lambda ev: q.cursor
    return q


class MacBackendTests(unittest.TestCase):
    def make(self, **kw):
        self.q = fake_quartz(**kw)
        with mock.patch.dict(sys.modules, {"Quartz": self.q}):
            from aerotouch.backends.macos import MacOSBackend
            return MacOSBackend()

    def test_screen_size_and_clamped_move(self):
        be = self.make(ox=100, oy=50)
        self.assertEqual(be.screen_size(), (1440, 900))
        be.move(5000, -20)
        self.assertEqual(self.q.calls[-1]["pos"], (100 + 1439, 50))
        self.assertEqual(self.q.calls[-1]["type"], "kCGEventMouseMoved")

    def test_move_while_pressed_is_drag(self):
        be = self.make()
        be.button("left", True)
        be.move(10, 10)
        self.assertEqual(self.q.calls[-1]["type"], "kCGEventLeftMouseDragged")
        be.button("left", False)
        be.move(11, 11)
        self.assertEqual(self.q.calls[-1]["type"], "kCGEventMouseMoved")

    def test_double_click_state_counts(self):
        be = self.make()
        be.move(10, 10)
        for _ in range(2):
            be.button("left", True)
            be.button("left", False)
        downs = [c for c in self.q.calls if c["type"] == "kCGEventLeftMouseDown"]
        self.assertEqual([d["click"] for d in downs], [1, 2])
        be.move(400, 400)                                   # jauh: hitungan mulai lagi
        be.button("left", True)
        self.assertEqual(self.q.calls[-1]["click"], 1)

    def test_scroll_and_zoom(self):
        be = self.make()
        be.scroll(2)
        self.assertEqual(self.q.calls[-1]["delta"], 60)
        be.scroll(0.001)                                    # terlalu kecil: tidak ada event
        n = len(self.q.calls)
        be.scroll(0.001)
        self.assertEqual(len(self.q.calls), n)
        be.zoom(-1)
        self.assertEqual((self.q.calls[-1]["delta"], self.q.calls[-1]["flags"]), (-30, "kCGEventFlagMaskCommand"))

    def test_tap_key_posts_down_then_up(self):
        be = self.make()
        be.tap_key("right")
        self.assertEqual([(c["code"], c["down"]) for c in self.q.calls[-2:]], [(124, True), (124, False)])
        with self.assertRaises(KeyError):
            be.tap_key("bogus")

    def test_close_releases_buttons(self):
        be = self.make()
        be.button("left", True)
        be.close()
        self.assertEqual(self.q.calls[-1]["type"], "kCGEventLeftMouseUp")

    def test_physical_move_detection(self):
        be = self.make()
        self.assertFalse(be.physical_cursor_moved(4))       # belum pernah menaruh kursor
        be.move(100, 100)
        self.q.cursor.x, self.q.cursor.y = 100.0, 101.0
        self.assertFalse(be.physical_cursor_moved(4))
        self.q.cursor.x, self.q.cursor.y = 300.0, 100.0     # mouse asli digeser
        self.assertTrue(be.physical_cursor_moved(4))
        self.assertFalse(be.physical_cursor_moved(4))       # satu deteksi per gerakan


class TrayTests(unittest.TestCase):
    def test_colors_follow_status(self):
        c = lambda **k: tray_state(OverlayStatus(camera="ok", **k))[0]
        self.assertEqual(c(state="CURSOR_ACTIVE"), GREEN)
        self.assertEqual(c(state="CURSOR_ACTIVE", zoom=True), GREEN)
        self.assertEqual(c(state="CURSOR_ACTIVE", guard=True), AMBER)
        self.assertEqual(c(state="FROZEN"), RED)
        self.assertEqual(c(state="IDLE"), GRAY)
        self.assertEqual(tray_state(OverlayStatus(camera="error"))[0], RED)
        self.assertEqual(tray_state(OverlayStatus(camera="waiting"))[0], GRAY)

    def test_tooltip_is_bounded(self):
        _, tip = tray_state(OverlayStatus(state="FROZEN", camera="ok"))
        self.assertTrue(tip.startswith("AeroTouch - FREEZE") and len(tip) <= 127)

    def test_make_image_if_pillow_available(self):
        try:
            import PIL  # noqa: F401
        except Exception:
            self.skipTest("Pillow tidak terpasang")
        from aerotouch.tray import make_image
        self.assertEqual(make_image(GREEN, 32).size, (32, 32))


if __name__ == "__main__":
    unittest.main()
