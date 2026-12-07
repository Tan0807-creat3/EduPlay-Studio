"""Nút "Đoạn chat mới" trên khung chat.

Yêu cầu của user:
1. Có nút bắt đầu đoạn chat mới ở đâu đó (đặt trên header chat).
2. Trước khi xoá hội thoại phải LƯU BỘ NHỚ như khi tắt app
   (MemoryManager.end_session — tóm tắt session vào profile dài hạn
   rồi xoá session).
3. Đang bận (_busy) thì không được reset — phải báo chờ.
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication, QPushButton  # noqa: E402


class TestChatNewSession(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def _widget(self, lang="vi"):
        from eduplay.ui.widgets.chat_widget import ChatWidget

        cw = ChatWidget()
        cw.language = lang
        return cw

    def test_header_has_new_chat_button(self):
        cw = self._widget()
        header = getattr(cw, "chat_header", None)
        self.assertIsNotNone(header)
        texts = [str(b.text()) for b in header.findChildren(QPushButton)]
        self.assertIn("✚", texts)

    def test_standalone_reset_clears_and_notifies(self):
        cw = self._widget()
        cw.add_message("You", "xin chào", "user")
        cw.add_message("AI", "chào bạn", "ai")
        cw.request_new_chat()
        # Standalone (không ai kết nối signal): tự reset + 1 thông báo.
        self.assertEqual(len(cw.messages), 1)
        self.assertIn("đoạn chat mới", cw.messages[0]["message"].lower())
        self.assertEqual(cw.chat_layout.count(), 2)  # bong thông báo + spacer
        self.assertIsNone(getattr(cw, "_typing_row", None))

    def test_connected_signal_only_emits(self):
        cw = self._widget()
        seen = []
        cw.new_chat_requested.connect(lambda: seen.append(1))
        cw.add_message("You", "hi", "user")
        cw.request_new_chat()
        # Không tự reset — MainWindow xử lý (lưu bộ nhớ trước).
        self.assertEqual(seen, [1])
        self.assertGreaterEqual(len(cw.messages), 2)

    def test_busy_blocks_reset(self):
        cw = self._widget()
        cw.add_message("You", "hi", "user")
        cw._busy = True
        statuses = []
        orig = cw.set_status

        def _capture(text, owner=None):
            statuses.append(str(text))

        cw.set_status = _capture
        try:
            cw.request_new_chat()
        finally:
            cw.set_status = orig
        self.assertEqual(len(statuses), 1)  # hiện trạng thái, không reset
        self.assertGreaterEqual(len(cw.messages), 2)

    def test_reset_conversation_clears_typing_and_status(self):
        cw = self._widget()
        cw.add_message("You", "hi", "user")
        cw.set_status("đang suy nghĩ...")
        cw.reset_conversation(notice=False)
        self.assertEqual(len(cw.messages), 0)
        self.assertIsNone(getattr(cw, "_status_row", None))


if __name__ == "__main__":
    unittest.main()
