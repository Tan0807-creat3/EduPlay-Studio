import os
import sys
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication


sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))


class TestMathStructureEditor(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        cls.app = QApplication.instance() or QApplication([])

    def make_editor(self):
        from eduplay.ui.widgets.math_structure import StructureEditor

        editor = StructureEditor()
        editor.resize(420, 120)
        editor.show()
        for _ in range(3):
            self.app.processEvents()
        return editor

    def drop(self, widget):
        # deleteLater only runs in the event loop; without this, stale windows
        # keep the "active window" slot and steal focus from newer editors.
        widget.deleteLater()
        for _ in range(3):
            self.app.processEvents()

    def test_text_conversion_keeps_symbols_and_vietnamese(self):
        from eduplay.ui.widgets.math_structure import latex_from_text

        self.assertEqual(latex_from_text("123"), "123")
        self.assertEqual(latex_from_text("≤"), "\\leq")
        self.assertEqual(latex_from_text("π"), "\\pi")
        self.assertIn("\\text{", latex_from_text("nhiệt độ"))
        self.assertEqual(latex_from_text(""), "")

    def test_fraction_template_creates_typeable_boxes(self):
        editor = self.make_editor()
        try:
            editor.apply_kind("frac")
            self.assertEqual(editor.latex(), "\\frac{}{}")
            slots = editor.slots()
            self.assertEqual(len(slots), 2, "phan so phai co o tu va o mau")

            slots[0].setText("3")
            slots[1].setText("2")
            self.assertEqual(editor.latex(), "\\frac{3}{2}")
        finally:
            self.drop(editor)

    def test_tab_moves_between_boxes_and_continues_after_structure(self):
        from PySide6.QtTest import QTest

        editor = self.make_editor()
        try:
            editor.apply_kind("frac")
            numerator = editor.slots()[0]
            editor.focus_slot(numerator)
            QTest.keyClicks(numerator, "1")
            QTest.keyClick(numerator, Qt.Key_Tab)
            denominator = QApplication.focusWidget()
            self.assertIsNot(denominator, numerator)
            QTest.keyClicks(denominator, "4")
            self.assertEqual(editor.latex(), "\\frac{1}{4}")

            # Leaving the last box appends a continuation box after the
            # fraction, exactly like pressing Right in Word.
            QTest.keyClick(denominator, Qt.Key_Right)
            self.assertGreaterEqual(len(editor.slots()), 3)
            QTest.keyClicks(QApplication.focusWidget(), "+")
            self.assertTrue(editor.latex().endswith("+"))
        finally:
            self.drop(editor)

    def test_inserting_template_mid_text_keeps_tail_outside(self):
        editor = self.make_editor()
        try:
            slot = editor.slots()[0]
            slot.setText("x+y")
            slot.setCursorPosition(2)
            editor.apply_kind("frac")
            self.assertEqual(editor.latex(), "x+\\frac{}{}y")
            self.assertEqual(len(editor.slots()), 4)
        finally:
            self.drop(editor)

    def test_selection_is_wrapped_into_new_structure(self):
        editor = self.make_editor()
        try:
            slot = editor.slots()[0]
            slot.setText("3+4")
            slot.setSelection(0, 1)
            editor.apply_kind("sqrt")
            self.assertEqual(editor.latex(), "\\sqrt{3}+4")
        finally:
            self.drop(editor)

    def test_backspace_on_empty_box_removes_structure(self):
        from PySide6.QtTest import QTest

        editor = self.make_editor()
        try:
            editor.apply_kind("sqrt")
            self.assertEqual(editor.latex(), "\\sqrt{}")
            empty = editor.slots()[0]
            editor.focus_slot(empty)
            QTest.keyClick(empty, Qt.Key_Backspace)
            self.assertNotIn("\\sqrt", editor.latex())
            self.assertGreaterEqual(len(editor.slots()), 1)
        finally:
            self.drop(editor)

    def test_set_latex_roundtrip(self):
        cases = [
            r"\frac{3}{2}",
            r"\sqrt{x}",
            r"\sqrt[3]{x}",
            r"x^{2}",
            r"x_{n+1}",
            r"\sum_{i=1}^{n} a_{i}",
            r"\iint_{D} f(x;y)",
            r"\oint_{C} \vec{F}",
            r"\left(a;b\right)",
            r"\overline{AB}",
            r"\widehat{ABC}",
            r"\widehat{A}",
            r"\hat{A}",
            r"\widetilde{xy}",
            r"A=40^{\circ}",
            r"\text{H}_{2}\text{O}",
            r"\text{H}_{2}\text{O}+x",
        ]
        for latex in cases:
            editor = self.make_editor()
            try:
                editor.set_latex(latex)
                self.assertEqual(editor.latex(), latex, latex)
            finally:
                self.drop(editor)

    def test_chemistry_preset_becomes_real_subscripts(self):
        editor = self.make_editor()
        try:
            editor.insert_snippet(r"\text{H}_2\text{O}")
            self.assertEqual(editor.latex(), r"\text{H}_{2}\text{O}")
            self.assertGreaterEqual(len(editor.slots()), 3)
        finally:
            self.drop(editor)

    def test_structure_button_draws_without_errors(self):
        from eduplay.ui.widgets.math_structure import StructureButton

        for kind in ("frac", "sqrt", "root", "sup", "sub", "supsub", "sum", "prod",
                     "int", "iint", "oint", "paren", "abs", "bracket", "overline",
                     "widehat", "vec"):
            button = StructureButton(kind, tooltip=kind)
            button.resize(78, 58)
            pixmap = button.grab()
            self.assertFalse(pixmap.isNull(), kind)

    def test_angle_hat_uses_wide_accent_not_arrow(self):
        from eduplay.ui.widgets.math_structure import _Over, _WideAccent

        editor = self.make_editor()
        try:
            editor.set_latex(r"\widehat{ABC}")
            self.assertEqual(editor.latex(), r"\widehat{ABC}")
            over = editor.findChild(_Over)
            self.assertIsNotNone(over)
            self.assertIsInstance(over._mark, _WideAccent)
            self.assertEqual(over._mark._style, "hat")

            editor.set_latex(r"\vec{AB}")
            over = editor.findChild(_Over)
            self.assertEqual(over._mark.__class__.__name__, "QLabel")
        finally:
            self.drop(editor)

    def test_dialog_can_be_seeded_with_existing_latex(self):
        from eduplay.ui.widgets.math_formula_dialog import MathFormulaDialog

        MathFormulaDialog.preview_enabled = False
        dialog = MathFormulaDialog(initial=r"\frac{13}{xy}")
        try:
            self.assertEqual(dialog.formula(), r"\frac{13}{xy}")
            self.assertEqual(len(dialog.editor.slots()), 2)
            dialog.set_formula(r"\sqrt{a+b}")
            self.assertEqual(dialog.formula(), r"\sqrt{a+b}")
        finally:
            self.drop(dialog)


if __name__ == "__main__":
    unittest.main()
