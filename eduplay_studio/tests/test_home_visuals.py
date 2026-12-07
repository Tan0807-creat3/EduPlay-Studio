"""Hiệu ứng trang chủ: cache style, dọn effect sau hiệu ứng vào màn, hover glow.

Không kiểm tra màu sắc/bố cục (giao diện giữ nguyên bản gốc) - chỉ kiểm tra
những thứ dễ hỏng khi tinh chỉnh hiệu ứng:
  1. apply_style phải cache theo (theme, tỉ lệ) - không dựng lại QSS mỗi resize.
  2. Hiệu ứng vào màn phải gỡ QGraphicsOpacityEffect (nếu còn, badge/con bị ẩn).
  3. HoverGlow gắn và gỡ effect đúng.
"""
import os
import sys
import time
import unittest
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from PySide6.QtWidgets import QApplication, QFrame, QGraphicsOpacityEffect  # noqa: E402


class TestHomeEffects(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def _pump(self, seconds=0.4):
        end = time.time() + seconds
        while time.time() < end:
            self.app.processEvents()
            time.sleep(0.01)

    def test_apply_style_is_cached_per_bucket(self):
        from eduplay.ui.screens.home_screen import HomeScreen

        with mock.patch("eduplay.core.settings_manager.SettingsManager.get_theme",
                        return_value="dark"):
            screen = HomeScreen()
            try:
                calls = []
                original = screen._apply_dark_style

                def _wrapped(scale):
                    calls.append(scale)
                    return original(scale)

                screen._apply_dark_style = _wrapped
                screen._style_cache_key = None
                screen.apply_style(1.0)
                screen.apply_style(1.0)
                screen.apply_style(1.0)
                self.assertEqual(len(calls), 1, "cùng theme/tỉ lệ chỉ được dựng QSS 1 lần")
            finally:
                screen.close()

    def test_home_entrance_animation_clears_opacity_effect(self):
        from eduplay.ui.screens.home_screen import HomeScreen

        with mock.patch("eduplay.core.settings_manager.SettingsManager.get_theme",
                        return_value="light"):
            screen = HomeScreen()
        try:
            screen.show()
            self.app.processEvents()
            screen.animate_cards_entrance()
            self._pump(1.6)
            for prefix in ("create", "edit", "play"):
                card = getattr(screen, f"{prefix}_card")
                self.assertFalse(
                    isinstance(card.graphicsEffect(), QGraphicsOpacityEffect),
                    f"{prefix}: effect mờ còn sót sẽ ẩn nội dung con",
                )
        finally:
            screen.close()

    def test_hover_glow_adds_and_removes_effect(self):
        from eduplay.ui.visuals import HoverGlow

        widget = QFrame()
        widget.resize(160, 100)
        glow = HoverGlow(widget, "#8B5CF6")
        glow._animate(True)
        self._pump(0.45)
        self.assertIsNotNone(widget.graphicsEffect())
        glow._animate(False)
        self._pump(0.45)
        self.assertIsNone(widget.graphicsEffect(), "rời chuột phải gỡ effect")


if __name__ == "__main__":
    unittest.main()
