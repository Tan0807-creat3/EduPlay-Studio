"""Kiểm tra font nội dung editor + hiệu ứng mới (typing indicator AI).

1. Font chọn trong "Cài đặt phông chữ" phải áp vào TẤT CẢ các ô soạn nội dung
   của Editor (đề bài, giải thích, đáp án, ghép cặp) - kể cả hàng thêm mới.
2. QSS không được cứng hóa font-size cho các ô soạn (đè font người dùng).
3. Bong chat "AI đang gõ": hiện khi busy, biến mất khi AI trả lời; tĩnh khi
   reduce-motion.
"""
import os
import sys
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from PySide6.QtWidgets import QApplication, QTextEdit  # noqa: E402


class TestEditorContentFont(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def _editor(self):
        from eduplay.ui.screens.editor_screen import EditorScreen

        return EditorScreen(None, None, None)

    def test_font_applies_to_all_content_editors(self):
        from eduplay.core.settings_manager import SettingsManager

        sm = SettingsManager()
        sm.set("editor_settings.font_family", "Times New Roman")
        sm.set("editor_settings.font_size", 14)
        ed = self._editor()
        try:
            ed.apply_editor_font()
            edits = ed.center_panel.findChildren(QTextEdit)
            self.assertTrue(edits, "center panel phải có ô soạn nội dung")
            for w in edits:
                self.assertEqual(w.font().family(), "Times New Roman",
                                 f"{w.objectName()}: font family chưa áp dụng")
                # Khi theme QSS đang bật, font() có thể trả pointSize -1
                # (QSS quyết định bằng px) — phải hỏi QFontInfo cỡ THẬT.
                from PySide6.QtGui import QFontInfo
                info = QFontInfo(w.font())
                self.assertAlmostEqual(float(info.pointSizeF()), 14.0, delta=0.6,
                                       msg=f"{w.objectName()}: cỡ font chưa áp dụng")
        finally:
            ed.deleteLater()

    def test_row_qss_does_not_hardcode_content_font_size(self):
        from eduplay.ui.widgets import editor_center_panel as mod

        qss = getattr(mod, "_ROW_QSS", "")
        # Rule của các ô soạn nội dung không được chứa font-size cứng.
        self.assertNotIn("font-size:", qss.split("optionEditor")[1].split("}")[0]
                         if "optionEditor" in qss else qss)


class TestChatTypingIndicator(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_indicator_follows_busy_state(self):
        """Bong 'dang go' chi theo _busy: ket qua trung gian (thuc thi cong cu,
        tin System/AI phu...) KHONG duoc an bong khi AI van dang lam viec."""
        from eduplay.ui.widgets.chat_widget import ChatWidget

        cw = ChatWidget()
        try:
            cw.set_busy(True)
            self.assertIsNotNone(getattr(cw, "_typing_row", None))
            # Ket qua trung gian: bong phai VAN con vi AI chua xong.
            cw.add_message("AI", "Kết quả trung gian", "ai")
            cw.add_message("System", "Đang thực thi lệnh...", "ai")
            self.assertIsNotNone(getattr(cw, "_typing_row", None),
                                 "bong 'dang go' phai giu lai khi van busy")
            cw.set_busy(False)
            self.assertIsNone(getattr(cw, "_typing_row", None))
        finally:
            cw.deleteLater()


if __name__ == "__main__":
    unittest.main()
