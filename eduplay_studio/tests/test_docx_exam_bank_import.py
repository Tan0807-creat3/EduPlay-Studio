import os
import unittest
from eduplay.core.import_service import (
    ImportService,
    _extract_difficulty_from_text,
    _extract_mathtype_wmf_text,
)

class TestDocxExamBankImport(unittest.TestCase):
    def setUp(self):
        self.svc = ImportService()

    def test_extract_difficulty(self):
        text1, diff1 = _extract_difficulty_from_text("(NB) Câu hỏi 1")
        self.assertEqual(diff1, "Nhận biết")
        self.assertEqual(text1, "Câu hỏi 1")

        text2, diff2 = _extract_difficulty_from_text("(TH) Cho tam giác ABC")
        self.assertEqual(diff2, "Thông hiểu")
        self.assertEqual(text2, "Cho tam giác ABC")

        text3, diff3 = _extract_difficulty_from_text("(VD) Tính chu vi")
        self.assertEqual(diff3, "Vận dụng")
        self.assertEqual(text3, "Tính chu vi")

        text4, diff4 = _extract_difficulty_from_text("(VDC) Bất đẳng thức")
        self.assertEqual(diff4, "Vận dụng cao")
        self.assertEqual(text4, "Bất đẳng thức")

        text5, diff5 = _extract_difficulty_from_text("Câu hỏi bình thường")
        self.assertEqual(diff5, "Trung bình")
        self.assertEqual(text5, "Câu hỏi bình thường")

    def test_clean_text_trailing_artifacts(self):
        # Trailing WMF artifact is dropped; the exponent is then normalised to
        # LaTeX so the inline formula renderer shows x².
        self.assertEqual(self.svc._clean_text("12x2y ."), "12x^{2}y")
        self.assertEqual(self.svc._clean_text("3x+4y"), "3x+4y")
        self.assertEqual(self.svc._clean_text("1-2x ."), "1-2x")
        self.assertEqual(self.svc._clean_text("52x- ."), "52x-")
        self.assertEqual(self.svc._clean_text("Câu hỏi kết thúc bằng dấu chấm."), "Câu hỏi kết thúc bằng dấu chấm.")

    def test_validate_imported_question_multi_images(self):
        # Case 1: single 'image' string gets normalized to images list
        q1 = {
            "type": "multiple_choice",
            "question": "Question 1?",
            "options": ["A", "B", "C", "D"],
            "correct_answer": 0,
            "image": "img1.png",
            "difficulty": "Nhận biết"
        }
        res1 = self.svc._validate_imported_question(q1)
        self.assertEqual(res1["images"], ["img1.png"])
        self.assertEqual(res1["image"], "img1.png")
        self.assertEqual(res1["difficulty"], "Nhận biết")

        # Case 2: 'images' list provided
        q2 = {
            "type": "multiple_choice",
            "question": "Question 2?",
            "options": ["A", "B", "C", "D"],
            "correct_answer": 0,
            "images": ["img1.png", "img2.png"],
            "difficulty": "Vận dụng"
        }
        res2 = self.svc._validate_imported_question(q2)
        self.assertEqual(res2["images"], ["img1.png", "img2.png"])
        self.assertEqual(res2["image"], "img1.png")

    def test_mathtype_formula_keeps_degree_and_drops_font_garbage(self):
        # MTEF char records: '6', '5', degree; preceded by a binary font table
        # that must NOT leak into the extracted text.
        blob = (
            b"\x00\x00_A"
            + bytes.fromhex("50f21f1e414f4150f4100f445f42")
            + bytes.fromhex("0200883600")
            + bytes.fromhex("0200883500")
            + bytes.fromhex("020486b000b0")
            + bytes.fromhex("0a00000026060f00")
        )
        self.assertEqual(_extract_mathtype_wmf_text(blob), "65\u00b0")

    def test_mathtype_text_is_empty_for_drawing_emf(self):
        self.assertEqual(_extract_mathtype_wmf_text(b""), "")
        self.assertEqual(_extract_mathtype_wmf_text(b"not a metafile"), "")

    def test_mathtype_empty_script_emits_no_empty_group(self):
        # "75" + empty superscript template + degree ring -> "75°", not "75^{}°".
        # Char records: '7' (0x37), '5' (0x35); wide degree ring (0x00B0).
        sup = bytes.fromhex("03001c00000b01010100")
        blob = self._mtef(
            bytes.fromhex("0200883700"),
            bytes.fromhex("0200883500"),
            sup,
            b"\x00",
            bytes.fromhex("020486b000b0"),
            b"\x00",
        )
        self.assertEqual(_extract_mathtype_wmf_text(blob), "75\u00b0")

    def test_clean_text_braces_bare_carets(self):
        self.assertEqual(self.svc._clean_text("A = -6x^5y^3z^4"), "A = -6x^{5}y^{3}z^{4}")
        self.assertEqual(self.svc._clean_text("9^2 = 81"), "9^{2} = 81")
        self.assertEqual(self.svc._clean_text("x^-1"), "x^{-1}")
        self.assertEqual(self.svc._clean_text("x_2"), "x_{2}")
        self.assertEqual(self.svc._clean_text("x^{9} + y_2"), "x^{9} + y_{2}")

    @staticmethod
    def _mtef(*records: bytes) -> bytes:
        # ``_A`` marker + LINE header so the extractor starts at the body.
        return b"\x00\x00_A" + b"\x0a\x01\x00" + b"".join(records)

    def test_mathtype_superscript_is_above(self):
        char_x = bytes.fromhex("0200837800")
        sup = bytes.fromhex("03001c00000b01010100")
        char_2 = bytes.fromhex("0200883200")
        self.assertEqual(
            _extract_mathtype_wmf_text(self._mtef(char_x, sup, char_2, b"\x00")),
            "x^{2}",
        )

    def test_mathtype_subscript_is_below(self):
        char_s = bytes.fromhex("0200835300")
        sub = bytes.fromhex("03001b00000b0100")
        char_a = bytes.fromhex("0200834100")
        char_b = bytes.fromhex("0200834200")
        self.assertEqual(
            _extract_mathtype_wmf_text(self._mtef(char_s, sub, char_a, char_b, b"\x00")),
            "S_{AB}",
        )

    def test_mathtype_fraction(self):
        frac = bytes.fromhex("03000b00000100")
        char_1 = bytes.fromhex("0200883100")
        char_2 = bytes.fromhex("0200883200")
        self.assertEqual(
            _extract_mathtype_wmf_text(self._mtef(frac, char_1, b"\x00", b"\x0a", char_2, b"\x00")),
            chr(92) + "frac{1}{2}",
        )

    def test_mathtype_parentheses_wrap_content(self):
        paren = bytes.fromhex("03000103000100")
        chars = b"".join(bytes.fromhex(h) for h in ("0200883200", "0200837800", "0204862b002b", "0200883300"))
        open_p = bytes.fromhex("0200962800")
        close_p = bytes.fromhex("0200962900")
        self.assertEqual(
            _extract_mathtype_wmf_text(self._mtef(paren, chars, b"\x00", open_p, close_p, b"\x00")),
            "(2x+3)",
        )

    def test_inline_options_glued_after_letters_are_split(self):
        text = self.svc._normalize_inline_options("A. ABCDB. MNPQC. EFGHD. IKLM")
        self.assertEqual([l for l in text.split("\n") if l],
                         ["A. ABCD", "B. MNPQ", "C. EFGH", "D. IKLM"])

    def test_inline_options_glued_after_digits_are_split(self):
        text = self.svc._normalize_inline_options("A. Hình 1B. ình 2C. Hình 2; 3; 4D. Hình 2; 4")
        self.assertEqual(
            [l for l in text.split("\n") if l],
            ["A. Hình 1", "B. ình 2", "C. Hình 2; 3; 4", "D. Hình 2; 4"],
        )

    def test_validate_short_answer_type(self):
        q = {
            "type": "tra_loi_ngan",
            "question": "Kết quả bằng bao nhiêu?",
            "answer": "12",
            "difficulty": "Thông hiểu"
        }
        res = self.svc._validate_imported_question(q)
        self.assertEqual(res["type"], "short_answer")
        self.assertEqual(res["difficulty"], "Thông hiểu")
        self.assertIn("12", res["answers"])

if __name__ == "__main__":
    unittest.main()
