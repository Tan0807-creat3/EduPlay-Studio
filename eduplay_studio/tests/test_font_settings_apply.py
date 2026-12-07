import os
import sys
import unittest
from pathlib import Path


sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))


class TestFontSettingsApply(unittest.TestCase):
    def test_theme_qss_does_not_lock_global_font_family(self):
        base = Path(__file__).parent.parent / "eduplay" / "resources" / "styles"
        light = (base / "light_theme.qss").read_text(encoding="utf-8")
        dark = (base / "dark_theme.qss").read_text(encoding="utf-8")

        # Font cứng trong QSS sẽ đè lên font người dùng chọn trong "Cài đặt
        # phông chữ" - font phải áp cho TOÀN BỘ text, nên QSS không được
        # chứa font-family nào cả.
        self.assertEqual(light.count("font-family:"), 0)
        self.assertEqual(dark.count("font-family:"), 0)

    def test_inline_styles_do_not_force_specific_ui_font_family(self):
        base = Path(__file__).parent.parent / "eduplay" / "ui"
        main_window = (base / "main_window.py").read_text(encoding="utf-8")
        chat_widget = (base / "widgets" / "chat_widget.py").read_text(encoding="utf-8")

        self.assertNotIn("font-family: 'Segoe UI', Arial, sans-serif;", main_window)
        self.assertNotIn("font-family: 'Inter', 'Segoe UI', Arial, sans-serif;", chat_widget)

    def test_chat_widget_has_no_undefined_font_reference(self):
        chat_widget = (Path(__file__).parent.parent / "eduplay" / "ui" / "widgets" / "chat_widget.py").read_text(encoding="utf-8")
        self.assertNotIn("_ef", chat_widget)
        self.assertNotIn("if _ef", chat_widget)
        self.assertNotIn("setFont(_ef)", chat_widget)


if __name__ == "__main__":
    unittest.main()

