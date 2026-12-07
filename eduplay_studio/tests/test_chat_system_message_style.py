"""Giao dien chat: tin nhan HE THONG phai gon nhe, khong nut thu ga."""
import os
import sys
import unittest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication, QLabel, QPushButton  # noqa: E402


class TestSystemMessageStyle(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def _chat(self, theme):
        from eduplay.ui.widgets.chat_widget import ChatWidget

        widget = ChatWidget()
        widget.theme = theme
        widget.resize(900, 600)
        widget.show()
        return widget

    @staticmethod
    def _bubble_labels(chat):
        return [c for c in chat.chat_view.findChildren(QLabel)
                if "background-color" in (c.styleSheet() or "")]

    def test_user_message_still_renders(self):
        chat = self._chat("light")
        chat.add_message("You", "Xin chao", "user")
        labels = self._bubble_labels(chat)
        self.assertTrue(labels, "tin nguoi dung khong duoc ve")
        self.assertIn("border-radius: 18px", labels[-1].styleSheet())

    def test_ai_message_keeps_copy_button(self):
        chat = self._chat("light")
        chat.add_message("AI", "Chao ban", "ai")
        labels = self._bubble_labels(chat)
        self.assertTrue(labels)
        # Tin AI van phai co nut Copy.
        self.assertTrue(chat.chat_view.findChildren(QPushButton),
                        "tin AI phai giu nut Copy")

    def test_system_message_is_compact_and_centered(self):
        chat = self._chat("light")
        chat.add_message("System", "Da bo 2 cau trung.", False)
        labels = self._bubble_labels(chat)
        self.assertTrue(labels, "tin he thong khong duoc ve")
        sheet = labels[-1].styleSheet()
        self.assertIn("border-radius: 12px", sheet)
        self.assertIn("font-size: 12px", sheet)
        self.assertNotIn("border-bottom-left-radius: 2px", sheet,
                         "tin he thong khong nen dung bo go cua tin AI")

    def test_system_message_has_no_copy_or_speak_buttons(self):
        chat = self._chat("dark")
        before = len(chat.chat_view.findChildren(QPushButton))
        chat.add_message("System", "AI het gio roi.", False)
        after = len(chat.chat_view.findChildren(QPushButton))
        self.assertEqual(before, after,
                         "thong bao he thong khong duoc them nut Copy/Doc")

    def test_system_colors_differ_per_theme(self):
        for theme in ("light", "dark"):
            chat = self._chat(theme)
            chat.add_message("System", "Thong bao", False)
            sheet = self._bubble_labels(chat)[-1].styleSheet()
            self.assertIn("127,86,217", sheet.replace(" ", ""),
                          f"mau thong bao khong doi theo theme {theme}")


if __name__ == "__main__":
    unittest.main()