"""Chat luong cau hoi AI: kiem tra, sua loi va khu trung (chay offline)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from eduplay.core.ai_question_quality import (  # noqa: E402
    filter_ai_questions,
    is_duplicate,
    normalize_text,
    question_signature,
    validate_question,
)


class TestValidateQuestion(unittest.TestCase):
    def test_empty_question_is_dropped(self):
        fixed, issues = validate_question({"type": "multiple_choice",
                                          "question": "   "})
        self.assertIsNone(fixed)
        self.assertIn("empty_question", issues)

    def test_too_short_question_is_dropped(self):
        fixed, issues = validate_question({"type": "multiple_choice",
                                          "question": "A?"})
        self.assertIsNone(fixed)
        self.assertIn("question_too_short", issues)

    def test_correct_index_out_of_range_is_fixed(self):
        fixed, issues = validate_question({
            "type": "multiple_choice",
            "question": "2 + 2 = ?",
            "options": ["3", "4", "5"],
            "correct_answer": 7,
        })
        self.assertEqual(fixed["correct_answer"], 0)
        self.assertIn("correct_answer_out_of_range", issues)

    def test_correct_answer_by_letter_is_resolved(self):
        fixed, issues = validate_question({
            "type": "multiple_choice",
            "question": "Thu do la gi?",
            "options": ["Ap", "Dong", "Nuoc"],
            "correct_answer": "B",
        })
        self.assertEqual(fixed["correct_answer"], 1)

    def test_correct_answer_by_text_is_resolved(self):
        fixed, _ = validate_question({
            "type": "multiple_choice",
            "question": "Thu do la gi?",
            "options": ["Ap", "Dong", "Nuoc"],
            "correct_answer": "Nuoc",
        })
        self.assertEqual(fixed["correct_answer"], 2)

    def test_index_equal_to_option_count_is_treated_as_one_based(self):
        """AI tra 4 trong khi chi co 4 dap an -> chi so 0-based cuoi cung."""
        fixed, issues = validate_question({
            "type": "multiple_choice",
            "question": "Mot nam co bao nhieu ngay?",
            "options": ["360", "365", "366"],
            "correct_answer": 3,
        })
        self.assertEqual(fixed["correct_answer"], 2)
        self.assertNotIn("correct_answer_out_of_range", issues)

    def test_zero_based_index_is_kept_as_is(self):
        """Chi so 0-based phai giu nguyen - doi se lam sai dap an."""
        fixed, issues = validate_question({
            "type": "multiple_choice",
            "question": "Mot cong ngan la gi?",
            "options": ["1000", "100", "10"],
            "correct_answer": 1,
        })
        self.assertEqual(fixed["correct_answer"], 1)
        self.assertEqual(issues, [])

    def test_duplicate_options_are_removed(self):
        fixed, issues = validate_question({
            "type": "multiple_choice",
            "question": "Vi sao troi mua?",
            "options": ["Do ma", "do ma", "Do gio"],
            "correct_answer": 0,
        })
        self.assertEqual(len(fixed["options"]), 2)
        self.assertIn("duplicate_option", issues)

    def test_question_with_too_few_options_is_dropped(self):
        fixed, issues = validate_question({
            "type": "multiple_choice",
            "question": "Cau nay chi co mot dap an duy nhat",
            "options": ["Dap A"],
            "correct_answer": 0,
        })
        self.assertIsNone(fixed)
        self.assertIn("not_enough_options", issues)

    def test_true_false_variants_are_normalized(self):
        for raw, expected in (("có", True), ("sai", False), (False, False),
                              ("true", True)):
            fixed, _ = validate_question({
                "type": "true_false",
                "question": "Nuoc ngot rut kien?",
                "correct_answer": raw,
            })
            self.assertEqual(fixed["correct_answer"], expected)

    def test_true_false_missing_answer_defaults_true(self):
        fixed, issues = validate_question({
            "type": "true_false",
            "question": "Dia ly chinh la mon hoc gi?",
        })
        self.assertTrue(fixed["correct_answer"])
        self.assertIn("correct_answer_missing", issues)

    def test_fill_blank_without_answer_is_flagged(self):
        fixed, issues = validate_question({
            "type": "fill_blank",
            "question": "Thu do la trung tinh cua Ha Noi.",
        })
        self.assertEqual(fixed["answers"], [""])
        self.assertIn("missing_answers", issues)

    def test_matching_needs_two_pairs(self):
        fixed, issues = validate_question({
            "type": "matching",
            "question": "Noi cap nao voi gi?",
            "pairs": [{"left": "A", "right": "1"}],
        })
        self.assertIsNone(fixed)
        self.assertIn("not_enough_pairs", issues)

    def test_non_dict_is_rejected(self):
        fixed, issues = validate_question("khong phai dict")
        self.assertIsNone(fixed)
        self.assertEqual(issues, ["not_a_dict"])


class TestDuplicateDetection(unittest.TestCase):
    def test_normalize_text_removes_accents_and_punctuation(self):
        self.assertEqual(normalize_text("Bạo lực học đường!?"),
                         "bao luc hoc duong")

    def test_same_question_different_punctuation_is_duplicate(self):
        a = {"type": "multiple_choice", "question": "Bạo lực học đường?",
             "options": ["A", "B"], "correct_answer": 0}
        b = {"type": "multiple_choice", "question": "bạo lực học đường ?",
             "options": ["A", "B"], "correct_answer": 0}
        self.assertTrue(is_duplicate(b, [a]))

    def test_same_text_different_answer_is_not_duplicate(self):
        a = {"type": "multiple_choice", "question": "Mot nam co bao nhieu quy?",
             "options": ["364", "365"], "correct_answer": 1}
        b = {"type": "multiple_choice", "question": "Mot nam co bao nhieu quy?",
             "options": ["364", "365"], "correct_answer": 0}
        self.assertFalse(is_duplicate(b, [a]))

    def test_signature_handles_missing_fields(self):
        self.assertEqual(question_signature({}), "")
        self.assertEqual(question_signature(None), "")


class TestFilterAIQuestions(unittest.TestCase):
    def test_drops_duplicates_against_project_and_batch(self):
        existing = [{"type": "multiple_choice",
                     "question": "Bao luc hoc duong la gi?",
                     "options": ["A", "B"], "correct_answer": 0}]
        incoming = [
            {"type": "multiple_choice", "question": "Bảo lực học đường là gì?",
             "options": ["A", "B"], "correct_answer": 0},
            {"type": "multiple_choice", "question": "Bao luc hoc duong la gi?",
             "options": ["A", "B"], "correct_answer": 0},
            {"type": "multiple_choice", "question": "Ky nang nao can nhat?",
             "options": ["Giao tiep", "Hinh hoc"], "correct_answer": 1},
        ]
        kept, stats = filter_ai_questions(incoming, existing)
        self.assertEqual(stats["kept"], 1)
        self.assertEqual(stats["dropped_duplicate"], 2)
        self.assertEqual(len(kept), 1)

    def test_counts_fixed_questions(self):
        incoming = [{"type": "multiple_choice",
                     "question": "Mot ngay co bao nhieu gio?",
                     "options": ["20", "24", "30"], "correct_answer": 9}]
        kept, stats = filter_ai_questions(incoming, [])
        self.assertEqual(stats["kept"], 1)
        self.assertEqual(stats["fixed"], 1)
        self.assertEqual(kept[0]["correct_answer"], 0)

    def test_counts_invalid_dropped(self):
        incoming = [
            {"type": "multiple_choice", "question": ""},
            {"type": "multiple_choice", "question": "Cau hoi hop le o day?",
             "options": ["A", "B"], "correct_answer": 0},
        ]
        kept, stats = filter_ai_questions(incoming, [])
        self.assertEqual(stats["kept"], 1)
        self.assertEqual(stats["dropped_invalid"], 1)

    def test_empty_input_is_safe(self):
        kept, stats = filter_ai_questions([], [])
        self.assertEqual(kept, [])
        self.assertEqual(stats["kept"], 0)


if __name__ == "__main__":
    unittest.main()
