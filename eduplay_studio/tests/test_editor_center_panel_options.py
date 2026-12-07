import os
import sys
import unittest

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QLabel, QPushButton, QTextEdit

from eduplay.ui.widgets.math_inline import MathTextEdit


sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))


class TestEditorCenterPanelOptions(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        os.environ.setdefault("EDUPLAY_NO_MATH_PREVIEW", "1")
        cls.app = QApplication.instance() or QApplication([])

        # Never spin up the (blocking) web-engine preview while testing.
        from eduplay.ui.widgets.math_formula_dialog import MathFormulaDialog

        MathFormulaDialog.preview_enabled = False

    def test_edit_option_uses_embedded_editor_widget(self):
        from eduplay.ui.widgets.editor_center_panel import EditorCenterPanel

        panel = EditorCenterPanel()
        item = panel.options_list.item(1)
        panel.edit_option(item)
        row_widget = panel.options_list.itemWidget(item)

        self.assertIsNotNone(row_widget)
        self.assertIs(panel.options_list.currentItem(), item)
        self.assertIsNotNone(row_widget.findChild(MathTextEdit, "optionEditor"))
        self.assertIsNotNone(row_widget.findChild(QPushButton, "answerDeleteButton"))
        self.assertEqual(item.text(), "")

    def test_add_option_creates_embedded_editor_widget(self):
        from eduplay.ui.widgets.editor_center_panel import EditorCenterPanel

        panel = EditorCenterPanel()
        start_count = panel.options_list.count()
        panel.add_option()

        self.assertEqual(panel.options_list.count(), start_count + 1)
        new_item = panel.options_list.item(start_count)
        row_widget = panel.options_list.itemWidget(new_item)

        self.assertIs(panel.options_list.currentItem(), new_item)
        self.assertIsNotNone(row_widget)
        self.assertIsNotNone(row_widget.findChild(MathTextEdit, "optionEditor"))
        self.assertEqual(new_item.text(), "")

    def test_correct_option_uses_round_indicator_and_no_green_selection_highlight(self):
        from eduplay.ui.widgets.editor_center_panel import EditorCenterPanel

        panel = EditorCenterPanel()
        panel.toggle_correct_option(panel.options_list.item(1))
        row_widget = panel.options_list.itemWidget(panel.options_list.item(1))
        correct_btn = row_widget.findChild(QPushButton, "optionCorrectButton")

        self.assertTrue(correct_btn.isCheckable())
        self.assertTrue(correct_btn.isChecked())
        self.assertEqual(correct_btn.text(), "✓")
        # Kiểu nút ✓ giờ nằm trong _ROW_QSS ở cấp danh sách (đồng bộ theme),
        # không còn đặt per-instance trên từng nút.
        list_qss = panel.options_list.styleSheet()
        self.assertIn("optionCorrectButton", list_qss)
        self.assertIn("border-radius: 12px", list_qss)
        self.assertIn("QListWidget::item:selected", list_qss)
        self.assertIn("background: transparent", list_qss)

    def test_clicking_round_button_marks_option_correct(self):
        from eduplay.ui.widgets.editor_center_panel import EditorCenterPanel

        panel = EditorCenterPanel()
        row_widget = panel.options_list.itemWidget(panel.options_list.item(2))
        correct_btn = row_widget.findChild(QPushButton, "optionCorrectButton")

        self.assertFalse(correct_btn.isChecked())
        correct_btn.click()

        second_data = panel.options_list.item(2).data(256)
        first_data = panel.options_list.item(0).data(256)
        self.assertTrue(correct_btn.isChecked())
        self.assertTrue(second_data["correct"])
        self.assertFalse(first_data["correct"])

    def test_multiple_choice_list_is_large_enough_for_four_answers_without_scroll(self):
        from eduplay.ui.widgets.editor_center_panel import EditorCenterPanel

        panel = EditorCenterPanel()
        row_height = panel.options_list.itemWidget(panel.options_list.item(0)).height()
        # Qt applies ``setSpacing`` around every item, so a row slot is
        # ``row_height + 2 * spacing`` (the old formula only counted the gaps
        # between rows and clipped the last answer).
        expected_height = 4 * (row_height + 2 * panel.options_list.spacing())

        self.assertGreaterEqual(panel.options_list.minimumHeight(), expected_height)
        self.assertGreaterEqual(row_height, 36)

    def test_answers_list_scrolls_and_never_clips_when_rows_exceed_limit(self):
        from eduplay.ui.widgets.editor_center_panel import EditorCenterPanel

        panel = EditorCenterPanel()
        panel.resize(1100, 800)
        panel.show()
        panel.stacked_widget.setCurrentIndex(0)
        app = QApplication.instance()
        for _ in range(10):
            app.processEvents()

        for _ in range(3):
            panel.add_option()
        for _ in range(15):
            app.processEvents()

        options_list = panel.options_list
        page = panel.options_stacked.currentWidget()
        self.assertEqual(options_list.count(), 7)
        # 4 rows visible, the rest reachable through the inner scrollbar.
        self.assertGreater(options_list.verticalScrollBar().maximum(), 0)
        self.assertGreaterEqual(
            panel.options_stacked.height(),
            page.minimumHeight(),
            "hop dap an bi ep nho lam cat dong cuoi",
        )

        options_list.verticalScrollBar().setValue(options_list.verticalScrollBar().maximum())
        for _ in range(5):
            app.processEvents()
        last_rect = options_list.visualItemRect(options_list.item(options_list.count() - 1))
        self.assertLessEqual(last_rect.bottom(), options_list.viewport().height() + 2)
        panel.close()

    def test_delete_option_button_removes_answer_row(self):
        from eduplay.ui.widgets.editor_center_panel import EditorCenterPanel

        panel = EditorCenterPanel()
        start_count = panel.options_list.count()
        item = panel.options_list.item(0)
        row_widget = panel.options_list.itemWidget(item)
        delete_btn = row_widget.findChild(QPushButton, "answerDeleteButton")

        self.assertFalse(delete_btn.isVisible())
        delete_btn.click()

        self.assertEqual(panel.options_list.count(), start_count - 1)

    def test_matching_pair_uses_two_columns_and_supports_delete(self):
        from eduplay.ui.widgets.editor_center_panel import EditorCenterPanel

        panel = EditorCenterPanel()
        panel._set_question_type("matching")
        start_count = panel.matching_pairs_list.count()
        panel.add_option()

        item = panel.matching_pairs_list.item(start_count)
        row_widget = panel.matching_pairs_list.itemWidget(item)
        left_editor = row_widget.findChild(MathTextEdit, "matchingLeftEditor")
        right_editor = row_widget.findChild(MathTextEdit, "matchingRightEditor")
        delete_btn = row_widget.findChild(QPushButton, "answerDeleteButton")

        self.assertIsNotNone(left_editor)
        self.assertIsNotNone(right_editor)
        self.assertEqual(item.text(), "")
        self.assertFalse(panel.bulk_options_btn.isVisible())
        self.assertIn("QListWidget::item:selected", panel.matching_pairs_list.styleSheet())
        self.assertIn("background: transparent", panel.matching_pairs_list.styleSheet())

        left_editor.setPlainText("Danh bạn")
        right_editor.setPlainText("Gây tổn thương thể chất")
        data = panel.get_question_data()
        self.assertEqual(data["pairs"][-1]["left"], "Danh bạn")
        self.assertEqual(data["pairs"][-1]["right"], "Gây tổn thương thể chất")

        delete_btn.click()
        self.assertEqual(panel.matching_pairs_list.count(), start_count)

    def test_multiline_editor_enter_adds_line_and_frame_grows(self):
        from eduplay.ui.widgets.editor_center_panel import EditorCenterPanel

        panel = EditorCenterPanel()
        item = panel.options_list.item(0)
        row_widget = panel.options_list.itemWidget(item)
        editor = row_widget.findChild(MathTextEdit, "optionEditor")
        self.assertIsInstance(editor, MathTextEdit)

        editor.setPlainText("Mot dong don gian")
        single_height = row_widget.height()
        editor.setPlainText("Mot dong don gian\nDong thu hai sau Enter")
        editor.refresh_height()

        self.assertIn("\n", editor.toPlainText())
        self.assertGreater(row_widget.height(), single_height)

    def test_multiline_editor_wraps_instead_of_scrolling(self):
        from eduplay.ui.widgets.editor_center_panel import EditorCenterPanel

        panel = EditorCenterPanel()
        item = panel.options_list.item(0)
        row_widget = panel.options_list.itemWidget(item)
        editor = row_widget.findChild(MathTextEdit, "optionEditor")
        editor.setPlainText("Cau tra loi rat dai lam de tuong dich chuyen thanh nhieu dong lien tuc")
        editor.refresh_height()

        self.assertEqual(editor.lineWrapMode(), QTextEdit.LineWrapMode.WidgetWidth)
        self.assertEqual(editor.horizontalScrollBarPolicy(), Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

    def test_typing_order_not_reversed_by_signal_roundtrip(self):
        from PySide6.QtTest import QTest
        from eduplay.ui.widgets.editor_center_panel import EditorCenterPanel

        panel = EditorCenterPanel()
        panel.show()
        QTest.qWaitForWindowExposed(panel)
        app = QApplication.instance()
        row_widget = panel.options_list.itemWidget(panel.options_list.item(0))
        editor = row_widget.editor

        # Start from an empty field; each keystroke round-trips through the
        # panel state sync. Identical text must not be rewritten (the caret
        # would jump to the front and produce reversed typing).
        editor.setPlainText("")
        app.processEvents()
        QTest.keyClicks(editor, "abc", delay=5)
        app.processEvents()

        self.assertEqual(editor.toPlainText(), "abc")
        self.assertEqual(editor.textCursor().position(), 3)
        data = panel.get_question_data()
        first_option = data["options"][0]
        if isinstance(first_option, dict):
            self.assertEqual(first_option["text"], "abc")
        else:
            self.assertEqual(first_option, "abc")

    def test_matching_typing_order_not_reversed(self):
        from PySide6.QtTest import QTest
        from eduplay.ui.widgets.editor_center_panel import EditorCenterPanel

        panel = EditorCenterPanel()
        panel.show()
        QTest.qWaitForWindowExposed(panel)
        app = QApplication.instance()
        panel._set_question_type("matching")
        start_count = panel.matching_pairs_list.count()
        panel.add_option()

        item = panel.matching_pairs_list.item(start_count)
        row_widget = panel.matching_pairs_list.itemWidget(item)
        left_editor = row_widget.left_editor

        left_editor.setPlainText("")
        app.processEvents()
        QTest.keyClicks(left_editor, "xy", delay=5)
        app.processEvents()

        self.assertEqual(left_editor.toPlainText(), "xy")
        self.assertEqual(left_editor.textCursor().position(), 2)

    def test_fill_blank_question_hint_and_placeholder_follow_selected_type(self):
        from eduplay.ui.widgets.editor_center_panel import EditorCenterPanel

        panel = EditorCenterPanel()
        fill_blank_btn = panel.question_type_group.button(2)
        multiple_choice_btn = panel.question_type_group.button(0)

        self.assertTrue(panel.fill_blank_question_hint.isHidden())
        self.assertNotIn("___", panel.question_text.placeholderText())

        fill_blank_btn.setChecked(True)
        panel.on_question_type_changed(fill_blank_btn)

        self.assertFalse(panel.fill_blank_question_hint.isHidden())
        self.assertIn("___", panel.fill_blank_question_hint.text())
        self.assertIn("___", panel.question_text.placeholderText())

        multiple_choice_btn.setChecked(True)
        panel.on_question_type_changed(multiple_choice_btn)

        self.assertTrue(panel.fill_blank_question_hint.isHidden())
        self.assertNotIn("___", panel.question_text.placeholderText())

    def test_answer_editors_expose_math_toolbar(self):
        from eduplay.ui.widgets.editor_center_panel import EditorCenterPanel, MathToolbar

        panel = EditorCenterPanel()

        # Question/explanation boxes are plain text fields too.
        for name in ("question_text", "explanation_text"):
            editor = getattr(panel, name)
            self.assertIsInstance(editor, MathTextEdit, f"{name} phai la MathTextEdit")
            holder = editor.parentWidget()
            self.assertIsNotNone(
                holder.findChild(MathToolbar) if holder else None,
                f"{name} thieu nut Toan/Hoa",
            )

        # Fill-blank (index 2) and short-answer (index 4) answer editors
        for index in (2, 4):
            page = panel.options_stacked.widget(index)
            self.assertTrue(
                page.findChildren(MathToolbar), f"o dap an {index} thieu nut Toan/Hoa"
            )

        option_row = panel.options_list.itemWidget(panel.options_list.item(0))
        self.assertIsNotNone(option_row.findChild(MathToolbar), "o dap an trac nghiem thieu nut Toan/Hoa")

        panel._set_question_type("matching")
        matching_row = panel.matching_pairs_list.itemWidget(panel.matching_pairs_list.item(0))
        self.assertEqual(
            len(matching_row.findChildren(MathToolbar)), 2, "o noi cot phai co 2 nut Toan/Hoa"
        )

    def test_math_toolbar_is_a_single_dropdown(self):
        """Chỉ còn một nút ∑: bấm là bung dropdown ngay, không chia 2 nút."""
        from eduplay.ui.widgets.editor_center_panel import MathToolbar

        toolbar = MathToolbar()
        structures, inserted = [], []
        toolbar.structure_requested.connect(lambda kind: structures.append(kind))
        toolbar.insert_requested.connect(lambda text: inserted.append(text))

        self.assertFalse(toolbar.popup.isVisible())
        toolbar.btn.click()
        self.assertTrue(toolbar.popup.isVisible(), "bam nut ∑ phai mo dropdown ngay")

        toolbar.btn.click()
        self.assertFalse(toolbar.popup.isVisible(), "bam lan nua phai dong dropdown")

        # No split button and no extra "advanced" entry point anymore.
        self.assertFalse(hasattr(toolbar, "main_btn"))
        self.assertFalse(hasattr(toolbar, "more_btn"))
        self.assertFalse(hasattr(toolbar, "advanced_btn"))

    def test_toolbar_templates_ask_for_a_structure(self):
        from eduplay.ui.widgets.editor_center_panel import MathToolbar

        toolbar = MathToolbar()
        toolbar._build_popup_content()  # popup build lười — build trước khi click
        structures, inserted = [], []
        toolbar.structure_requested.connect(lambda kind: structures.append(kind))
        toolbar.insert_requested.connect(lambda text: inserted.append(text))

        labels = {}
        for button in toolbar.popup.findChildren(QPushButton):
            label = button.text()
            if label in ("a/b", "π", "H₂O"):
                labels.setdefault(label, button)
        self.assertIn("a/b", labels)

        labels["a/b"].click()
        self.assertEqual(structures, ["frac"])
        labels["π"].click()
        self.assertEqual(inserted, ["π"])
        labels["H₂O"].click()
        self.assertEqual(inserted[-1], "\\text{H}_2\\text{O}")

    def test_formula_dialog_offers_visual_palette_and_returns_formula(self):
        from eduplay.ui.widgets.math_formula_dialog import MathFormulaDialog
        from eduplay.ui.widgets.math_structure import StructureButton

        MathFormulaDialog.preview_enabled = False
        dialog = MathFormulaDialog(initial="\\frac{1}{2}")
        try:
            self.assertEqual(dialog.tabs.count(), 2)
            tiles = dialog.findChildren(StructureButton)
            self.assertGreaterEqual(len(tiles), 10, "bang mau cong thuc qua it")
            self.assertIn("frac", [tile.kind for tile in tiles])
            chips = dialog.findChildren(QPushButton, "formulaChip")
            self.assertGreater(len(chips), 20, "thieu bang ky hieu")

            self.assertEqual(dialog.formula(), "\\frac{1}{2}")

            dialog.set_formula("x^{2}")
            self.assertEqual(dialog.formula(), "x^{2}")

            # Word-like: the fraction template creates a numerator box and a
            # denominator box that the user types into.
            dialog._clear_canvas()
            dialog._apply_structure("frac")
            self.assertEqual(dialog.formula(), "\\frac{}{}")
            slots = dialog.editor.slots()
            self.assertEqual(len(slots), 2)
            slots[0].setText("3")
            slots[1].setText("2")
            self.assertEqual(dialog.formula(), "\\frac{3}{2}")
            self.assertEqual(dialog.latex_view.text(), "\\frac{3}{2}")

            # Symbol chips land in the box that has the caret.
            dialog._on_chip(("symbol", "±"))
            self.assertIn("\\pm", dialog.formula())
        finally:
            dialog.deleteLater()

    def test_formula_dialog_path_still_works_without_a_toolbar_button(self):
        """The full editor is no longer on the toolbar, but the code path stays."""
        from unittest import mock
        from eduplay.ui.widgets.editor_center_panel import EditorCenterPanel, MathToolbar
        from eduplay.ui.widgets.math_formula_dialog import MathFormulaDialog

        panel = EditorCenterPanel()
        row_widget = panel.options_list.itemWidget(panel.options_list.item(0))
        toolbar = row_widget.findChild(MathToolbar)
        self.assertIsNotNone(toolbar)
        self.assertFalse(hasattr(toolbar, "advanced_btn"))
        self.assertFalse(hasattr(toolbar, "advanced_requested"))

        row_widget.editor.setPlainText("")
        with mock.patch.object(MathFormulaDialog, "get_formula", return_value="\\frac{1}{2}"):
            panel._open_formula_dialog_for(row_widget.editor)
        self.assertIn("1", row_widget.editor.latex_text())

    def test_formula_dialog_inserts_into_answer_editor(self):
        from unittest import mock
        from eduplay.ui.widgets.editor_center_panel import EditorCenterPanel
        from eduplay.ui.widgets.math_formula_dialog import MathFormulaDialog

        panel = EditorCenterPanel()
        row_widget = panel.options_list.itemWidget(panel.options_list.item(0))
        row_widget.editor.setPlainText("abc")
        cursor = row_widget.editor.textCursor()
        cursor.setPosition(3)
        row_widget.editor.setTextCursor(cursor)

        with mock.patch.object(MathFormulaDialog, "get_formula", return_value="\\frac{a}{b}"):
            row_widget.math_input.open_formula_dialog()

        self.assertEqual(row_widget.editor.toPlainText(), "abc\\frac{a}{b}")

    def test_formula_dialog_inserts_into_question_text(self):
        from unittest import mock
        from eduplay.ui.widgets.editor_center_panel import EditorCenterPanel
        from eduplay.ui.widgets.math_formula_dialog import MathFormulaDialog

        panel = EditorCenterPanel()
        panel.question_text.setPlainText("Cau hoi: ")
        cursor = panel.question_text.textCursor()
        cursor.movePosition(cursor.MoveOperation.End)
        panel.question_text.setTextCursor(cursor)

        with mock.patch.object(MathFormulaDialog, "get_formula", return_value="\\sqrt{x}"):
            panel._open_formula_dialog_for(panel.question_text)

        self.assertIn("\\sqrt{x}", panel.question_text.toPlainText())

    def test_math_toolbar_has_a_full_and_tidy_catalogue(self):
        """The single ∑ dropdown ships every structure and a full symbol set."""
        from eduplay.ui.widgets.editor_center_panel import MathToolbar

        toolbar = MathToolbar()
        # Nội dung popup được build LƯỚI (tiết kiệm thời gian khởi động)
        # khi lần đầu mở — gọi thủ công để kiểm tra được catalogue.
        toolbar._build_popup_content()
        kinds = [item[1] for item in toolbar.STRUCTURE_SYMBOLS]
        for kind in (
            "frac", "sqrt", "root", "sup", "sub", "supsub", "sum", "prod",
            "int", "iint", "oint", "paren", "bracket", "abs", "overline", "vec",
        ):
            self.assertIn(kind, kinds, f"thieu mau cong thuc {kind}")
        self.assertGreaterEqual(len(toolbar.MATH_SYMBOLS), 90)
        self.assertGreaterEqual(len(toolbar.CHEM_SYMBOLS), 40)
        labels = [button.text() for button in toolbar.popup.findChildren(QPushButton)]
        self.assertIn("a/b", labels)
        self.assertIn("∬", labels)
        self.assertIn("π", labels)
        self.assertIn("Ω", labels)
        self.assertIn("⊆", labels)
        self.assertIn("H₂O", labels)
        self.assertIn("C₆H₁₂O₆", labels)
        # Symbols are grouped thematically instead of one long wall of buttons.
        group_labels = [label.text() for label in toolbar.popup.findChildren(QLabel)]
        for title in ("Mẫu công thức", "Số & phép tính", "So sánh", "Chữ Hy Lạp",
                      "Tập hợp & logic", "Mũi tên", "Hình học & giải tích",
                      "Phản ứng", "Chất thường gặp", "Ion"):
            self.assertIn(title, group_labels, f"thieu nhom {title}")
        # Groups live in a scroll area so the popup never grows past the screen.
        from PySide6.QtWidgets import QScrollArea
        self.assertIsNotNone(toolbar.popup.findChild(QScrollArea))

    def test_delete_button_is_visible_and_clickable_when_panel_shown(self):
        from PySide6.QtTest import QTest
        from eduplay.ui.widgets.editor_center_panel import EditorCenterPanel

        panel = EditorCenterPanel()
        panel.resize(1100, 800)
        panel.show()
        QTest.qWaitForWindowExposed(panel)
        panel.stacked_widget.setCurrentIndex(0)
        panel._set_question_type("matching")
        app = QApplication.instance()

        start_count = panel.matching_pairs_list.count()
        item = panel.matching_pairs_list.item(0)
        row_widget = panel.matching_pairs_list.itemWidget(item)
        row_widget.left_editor.setFocus()
        app.processEvents()

        delete_btn = row_widget.findChild(QPushButton, "answerDeleteButton")
        self.assertTrue(delete_btn.isVisible(), "nut xoa bi an khi dang go")
        QTest.mouseClick(delete_btn, Qt.LeftButton)
        app.processEvents()

        self.assertEqual(panel.matching_pairs_list.count(), start_count - 1)
        panel.close()


if __name__ == "__main__":
    unittest.main()

