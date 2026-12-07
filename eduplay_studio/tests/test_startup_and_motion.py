"""Hieu nang: khoi dong nhanh + ton trong cau hinh "giam chuyen dong".

1) THU VIEN NANG phai LAZY: app mo len khong duoc nap openpyxl/docx/fitz/
   cryptography (chi nap khi nguoi dung that su can).
2) Cai dat "reduce_motion" phai ap dung cho MOT HIEU UNG nao, khong phai
   rieng animation credits.
"""
import os
import subprocess
import sys
import unittest
from pathlib import Path

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

STUDIO = Path(__file__).resolve().parent.parent

HEAVY = ("openpyxl", "docx", "fitz", "cryptography.hazmat.primitives.ciphers.aead")


def _run(code: str) -> subprocess.CompletedProcess:
    env = dict(os.environ)
    env["PYTHONUTF8"] = "1"
    env["EDUPLAY_NO_SPLASH"] = "1"
    return subprocess.run(
        [sys.executable, "-c", code],
        capture_output=True, text=True, timeout=180, cwd=str(STUDIO), env=env,
    )


class TestLazyHeavyImports(unittest.TestCase):
    def test_heavy_libs_not_loaded_on_startup(self):
        code = (
            "import sys, os\n"
            "sys.path.insert(0, '.')\n"
            "import eduplay.ui.main_window\n"
            "print(','.join(m for m in %r if m in sys.modules))\n" % (HEAVY,)
        )
        res = _run(code)
        self.assertEqual(res.returncode, 0, res.stderr[-800:])
        loaded = [m for m in res.stdout.strip().split(",") if m]
        self.assertEqual(
            loaded, [], f"phai nap lazy, thu vien nang dang bi nap: {loaded}"
        )

    def test_import_service_flags_do_not_import_libs(self):
        code = (
            "import sys\n"
            "sys.path.insert(0, '.')\n"
            "from eduplay.core import import_service as s\n"
            "print(bool(s.DOCX_AVAILABLE), bool(s.PDF_AVAILABLE), bool(s.XLSX_AVAILABLE))\n"
            "loaded = [m for m in ('openpyxl','docx','fitz') if m in sys.modules]\n"
            "print(','.join(loaded) if loaded else 'NONE')\n"
        )
        res = _run(code)
        self.assertEqual(res.returncode, 0, res.stderr[-800:])
        lines = res.stdout.strip().splitlines()
        flags = [f.strip() for f in lines[0].split()]
        self.assertEqual(
            flags, ["True", "True", "True"],
            f"co thu vien bi thieu (import .doc/.pdf/.xlsx se hong): {lines}",
        )
        self.assertEqual(lines[1].strip(), "NONE", "co nap thu vien nang khi chi doc co")

    def test_lazy_helper_actually_imports_on_demand(self):
        code = (
            "import sys\n"
            "sys.path.insert(0, '.')\n"
            "from eduplay.core import import_service as s\n"
            "f = s._lazy_load_workbook\n"
            "assert callable(f())\n"
            "print('openpyxl' in sys.modules)\n"
        )
        res = _run(code)
        self.assertEqual(res.returncode, 0, res.stderr[-800:])
        self.assertEqual(res.stdout.strip().splitlines()[-1], "True")

    def test_startup_is_not_slower_than_baseline(self):
        """Canh bao som neu sau nay nap lai thu vien nang o cap module."""
        code = (
            "import sys, time\n"
            "sys.path.insert(0, '.')\n"
            "t = time.perf_counter()\n"
            "import eduplay.ui.main_window\n"
            "print(int((time.perf_counter() - t) * 1000))\n"
        )
        res = _run(code)
        self.assertEqual(res.returncode, 0, res.stderr[-800:])
        ms = int(res.stdout.strip().splitlines()[-1])
        self.assertLess(ms, 3000, f"import main_window cham ({ms}ms)")


class TestMotionPreference(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from PySide6.QtWidgets import QApplication

        cls._app = QApplication.instance() or QApplication([])

    def _patch(self, enabled: bool):
        from unittest import mock

        from eduplay.core.settings_manager import SettingsManager

        return mock.patch.object(
            SettingsManager,
            "get_accessibility_settings",
            return_value={"reduce_motion": bool(enabled)},
        )

    def test_ms_shortens_when_motion_allowed(self):
        from eduplay.ui import motion

        motion.invalidate_cache()
        with self._patch(False):
            self.assertFalse(motion.motion_enabled())
            self.assertLess(motion.ms(400), 400)
            self.assertGreaterEqual(motion.ms(400), 1)
        motion.invalidate_cache()

    def test_ms_zero_when_reduce_motion_on(self):
        from eduplay.ui import motion

        motion.invalidate_cache()
        with self._patch(True):
            self.assertTrue(motion.motion_enabled())
            self.assertEqual(motion.ms(400), 0)
        motion.invalidate_cache()

    def test_fade_widget_skips_animation_when_disabled(self):
        from PySide6.QtWidgets import QLabel

        from eduplay.ui import motion

        motion.invalidate_cache()
        label = QLabel("x")
        label.show()
        done = []
        with self._patch(True):
            anim = motion.fade_widget(label, 0.0, 1.0, 200, on_finished=lambda: done.append(1))
        self.assertIsNone(anim, "khong duoc tao animation khi tat hieu ung")
        self.assertEqual(done, [1], "phai goi on_finished ngay")
        motion.invalidate_cache()

    def test_fade_widget_animates_when_enabled(self):
        from PySide6.QtWidgets import QLabel

        from eduplay.ui import motion

        motion.invalidate_cache()
        label = QLabel("y")
        with self._patch(False):
            anim = motion.fade_widget(label, 0.0, 1.0, 200)
        self.assertIsNotNone(anim, "phai co animation khi bat hieu ung")
        motion.invalidate_cache()

    def test_ms_never_raises_on_bad_input(self):
        from eduplay.ui import motion

        motion.invalidate_cache()
        self.assertIsInstance(motion.ms(None), int)

    def test_ui_uses_motion_helper(self):
        """Cac animation lon phai di qua _motion_ms de rut ngan/tat duoc."""
        for rel in (
            "eduplay/ui/main_window.py",
            "eduplay/ui/screens/editor_screen.py",
        ):
            text = (STUDIO / rel).read_text(encoding="utf-8", errors="replace")
            self.assertIn("_motion_ms", text, f"{rel} chua dung motion helper")
            self.assertIn(
                "from eduplay.ui.motion import", text, f"{rel} thieu import motion"
            )


class TestScreenFadeOverlay(unittest.TestCase):
    """Overlay chuyen man hinh phai TU AN - khong bao gio nam lai tren nen."""

    def setUp(self):
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        from PySide6.QtWidgets import QApplication

        self.app = QApplication.instance() or QApplication([])
        from unittest import mock
        from eduplay.ui import motion

        motion.invalidate_cache()
        # Test doc settings THẬT của máy đang chạy — nếu user bật "giảm
        # chuyển động" thì fade_overlay trả (None, None) là ĐÚNG hành vi;
        # các test dưới đây kiểm tra CƠ CHẾ overlay nên ép reduce_motion OFF
        # để kết quả xác định trên mọi máy.
        self._motion_patch = mock.patch.object(motion, "_read_setting", return_value=False)
        self._motion_patch.start()
        self.addCleanup(self._motion_patch.stop)
        motion.invalidate_cache()
        self.motion = motion

    def test_overlay_is_reused_not_recreated(self):
        from PySide6.QtWidgets import QWidget

        parent = QWidget()
        parent.resize(640, 480)
        first, _ = self.motion.fade_overlay(parent, "#000000", 120)
        second, _ = self.motion.fade_overlay(parent, "#000000", 120)
        self.assertIsNotNone(first)
        self.assertIs(first, second, "overlay phai duoc dung lai, khong tao moi")

    def test_overlay_matches_parent_size(self):
        from PySide6.QtWidgets import QWidget

        parent = QWidget()
        parent.resize(640, 480)
        overlay, _ = self.motion.fade_overlay(parent, "#000000", 120)
        self.assertEqual(overlay.width(), parent.width())
        self.assertEqual(overlay.height(), parent.height())

    def test_overlay_hides_itself_when_fade_finishes(self):
        from PySide6.QtWidgets import QWidget

        parent = QWidget()
        parent.resize(400, 300)
        parent.show()
        overlay, anim = self.motion.fade_overlay(parent, "#000000", 120)
        anim.start()
        self.assertTrue(overlay.isVisible(), "overlay phai hien khi bat dau fade")
        # Phat truc tiep `finished` thay vi mo event loop (test khong duoc
        # chay vong lap su kien trong khi bo test khac con widget loi).
        anim.finished.emit()
        self.assertFalse(overlay.isVisible(), "overlay phai tu an sau khi fade")

    def test_overlay_has_armed_rescue_timer(self):
        """Co timer cuu: animation hong chay thi overlay van phai bi an."""
        from PySide6.QtCore import QTimer
        from PySide6.QtWidgets import QWidget

        parent = QWidget()
        parent.resize(400, 300)
        parent.show()
        overlay, anim = self.motion.fade_overlay(parent, "#000000", 150)
        anim.stop()  # gia lap: animation khong chay den `finished`

        timer = getattr(parent, "_motion_fade_timer", None)
        self.assertIsInstance(timer, QTimer)
        self.assertTrue(timer.isSingleShot())
        self.assertTrue(timer.isActive(), "timer cuu phai dang chay")

        self.assertTrue(overlay.isVisible())
        timer.timeout.emit()
        self.assertFalse(
            overlay.isVisible(),
            "overlay bi ket tren man hinh khi animation khong chay den cuoi",
        )

    def test_reusing_overlay_stops_previous_timer(self):
        from PySide6.QtCore import QTimer
        from PySide6.QtWidgets import QWidget

        parent = QWidget()
        parent.resize(300, 200)
        parent.show()
        self.motion.fade_overlay(parent, "#000000", 150)
        first_timer = getattr(parent, "_motion_fade_timer")
        self.motion.fade_overlay(parent, "#000000", 150)
        second_timer = getattr(parent, "_motion_fade_timer")

        self.assertIsInstance(second_timer, QTimer)
        self.assertIsNot(first_timer, second_timer)
        self.assertFalse(first_timer.isActive(), "timer cu c cu phai dung truoc")

    def test_overlay_is_transparent_for_mouse(self):
        from PySide6.QtCore import Qt
        from PySide6.QtWidgets import QWidget

        parent = QWidget()
        parent.resize(300, 200)
        overlay, _ = self.motion.fade_overlay(parent, "#000000", 120)
        self.assertTrue(
            overlay.testAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        )


if __name__ == "__main__":
    unittest.main()