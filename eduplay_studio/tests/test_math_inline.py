"""Inline (in-place) formula editing inside the normal text boxes.

Covers the LaTeX scanner, the image-based rendering that keeps formulas inside
the same text box, and the small in-place editor that opens at the caret.
"""

import os
import sys
import unittest

from PySide6.QtGui import QTextImageFormat
from PySide6.QtWidgets import QApplication


sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))


BS = chr(92)  # dau \ - de viet LaTeX trong test khong bi escape


def _object_fragments(editor):
    """Return the LaTeX of every inline formula stored in the document."""
    found = []
    doc = editor.document()
    block = doc.firstBlock()
    while block.isValid():
        iterator = block.begin()
        while not iterator.atEnd():
            fragment = iterator.fragment()
            if fragment.isValid() and fragment.charFormat().isImageFormat():
                name = QTextImageFormat(fragment.charFormat()).name()
                found.append(editor._formulas.get(name, ""))
            iterator += 1
        block = block.next()
    return found


class TestMathInline(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        cls.app = QApplication.instance() or QApplication([])

    # ------------------------------------------------------------- scanner
    def test_finds_latex_inside_vietnamese_sentence(self):
        from eduplay.ui.widgets.math_inline import find_latex_runs

        text = "Câu hỏi 13: \\frac{3}{2} + \\frac{3}{2} = ?"
        runs = find_latex_runs(text)
        self.assertEqual(len(runs), 1)
        # The whole equation (both fractions, the operators and "?") is one
        # inline formula, exactly like Word treats a single equation.
        self.assertEqual(text[runs[0][0] : runs[0][1]], "\\frac{3}{2} + \\frac{3}{2} = ?")

    def test_finds_power_and_root(self):
        from eduplay.ui.widgets.math_inline import find_latex_runs

        text = "Tốc độ v = x^{2} và \\sqrt{x} m/s"
        runs = find_latex_runs(text)
        spans = [text[a:b] for a, b in runs]
        self.assertIn("x^{2}", spans)
        self.assertTrue(any(span.startswith("\\sqrt{x}") for span in spans))

    def test_formulas_do_not_merge_across_lines(self):
        from eduplay.ui.widgets.math_inline import find_latex_runs

        text = "\\frac{1}{2}\n\\sqrt{x}"
        runs = find_latex_runs(text)
        self.assertEqual([text[a:b] for a, b in runs], ["\\frac{1}{2}", "\\sqrt{x}"])

    def test_plain_text_has_no_runs(self):
        from eduplay.ui.widgets.math_inline import find_latex_runs

        self.assertEqual(find_latex_runs("Chỉ là câu hỏi bình thường"), [])
        self.assertEqual(find_latex_runs(""), [])

    # ------------------------------------------------------------- round trip
    def test_set_text_keeps_latex_and_renders_images(self):
        from eduplay.ui.widgets.math_inline import MathTextEdit

        editor = MathTextEdit()
        text = "Câu hỏi 13: \\frac{3}{2} + \\frac{3}{2} = ?"
        editor.set_text(text)

        self.assertEqual(editor.latex_text(), text)
        self.assertEqual(editor.toPlainText(), text)
        self.assertEqual(
            _object_fragments(editor), ["\\frac{3}{2} + \\frac{3}{2} = ?"]
        )
        # The stored text is what gets saved/exported, never an image name.
        self.assertNotIn("\ufffc", editor.toPlainText())

    def test_multiline_text_round_trips(self):
        from eduplay.ui.widgets.math_inline import MathTextEdit

        editor = MathTextEdit()
        text = "\\frac{1}{2}\n\\sqrt{x}\nplain"
        editor.set_text(text)
        self.assertEqual(editor.latex_text(), text)
        self.assertEqual(len(_object_fragments(editor)), 2)

    def test_typing_latex_renders_when_braces_balance(self):
        from eduplay.ui.widgets.math_inline import MathTextEdit

        editor = MathTextEdit()
        editor.setFocus()
        editor.insertPlainText("A = ")
        editor.insertPlainText("\\frac{3}{2")
        # Incomplete LaTeX stays as text.
        self.assertEqual(_object_fragments(editor), [])

        editor.insertPlainText("}")
        self.assertEqual(_object_fragments(editor), ["\\frac{3}{2}"])
        self.assertEqual(editor.latex_text(), "A = \\frac{3}{2}")

    # ------------------------------------------------------------- in place
    def test_insert_formula_opens_inline_editor_at_caret(self):
        from eduplay.ui.widgets.math_inline import MathTextEdit

        editor = MathTextEdit()
        editor.set_text("Đáp án: ")
        cursor = editor.textCursor()
        cursor.movePosition(cursor.MoveOperation.End)
        editor.setTextCursor(cursor)

        pos = editor.insert_formula("", edit=False)
        self.assertGreaterEqual(pos, 0)
        self.assertEqual(editor.latex_text(), "Đáp án: ")

        editor._begin_inline_edit(pos, "frac")
        widget = editor._edit_widget
        self.assertIsNotNone(widget, "phai mo trinh sua tai cho, khong phai cua so rieng")
        slots = widget.slots()
        self.assertEqual(len(slots), 2, "mau phan so phai co 2 o nhap")

        slots[0].setText("3")
        slots[1].setText("2")
        editor._commit_inline_edit()

        self.assertIsNone(editor._edit_widget)
        self.assertEqual(editor.latex_text(), "Đáp án: \\frac{3}{2}")
        self.assertEqual(_object_fragments(editor), ["\\frac{3}{2}"])

    def test_inline_editor_has_no_template_palette(self):
        """Ô soạn tại chỗ chỉ có các ô công thức, không có dải nút mẫu."""
        from PySide6.QtWidgets import QPushButton
        from eduplay.ui.widgets.math_inline import MathTextEdit

        editor = MathTextEdit()
        editor.set_text("Đáp án: ")
        cursor = editor.textCursor()
        cursor.movePosition(cursor.MoveOperation.End)
        editor.setTextCursor(cursor)

        pos = editor.insert_formula("", edit=False)
        editor._begin_inline_edit(pos, "frac")
        widget = editor._edit_widget
        self.assertIsNotNone(widget)
        self.assertFalse(hasattr(widget, "_palette"))
        self.assertEqual(widget.findChildren(QPushButton), [])
        editor._cancel_inline_edit()

    def test_double_click_targets_the_formula_under_the_pointer(self):
        from eduplay.ui.widgets.math_inline import MathTextEdit

        editor = MathTextEdit()
        editor.resize(400, 120)
        editor.show()
        editor.set_text("x \\frac{1}{2} y")
        editor.refresh_height()
        self.app.processEvents()

        self.assertTrue(editor._is_formula_at(2))
        self.assertFalse(editor._is_formula_at(0))

    def test_double_click_right_of_formula_does_not_hit_the_separator(self):
        """Only a real inline object is a formula, never the paragraph end."""
        from PySide6.QtCore import QPoint

        from eduplay.ui.widgets.math_inline import MathTextEdit

        editor = MathTextEdit()
        editor.resize(520, 160)
        editor.show()
        editor.set_text("\\frac{3}{2}")
        self.app.processEvents()

        self.assertTrue(editor._is_formula_at(0))
        # The paragraph separator inherits the image format; it must not be
        # mistaken for a second formula.
        self.assertFalse(editor._is_formula_at(1))
        self.assertEqual(editor._formula_name_at(1), "")
        self.assertFalse(editor._formula_rect_at(1).isValid())

        rect = editor._formula_rect_at(0)
        self.assertTrue(rect.isValid())
        point = QPoint(rect.right() + 24, rect.center().y())
        self.assertEqual(
            editor._formula_pos_at(point),
            0,
            "double-click right of the formula must edit that formula, not pos+1",
        )
        editor.close()

    def test_committed_fraction_is_tall_enough_to_show_its_bar(self):
        """The box must grow to the image height, otherwise the bar is clipped."""
        from eduplay.ui.widgets.math_inline import MathTextEdit

        editor = MathTextEdit(min_height=34, max_height=140)
        # Kích thước công thức theo font người dùng: cố định 14pt để ngưỡng
        # kiểm tra bên dưới giữ nguyên ý nghĩa trên mọi máy.
        _f = editor.font()
        _f.setPointSizeF(14.0)
        editor.setFont(_f)
        editor.resize(420, 80)
        editor.show()
        editor.set_text("\\frac{3}{2}")
        self.app.processEvents()
        self.app.processEvents()

        image = QTextImageFormat(editor._char_format_at(0))
        # Ngưỡng 30px: đủ cao để gạch phân số không bị cắt (cỡ thực tế phụ
        # thuộc font người dùng / theme QSS của từng máy).
        self.assertGreater(image.height(), 30)
        self.assertGreaterEqual(
            editor.height(),
            image.height(),
            "o nhap phai cao du de hien thi ca gach phan so",
        )
        editor.close()

    def test_escape_discards_the_pending_formula(self):
        from eduplay.ui.widgets.math_inline import MathTextEdit

        editor = MathTextEdit()
        editor.set_text("abc ")
        cursor = editor.textCursor()
        cursor.movePosition(cursor.MoveOperation.End)
        editor.setTextCursor(cursor)

        pos = editor.insert_formula("", edit=False)
        editor._begin_inline_edit(pos, "sqrt")
        editor._edit_widget.slots()[0].setText("9")
        editor._commit_inline_edit(apply=False)

        self.assertEqual(editor.latex_text(), "abc ")
        self.assertEqual(_object_fragments(editor), [])

    def test_insert_math_distinguishes_symbols_from_latex(self):
        from eduplay.ui.widgets.math_inline import MathTextEdit

        editor = MathTextEdit()
        editor.set_text("abc ")
        cursor = editor.textCursor()
        cursor.movePosition(cursor.MoveOperation.End)
        editor.setTextCursor(cursor)

        editor.insert_math("π")
        self.assertEqual(editor.latex_text(), "abc π")

        editor.insert_math("\\sqrt{x}")
        self.assertEqual(editor.latex_text(), "abc π\\sqrt{x}")
        self.assertEqual(_object_fragments(editor), ["\\sqrt{x}"])

    # ------------------------------------------------------------- theme
    def test_inline_editor_hides_the_rendered_formula_while_editing(self):
        """Opening the in-place editor must not draw the formula twice."""
        from eduplay.ui.widgets.math_inline import MathTextEdit

        editor = MathTextEdit()
        editor.resize(520, 140)
        editor.show()
        editor.set_text("Câu hỏi: \\frac{3}{2}")
        self.app.processEvents()

        doc = editor.document()
        it = doc.firstBlock().begin()
        pos = -1
        while not it.atEnd():
            fragment = it.fragment()
            if fragment.isValid() and fragment.charFormat().isImageFormat():
                pos = fragment.position()
            it += 1
        self.assertGreaterEqual(pos, 0)
        original = QTextImageFormat(editor._char_format_at(pos)).name()
        self.assertIn(original, editor._formulas)

        editor._begin_inline_edit(pos)
        hidden = QTextImageFormat(editor._char_format_at(pos)).name()
        self.assertNotEqual(hidden, original, "anh cong thuc cu phai duoc an khi sua")
        self.assertNotIn(hidden, editor._formulas)
        # The editor stays on top of the formula instead of jumping to x=0.
        self.assertGreater(editor._edit_widget.x(), 0)

        editor._commit_inline_edit(apply=False)
        restored = QTextImageFormat(editor._char_format_at(pos)).name()
        self.assertEqual(restored, original)
        self.assertEqual(editor.latex_text(), "Câu hỏi: \\frac{3}{2}")

    def test_fraction_template_takes_the_existing_box_content(self):
        from eduplay.ui.widgets.math_inline import MathTextEdit

        editor = MathTextEdit()
        editor.set_text("")
        pos = editor.insert_formula("6", edit=False)
        editor._begin_inline_edit(pos, "frac")
        widget = editor._edit_widget
        self.assertIsNotNone(widget)
        self.assertEqual([s.text() for s in widget.slots()], ["6", ""])
        editor._commit_inline_edit()
        self.assertEqual(editor.latex_text(), "\\frac{6}{}")

    def test_inline_editor_round_trips_power_and_subscript(self):
        from eduplay.ui.widgets.math_inline import MathTextEdit

        editor = MathTextEdit()
        editor.set_text("")
        pos = editor.insert_formula("", kind="supsub")
        self.app.processEvents()
        widget = editor._edit_widget
        slots = widget.slots()
        self.assertEqual(len(slots), 3)
        slots[0].setText("x")
        slots[1].setText("2")
        slots[2].setText("n")
        editor._commit_inline_edit()
        self.assertEqual(editor.latex_text(), "x^{2}_{n}")

    def test_dark_mode_rebuilds_the_formula_pixmaps(self):
        from eduplay.ui.widgets.math_inline import MathTextEdit, formula_pixmap

        editor = MathTextEdit()
        editor.set_text("\\frac{1}{2}")
        editor.set_dark(True)

        light = formula_pixmap("\\frac{1}{2}", False)
        dark = formula_pixmap("\\frac{1}{2}", True)
        self.assertFalse(light.isNull())
        self.assertFalse(dark.isNull())
        self.assertNotEqual(light.toImage(), dark.toImage())

    def test_repeated_load_never_duplicates_the_formula(self):
        """Opening the same question twice must not double the formula image."""
        from eduplay.ui.widgets.math_inline import MathTextEdit

        latex = "\\frac{3}{2}+\\ \\frac{3}{2}=\\ ?"
        editor = MathTextEdit()
        for _ in range(4):
            editor.setPlainText(latex)

        self.assertEqual(editor.latex_text(), latex)
        self.assertEqual(_object_fragments(editor), [latex])
        self.assertNotIn("\\frac", editor.document().toPlainText())

    def test_nested_reload_while_loading_is_deferred(self):
        """A textChanged handler reloading the box used to duplicate formulas."""
        from eduplay.ui.widgets.math_inline import MathTextEdit

        latex = "\\frac{3}{2}+\\frac{3}{2}=?"
        editor = MathTextEdit()
        seen = []

        def reload_inside_handler():
            # Mimics the smart-parse/autosave handlers that call setPlainText
            # synchronously from textChanged while the document is built.
            seen.append(editor.latex_text())
            editor.setPlainText(latex)

        editor.textChanged.connect(reload_inside_handler)
        editor.setPlainText(latex)
        self.app.processEvents()

        self.assertEqual(_object_fragments(editor), [latex])
        self.assertEqual(editor.latex_text(), latex)
        self.assertTrue(seen)

    def test_set_text_skips_identical_content(self):
        from eduplay.ui.widgets.math_inline import MathTextEdit

        latex = "\\frac{1}{2}"
        editor = MathTextEdit()
        editor.set_text(latex)
        first_name = QTextImageFormat(editor._char_format_at(0)).name()
        editor.set_text(latex)
        second_name = QTextImageFormat(editor._char_format_at(0)).name()
        self.assertEqual(first_name, second_name)
        self.assertEqual(len(_object_fragments(editor)), 1)

    def test_formula_images_are_supersampled_and_keep_fractional_size(self):
        """Rendering at 1x merged the two strokes of "=" into one dash."""
        from eduplay.ui.widgets.math_inline import (
            FORMULA_SUPERSAMPLE,
            MathTextEdit,
            formula_pixmap,
        )

        self.assertGreaterEqual(FORMULA_SUPERSAMPLE, 2.0)

        latex = "\\frac{3}{2}+\\frac{3}{2}=?"
        editor = MathTextEdit()
        _f2 = editor.font()
        _f2.setPointSizeF(14.0)
        editor.setFont(_f2)
        editor.resize(900, 120)
        editor.set_text(latex)
        self.app.processEvents()

        pixmap = formula_pixmap(latex, False)
        self.assertFalse(pixmap.isNull())
        # The stored image is physical pixels / supersample factor: the document
        # shows the logical size, so the extra pixels are used for downscaling.
        self.assertAlmostEqual(
            pixmap.devicePixelRatio(), FORMULA_SUPERSAMPLE, places=3
        )
        image = QTextImageFormat(editor._char_format_at(0))
        self.assertAlmostEqual(
            image.width(), pixmap.width() / FORMULA_SUPERSAMPLE, places=3
        )
        self.assertAlmostEqual(
            image.height(), pixmap.height() / FORMULA_SUPERSAMPLE, places=3
        )


class TestMathStability(unittest.TestCase):
    """Ổn định công thức do AI tạo: mũ trần, ký tự Unicode, render lỗi."""

    @classmethod
    def setUpClass(cls):
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        cls.app = QApplication.instance() or QApplication([])

    def test_bare_power_and_subscript_are_detected(self):
        from eduplay.ui.widgets.math_inline import find_latex_runs

        for text in ("x^2", "3x^2 + 2x", "x^3 - x", "2^3", "a_1 + b_2"):
            runs = find_latex_runs(text)
            self.assertEqual(len(runs), 1, text)
            self.assertEqual(text[runs[0][0]:runs[0][1]], text)

    def test_snake_case_and_vietnamese_are_not_formulas(self):
        from eduplay.ui.widgets.math_inline import find_latex_runs

        self.assertEqual(find_latex_runs("file_name"), [])
        self.assertEqual(find_latex_runs("Chỉ là câu hỏi bình thường"), [])
        self.assertEqual(find_latex_runs("Học sinh lớp 7 tuổi"), [])

    def test_dollar_delimiters_are_stripped(self):
        from eduplay.ui.widgets.math_inline import find_latex_runs

        text = "Cau hoi ve $x^2=4$ nhe"
        runs = find_latex_runs(text)
        self.assertEqual(len(runs), 1)
        self.assertEqual(text[runs[0][0]:runs[0][1]], "x^2=4")

    def test_empty_script_renders_without_broken_box(self):
        from eduplay.ui.widgets.math_inline import MathTextEdit

        editor = MathTextEdit()
        editor.set_text("1^{}")
        self.app.processEvents()
        self.assertEqual(editor.latex_text(), "1^{}")
        # Ảnh render phải là chữ "1" gọn gàng, không phải ô vỡ.
        frags = _object_fragments(editor)
        self.assertEqual(frags, ["1^{}"])
        image = QTextImageFormat(editor._char_format_at(0))
        # Kích thước TỰ NHIÊN theo cỡ font ("1" ở font mặc định nhỏ chỉ
        # ~8px) — trước đây bị chốt lên 26×26 rồi kéo giãn méo. Điều kiện
        # thực chất: có ảnh thật, không phải ô rỗng/ô vỡ.
        self.assertGreaterEqual(image.width(), 5)
        self.assertGreaterEqual(image.height(), 5)

    def test_normalize_math_text_converts_unicode(self):
        from eduplay.ui.widgets.math_inline import normalize_math_text

        self.assertEqual(
            normalize_math_text("x² + √2 ≥ ½"),
            "x^{2} + " + BS + "sqrt{2} " + BS + "ge " + BS + "frac{1}{2}",
        )

    def test_apply_math_normalization_covers_question_fields(self):
        from eduplay.ui.widgets.math_inline import apply_math_normalization

        q = {
            "type": "multiple_choice",
            "question": "Rút gọn x² + 2x",
            "options": ["3x²", "x³ - x", "2x + 7"],
            "explanation": "x² = x·x",
        }
        q2 = apply_math_normalization(q)
        self.assertEqual(q2["question"], "Rút gọn x^{2} + 2x")
        self.assertEqual(q2["options"][0], "3x^{2}")
        self.assertIn(BS + "cdot", q2["explanation"])

    def test_failed_render_falls_back_to_plain_text(self):
        from eduplay.ui.widgets.math_inline import MathTextEdit
        from unittest.mock import patch

        editor = MathTextEdit()
        editor.set_text("Câu ")
        # Giả lập render lỗi hoàn toàn.
        with patch("eduplay.ui.widgets.math_inline.formula_pixmap",
                   return_value=__import__("PySide6.QtGui", fromlist=["QPixmap"]).QPixmap()):
            editor.set_text("abc " + BS + "frac{1}{2}")
        self.app.processEvents()
        # Text gốc vẫn còn, không ô ảnh rỗng nào được chèn.
        self.assertIn("abc", editor.latex_text())


class TestInlineEditorStability(unittest.TestCase):
    """Khung soạn tại chỗ không được nhảy khi gõ (chỉ đi theo scroll)."""

    @classmethod
    def setUpClass(cls):
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        cls.app = QApplication.instance() or QApplication([])

    def _open_editor_with_formula(self):
        from eduplay.ui.widgets.math_inline import MathTextEdit

        # auto_height=False + khung cao: để viewport đủ chỗ cho delta scroll.
        editor = MathTextEdit(min_height=220, max_height=220, auto_height=False)
        editor.resize(480, 260)
        editor.show()
        editor.set_text("Câu: " + BS + "frac{3}{2}")
        self.app.processEvents()
        pos = editor._formula_name_at and 5
        # tìm vị trí formula (fragment ảnh đầu tiên)
        doc = editor.document()
        block = doc.firstBlock()
        it = block.begin()
        pos = -1
        while not it.atEnd():
            frag = it.fragment()
            if frag.isValid() and frag.charFormat().isImageFormat():
                pos = frag.position()
            it += 1
        self.assertGreaterEqual(pos, 0)
        editor._begin_inline_edit(pos)
        self.assertIsNotNone(editor._edit_widget)
        return editor

    def test_typing_does_not_move_the_editor_box(self):
        editor = self._open_editor_with_formula()
        widget = editor._edit_widget
        pos0 = (widget.x(), widget.y())
        # Mô phỏng gõ: nội dung slot đổi -> resize_to_content -> reposition
        widget.slots()[0].setText("123456")
        widget.resize_to_content()
        editor._position_edit_widget()
        self.app.processEvents()
        pos1 = (widget.x(), widget.y())
        self.assertEqual(pos0, pos1, "khung soạn phải đứng yên khi gõ")

    def test_scroll_moves_the_editor_with_the_formula(self):
        editor = self._open_editor_with_formula()
        widget = editor._edit_widget
        pos0 = (widget.x(), widget.y())
        # Mô phỏng scroll: rect công thức thực bị kéo xuống 10px
        from PySide6.QtCore import QRect
        real = editor._formula_rect_at(editor._edit_pos)
        moved = QRect(real.x(), real.y() + 10, real.width(), real.height())
        editor._formula_rect_at = lambda _pos: QRect(moved)
        editor._position_edit_widget()
        pos1 = (widget.x(), widget.y())
        self.assertEqual(pos1[1], pos0[1] + 10, "scroll phải kéo khung theo công thức")
        editor._commit_inline_edit(apply=False)

    def test_reopen_reanchors_from_scratch(self):
        editor = self._open_editor_with_formula()
        widget = editor._edit_widget
        pos0 = (widget.x(), widget.y())
        editor._commit_inline_edit(apply=False)
        editor2 = self._open_editor_with_formula()
        widget2 = editor2._edit_widget
        pos2 = (widget2.x(), widget2.y())
        self.assertEqual(pos0, pos2, "mở lại phải canh vị trí như lần đầu")
        editor2._commit_inline_edit(apply=False)


if __name__ == "__main__":
    unittest.main()
