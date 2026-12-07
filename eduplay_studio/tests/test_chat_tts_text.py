"""TTS cua app: van ban phai duoc chuan bi truoc khi doc.

Loi da gap: AI tra loi co **in dam** -> may doc "sao sao sao"; ten
"EduPlay"/"Edubot" bi doc sai thanh "e-đu-play".
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication  # noqa: E402


class _FakeTTS:
    def __init__(self):
        self.spoken = []

    def say(self, text):
        self.spoken.append(text)

    def stop(self):
        pass

    def state(self):
        return None

    def availableVoices(self):
        return []

    def setVoice(self, _v):
        pass


class TestChatTTSText(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def _speak(self, raw_text):
        from eduplay.ui.widgets.chat_widget import ChatWidget

        chat = ChatWidget()
        chat.resize(700, 500)
        tts = _FakeTTS()
        chat._get_tts_for_lang = lambda _lang: tts
        chat._get_tts = lambda: tts
        # Khong co voice -> app lui ve Google TTS; can bat ca duong nay de
        # bam duoc van ban thuc te duoc chuan bi.
        chat._speak_google = lambda text, _lang, btn=None: tts.spoken.append(text)
        chat._toggle_speak(raw_text)
        return tts.spoken

    def test_bold_markers_are_not_read(self):
        spoken = self._speak("**Cau hoi** rat thu vi")
        self.assertTrue(spoken)
        self.assertNotIn("*", spoken[0])
        self.assertIn("Cau hoi", spoken[0])

    def test_brand_names_are_read_correctly(self):
        spoken = self._speak("EduPlay Studio giup ban tao cau hoi")
        self.assertIn("Edu Play", spoken[0])

    def test_edubot_is_read_correctly(self):
        spoken = self._speak("Edubot da tao xong")
        self.assertIn("Edu Bot", spoken[0])

    def test_emoji_not_read(self):
        spoken = self._speak("Ket qua 😊 xong roi")
        self.assertNotIn("😊", spoken[0])

    def test_empty_text_does_not_speak(self):
        spoken = self._speak("   ")
        self.assertEqual(spoken, [])


if __name__ == "__main__":
    unittest.main()