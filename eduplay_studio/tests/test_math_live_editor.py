import os
import sys
import time
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))


class TestMathLiveEditor(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        from eduplay.ui.widgets.math_live import web_math_available

        if not web_math_available():
            raise unittest.SkipTest("MathLive/QtWebEngine not available")

    def setUp(self):
        # Other test modules switch the dialog to the pure-Qt editor and leave
        # the flag behind; opt back in explicitly so this module does not depend
        # on discovery order.
        from eduplay.ui.widgets.math_formula_dialog import MathFormulaDialog

        self._flags = (MathFormulaDialog.use_web_editor, MathFormulaDialog.preview_enabled)
        MathFormulaDialog.use_web_editor = True
        MathFormulaDialog.preview_enabled = True

    def tearDown(self):
        from eduplay.ui.widgets.math_formula_dialog import MathFormulaDialog

        MathFormulaDialog.use_web_editor, MathFormulaDialog.preview_enabled = self._flags

    def make_editor(self):
        from eduplay.ui.widgets.math_live import MathLiveEditor

        editor = MathLiveEditor()
        editor.resize(640, 200)
        editor.show()
        self.assertTrue(self.wait_ready(editor), "MathLive khong khoi dong kip")
        return editor

    def wait_ready(self, editor, timeout=10.0):
        deadline = time.time() + timeout
        while time.time() < deadline:
            self.app.processEvents()
            if editor.is_ready:
                return True
            time.sleep(0.02)
        return editor.is_ready

    def wait_latex(self, editor, expected, timeout=5.0):
        deadline = time.time() + timeout
        while time.time() < deadline:
            self.app.processEvents()
            if editor.latex() == expected:
                return True
            time.sleep(0.02)
        return editor.latex() == expected

    def drop(self, widget):
        widget.deleteLater()
        for _ in range(3):
            self.app.processEvents()

    # ------------------------------------------------------------------
    def test_roundtrips_existing_latex(self):
        editor = self.make_editor()
        try:
            for latex in (r"\frac{3}{2}", r"\sqrt[3]{x^{2}+1}", r"\text{H}_2\text{O}", r"\left(a;b\right)"):
                editor.set_latex(latex)
                self.assertTrue(self.wait_latex(editor, latex), (latex, editor.latex()))
        finally:
            self.drop(editor)

    def test_template_creates_real_empty_slots(self):
        editor = self.make_editor()
        try:
            editor.clear()
            self.assertTrue(self.wait_latex(editor, ""))
            editor.apply_kind("frac")
            self.assertTrue(self.wait_latex(editor, r"\frac{}{}"), editor.latex())

            editor.clear()
            self.assertTrue(self.wait_latex(editor, ""))
            editor.apply_kind("sqrt")
            self.assertTrue(self.wait_latex(editor, r"\sqrt{}"), editor.latex())
        finally:
            self.drop(editor)

    def test_symbols_and_snippets_insert_as_latex(self):
        editor = self.make_editor()
        try:
            editor.clear()
            self.assertTrue(self.wait_latex(editor, ""))
            editor.insert_symbol("±")
            self.assertTrue(self.wait_latex(editor, r"\pm"), editor.latex())

            editor.clear()
            self.assertTrue(self.wait_latex(editor, ""))
            editor.insert_snippet(r"\text{H}_2\text{O}")
            self.assertTrue(self.wait_latex(editor, r"\text{H}_2\text{O}"), editor.latex())
        finally:
            self.drop(editor)

    def test_dialog_uses_live_editor_by_default(self):
        from eduplay.ui.widgets.math_formula_dialog import MathFormulaDialog
        from eduplay.ui.widgets.math_live import MathLiveEditor

        dialog = MathFormulaDialog(initial=r"\frac{13}{xy}")
        try:
            self.assertIsInstance(dialog.editor, MathLiveEditor)
            self.assertIn("frac", dialog.formula())

            self.assertTrue(self.wait_ready(dialog.editor))
            self.assertEqual(dialog.formula(), r"\frac{13}{xy}")

            dialog._clear_canvas()
            dialog._apply_structure("sqrt")
            self.assertTrue(self.wait_latex(dialog.editor, r"\sqrt{}"), dialog.formula())
            self.assertEqual(dialog.latex_view.text(), r"\sqrt{}")
        finally:
            self.drop(dialog)

    def test_dialog_falls_back_to_structure_editor_when_disabled(self):
        from eduplay.ui.widgets.math_formula_dialog import MathFormulaDialog
        from eduplay.ui.widgets.math_structure import StructureEditor

        previous = MathFormulaDialog.preview_enabled
        MathFormulaDialog.preview_enabled = False
        try:
            dialog = MathFormulaDialog(initial=r"\frac{1}{2}")
            try:
                self.assertIsInstance(dialog.editor, StructureEditor)
                self.assertEqual(dialog.formula(), r"\frac{1}{2}")
            finally:
                self.drop(dialog)
        finally:
            MathFormulaDialog.preview_enabled = previous


if __name__ == "__main__":
    unittest.main()
