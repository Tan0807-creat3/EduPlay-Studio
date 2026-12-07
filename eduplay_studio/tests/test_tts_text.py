"""Van ban cho TTS: bo dau markdown + sua cach doc ten thuong hieu."""
import os
import sys
import unittest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from eduplay.core.tts_text import (  # noqa: E402
    fix_pronunciation,
    prepare_speech_text,
    remove_emoji,
    strip_markdown,
)


class TestStripMarkdown(unittest.TestCase):
    def test_bold_markers_are_removed(self):
        self.assertEqual(strip_markdown("**In dam**"), "In dam")

    def test_bold_italic_markers_are_removed(self):
        self.assertEqual(strip_markdown("***Ca hai***"), "Ca hai")

    def test_italic_markers_are_removed(self):
        self.assertEqual(strip_markdown("*Nghieng*"), "Nghieng")

    def test_underscore_italic_is_removed(self):
        self.assertEqual(strip_markdown("_Nghieng_"), "Nghieng")

    def test_inline_code_backticks_are_removed(self):
        self.assertEqual(strip_markdown("Dung `ADD_QUESTION` nhe"),
                         "Dung ADD_QUESTION nhe")

    def test_code_fence_is_removed(self):
        out = strip_markdown("```json\n{\"a\": 1}\n```")
        self.assertNotIn("```", out)

    def test_link_keeps_only_text(self):
        self.assertEqual(strip_markdown("Xem [trang giup](https://x.vn) nhe"),
                         "Xem trang giup nhe")

    def test_heading_marker_is_removed(self):
        self.assertEqual(strip_markdown("## Tieu de"), "Tieu de")

    def test_quote_marker_is_removed(self):
        self.assertEqual(strip_markdown("> trich dan"), "trich dan")

    def test_bullet_marker_is_removed(self):
        self.assertEqual(strip_markdown("- muc mot"), "muc mot")

    def test_table_pipes_are_removed(self):
        out = strip_markdown("| a | b |\n| --- | --- |\n| 1 | 2 |")
        self.assertNotIn("|", out)

    def test_strikethrough_is_removed(self):
        self.assertEqual(strip_markdown("~~xoa~~"), "xoa")

    def test_plain_text_untouched(self):
        self.assertEqual(strip_markdown("Xin chao ban"),
                         "Xin chao ban")


class TestPronunciation(unittest.TestCase):
    def test_eduplay_is_spaced(self):
        self.assertIn("Edu Play", fix_pronunciation("EduPlay Studio"))

    def test_edubot_is_spaced(self):
        self.assertIn("Edu Bot", fix_pronunciation("Edubot giup ban"))

    def test_edubot_with_space_still_fixed(self):
        self.assertIn("Edu Bot", fix_pronunciation("Edu Bot"))

    def test_eduplay_with_dash(self):
        self.assertIn("Edu Play", fix_pronunciation("Edu-Play"))

    def test_www_is_read_letter_by_letter(self):
        out = fix_pronunciation("www.eduplay-studio.io.vn")
        self.assertIn("w w w dot", out)
        self.assertNotIn("www.", out)

    def test_plain_word_untouched(self):
        self.assertEqual(fix_pronunciation("hoc sinh"), "hoc sinh")


class TestRemoveEmoji(unittest.TestCase):
    def test_emoji_removed(self):
        self.assertEqual(remove_emoji("Xin chao 😊 ban"), "Xin chao  ban")

    def test_text_kept(self):
        self.assertEqual(remove_emoji("ABC 123"), "ABC 123")


class TestPrepareSpeechText(unittest.TestCase):
    def test_full_markdown_sentence(self):
        raw = "**EduPlay** giup ban *tao cau hoi* 😊"
        out = prepare_speech_text(raw)
        self.assertNotIn("*", out)
        self.assertNotIn("😊", out)
        self.assertIn("Edu Play", out)
        self.assertIn("tao cau hoi", out)

    def test_html_is_removed(self):
        out = prepare_speech_text("<b>In dam</b> va <i>nghieng</i>")
        self.assertEqual(out, "In dam va nghieng")

    def test_empty_input(self):
        self.assertEqual(prepare_speech_text(""), "")
        self.assertEqual(prepare_speech_text(None), "")

    def test_whitespace_is_collapsed(self):
        out = prepare_speech_text("a    b\n\n\nc")
        self.assertEqual(out, "a b\n\nc")

    def test_no_asterisks_left_typical_ai_reply(self):
        raw = ("### Ket qua\n"
               "- **EduPlay** da tao **3** cau hoi\n"
               "- Dap an: `A`\n"
               "> Luu y: doc them huong dan")
        out = prepare_speech_text(raw)
        self.assertNotIn("*", out)
        self.assertNotIn("`", out)
        self.assertNotIn("#", out)
        self.assertIn("Edu Play", out)
        self.assertIn("3 cau hoi", out)


if __name__ == "__main__":
    unittest.main()