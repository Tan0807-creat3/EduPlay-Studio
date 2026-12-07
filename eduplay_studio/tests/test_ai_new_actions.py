"""Hai hanh dong AI moi: sinh giai thich + sinh cau hoi theo chu de."""
import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from eduplay.core.command_palette import build_palette_items, filter_items  # noqa: E402


class TestAIPaletteActions(unittest.TestCase):
    def _items(self):
        return build_palette_items([], [], "", "vi")

    def test_palette_contains_new_ai_actions(self):
        actions = {str(i.get("action") or "") for i in self._items()}
        self.assertIn("ai_explain_missing", actions)
        self.assertIn("ai_generate_topic", actions)

    def test_new_actions_have_vi_labels(self):
        titles = {str(i.get("action") or ""): str(i.get("title") or "")
                  for i in self._items()}
        self.assertIn("giải thích", titles["ai_explain_missing"])
        self.assertIn("chủ đề", titles["ai_generate_topic"])

    def test_new_actions_findable_by_keyword(self):
        for query, expected in (("giai thich", "ai_explain_missing"),
                                ("sinh cau hoi", "ai_generate_topic"),
                                ("explanation", "ai_explain_missing"),
                                ("topic", "ai_generate_topic")):
            found = {str(i.get("action") or "") for i in filter_items(self._items(), query)}
            self.assertIn(expected, found, f"khong tim thay '{query}'")

    def test_explain_action_lists_only_questions_without_explanation(self):
        from eduplay.ui.main_window import MainWindow

        sent = []

        class _Chat:
            def __init__(self):
                self.input_field = mock.Mock()
                self.messages = []

            def send_message(self):
                sent.append(self.input_field.setPlainText.call_args[0][0])

            def add_message(self, who, text, is_user=False):
                self.messages.append((who, text))

        window = MainWindow.__new__(MainWindow)  # khong goi __init__ (nhe)
        window.chat_widget = _Chat()
        window.settings_manager = mock.Mock()
        window.settings_manager.get_language.return_value = "vi"
        window.project_manager = mock.Mock()
        window.project_manager.get_current_project.return_value = {
            "name": "Bao luc hoc duong",
            "questions": [
                {"question": "Cau 1", "explanation": "Co san giai thich"},
                {"question": "Cau 2", "explanation": "   "},
                {"question": "Cau 3"},
            ],
        }

        MainWindow._ai_action_explain_missing(window)
        self.assertEqual(len(sent), 1)
        prompt = sent[0]
        self.assertIn("UPDATE_QUESTION", prompt)
        self.assertIn("Cau 2", prompt)
        self.assertIn("Cau 3", prompt)
        self.assertNotIn("Cau 1", prompt.split("UPDATE_QUESTION")[1])

    def test_explain_action_says_nothing_to_do_when_all_have_explanations(self):
        from eduplay.ui.main_window import MainWindow

        sent = []

        class _Chat:
            def __init__(self):
                self.input_field = mock.Mock()
                self.messages = []

            def send_message(self):
                sent.append("sent")

            def add_message(self, who, text, is_user=False):
                self.messages.append((who, text))

        window = MainWindow.__new__(MainWindow)
        window.chat_widget = _Chat()
        window.settings_manager = mock.Mock()
        window.settings_manager.get_language.return_value = "vi"
        window.project_manager = mock.Mock()
        window.project_manager.get_current_project.return_value = {
            "questions": [{"question": "Cau 1", "explanation": "san co"}]
        }

        MainWindow._ai_action_explain_missing(window)
        self.assertEqual(sent, [])
        self.assertTrue(window.chat_widget.messages)
        self.assertIn("đã có giải thích", window.chat_widget.messages[-1][1])

    def test_generate_topic_action_uses_project_name(self):
        from eduplay.ui.main_window import MainWindow

        sent = []

        class _Chat:
            def __init__(self):
                self.input_field = mock.Mock()

            def send_message(self):
                sent.append(self.input_field.setPlainText.call_args[0][0])

            window = None

        window = MainWindow.__new__(MainWindow)
        window.chat_widget = _Chat()
        window.settings_manager = mock.Mock()
        window.settings_manager.get_language.return_value = "vi"
        window.project_manager = mock.Mock()
        window.project_manager.get_current_project.return_value = {
            "name": "Bao luc hoc duong",
            "questions": [{"question": "a"}, {"question": "b"}],
        }

        MainWindow._ai_action_generate_by_topic(window)
        self.assertEqual(len(sent), 1)
        self.assertIn("Bao luc hoc duong", sent[0])
        self.assertIn("10", sent[0])
        self.assertIn("2 câu hỏi", sent[0])


if __name__ == "__main__":
    unittest.main()