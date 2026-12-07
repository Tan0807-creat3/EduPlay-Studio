import os
import sys
import unittest


sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))


class TestOfflineMathRender(unittest.TestCase):
    def test_assets_bundled_locally(self):
        from eduplay.core.math_render import math_assets_available

        self.assertTrue(math_assets_available())

    def test_head_contains_inline_katex_and_no_cdn(self):
        from eduplay.core.math_render import build_offline_math_head

        head = build_offline_math_head()
        self.assertIn("renderMathInElement", head)
        self.assertIn("data:font/woff2;base64", head)
        self.assertNotIn("https://cdn.jsdelivr.net", head)

    def test_head_ships_in_game_math_keypad_and_raw_latex_detector(self):
        from eduplay.core.math_render import build_offline_math_head

        head = build_offline_math_head()
        self.assertIn("eduplay-math-toggle", head)
        self.assertIn("__EDUPLAY_ATTACH_MATH_INPUTS", head)
        self.assertIn("__EDUPLAY_FIND_LATEX_RUNS", head)
        self.assertIn("eduplay-math-keypad", head)

    def test_head_ships_live_formula_preview_for_answer_inputs(self):
        from eduplay.core.math_render import build_offline_math_head

        head = build_offline_math_head()
        self.assertIn("eduplay-math-live-preview", head)
        self.assertIn("__eduplayMathPreview", head)
        self.assertIn("katex.render", head)

    def test_head_ships_word_like_mathlive_popover(self):
        from eduplay.core.math_render import build_offline_math_head, mathlive_assets_available

        self.assertTrue(mathlive_assets_available(), "thieu MathLive offline")
        head = build_offline_math_head()
        self.assertIn("data-eduplay-mathlive", head)
        self.assertIn("data-eduplay-mathlive-fonts", head)
        self.assertIn("eduplay-ml-pop", head)
        self.assertIn("_openMathLive", head)
        self.assertIn("math-field", head)
        self.assertIn("MathfieldElement", head)

    def test_mathlive_popover_inserts_into_clicked_input(self):
        """The insert handler must keep its target after the popover closes."""
        from eduplay.core.math_render import _MATH_INPUT_JS

        self.assertIn("function _insert(text, target)", _MATH_INPUT_JS)
        self.assertIn("var target = _mlInput;", _MATH_INPUT_JS)
        self.assertIn("_insert(latex, target);", _MATH_INPUT_JS)

    def test_visual_editor_sync_feeds_the_game_grader(self):
        """The visual contenteditable editor must emit input/change events.

        ``input.value`` is a live getter over the editor, so the old
        ``if (input.value !== val)`` guard was always false and the game never
        saw the answer (every formula answer was rejected as "choose one").
        """
        from eduplay.core.math_render import _MATH_INPUT_JS

        start = _MATH_INPUT_JS.index("function _sync()")
        end = _MATH_INPUT_JS.index("function _insert(", start)
        body = _MATH_INPUT_JS[start:end]
        self.assertIn('setAttribute("value", val)', body)
        self.assertIn('dispatchEvent(new Event("input"', body)
        self.assertIn('dispatchEvent(new Event("change"', body)
        self.assertNotIn("_activeInput.value !==", body)

    def test_wysiwyg_answer_box_has_no_duplicate_formula_preview(self):
        """The answer editor already renders the formula; the extra KaTeX
        preview under it made a saved answer look doubled after a restart."""
        from eduplay.core.math_render import _MATH_INPUT_JS

        start = _MATH_INPUT_JS.index('var preview = document.createElement("div");')
        before = _MATH_INPUT_JS[max(0, start - 400) : start]
        self.assertIn("if (isInline) {", before)
        self.assertNotIn("if (!isInline) {\n      // Live KaTeX preview", _MATH_INPUT_JS)

    def test_math_keypad_javascript_has_no_stray_newline_escape(self):
        """A literal ``\\n`` inside the JS string breaks every in-game ∑ button."""
        import re

        from eduplay.core.math_render import _MATH_INPUT_JS

        self.assertEqual(
            re.findall(r"\\n\s{2,}", _MATH_INPUT_JS),
            [],
            "literal '\\n' inside the JS source is a SyntaxError",
        )
        # Chemistry entries that used to sit after the stray newline must stay
        # in the catalogue (the whole script died before they were parsed).
        for formula in ("NH₄Cl", "AgNO₃", "BaSO₄", "CH₃COONa", "C₆H₆"):
            self.assertIn(formula, _MATH_INPUT_JS)

    def test_inject_offline_math_idempotent(self):
        from eduplay.core.math_render import inject_offline_math

        html = "<html><head><title>t</title></head><body>ok</body></html>"
        once = inject_offline_math(html)
        self.assertIn("data:font/woff2", once)
        self.assertIn("__EDUPLAY_MATH_INLINE__", once)
        self.assertEqual(inject_offline_math(once), once)

    def test_injection_keeps_document_well_formed(self):
        """Injecting before ``</body>`` used to leave a stray ``>`` text node."""
        from eduplay.core.math_render import inject_offline_math

        html = "<html><body><p>x</p></body></html>"
        out = inject_offline_math(html)
        self.assertNotIn("</body>>", out)
        self.assertEqual(out.count("</body>"), 1)
        self.assertTrue(out.rstrip().endswith("</html>"))

    def test_placeholder_expands_after_template_render(self):
        from eduplay.core.math_render import expand_math_placeholder, MATH_PLACEHOLDER

        # Simulate a Jinja/f-string template that only leaves the token behind
        rendered = f"<html><head>{MATH_PLACEHOLDER}<title>x</title></head><body></body></html>"
        self.assertNotIn("data:font/woff2", rendered)
        expanded = expand_math_placeholder(rendered)
        self.assertIn("data:font/woff2", expanded)
        self.assertNotIn(MATH_PLACEHOLDER, expanded)

    def test_export_service_html_has_offline_math(self):
        from eduplay.core.math_render import MATH_PLACEHOLDER
        from eduplay.core.export_service import ExportService

        service = ExportService.__new__(ExportService)
        # Only the template string is inspected - no heavy export is run
        service.templates_dir = None  # not used by the template constant
        import inspect

        src = inspect.getsource(type(service))
        self.assertNotIn("cdn.jsdelivr.net", src)
        self.assertIn(MATH_PLACEHOLDER, src.replace("\r", ""))

    def test_asset_bundler_inserts_inline_math(self):
        import inspect
        from eduplay.core import asset_bundler

        src = inspect.getsource(asset_bundler)
        self.assertNotIn("cdn.jsdelivr.net", src)
        self.assertIn("_OFFLINE_MATH_HEAD", src)

    def test_game_answer_box_is_a_multiline_textarea(self):
        """Short-answer boxes must wrap/grow like the app text box (Enter = newline)."""
        import inspect
        from eduplay.core import export_service

        src = inspect.getsource(export_service)
        self.assertIn("const input = document.createElement('textarea');", src)
        self.assertIn("function autoGrowAnswerBox(el)", src)
        self.assertIn("autoGrowAnswerBox(input);", src)
        # Ctrl+Enter submits; a plain Enter inserts a newline.
        self.assertIn("e.ctrlKey || e.metaKey", src)

    def test_fishing_answer_box_is_a_multiline_textarea(self):
        import inspect
        from pathlib import Path

        import eduplay.core.export_service as export_service

        root = Path(inspect.getfile(export_service)).resolve().parents[2]
        template = root / "assets_bundle" / "templates_fish" / "fishing_game.html"
        html = template.read_text(encoding="utf-8")
        self.assertIn("const input = document.createElement('textarea');", html)
        self.assertIn("function autoGrowAnswerBox(el)", html)
        self.assertIn("autoGrowAnswerBox(input);", html)
        self.assertIn("e.ctrlKey || e.metaKey", html)

    def test_math_button_sits_inside_the_game_answer_frame(self):
        from eduplay.core.math_render import _MATH_INPUT_CSS, _MATH_INPUT_JS

        # The wrapper itself is the frame: one border, own background, shadow.
        frame = _MATH_INPUT_CSS.split(".eduplay-math-input-wrap {", 1)[1].split("}", 1)[0]
        self.assertIn("border:", frame)
        self.assertIn("border-radius:", frame)
        self.assertIn("background:", frame)
        # The input inside the frame must be borderless so the ∑ shares the box.
        inner = _MATH_INPUT_CSS.split(".eduplay-math-input-wrap > .text-input {", 1)[1].split("}", 1)[0]
        self.assertIn("border: none;", inner)
        self.assertIn("resize: none;", inner)
        # Auto-grow for wrapped textareas lives in the attached helper.
        self.assertIn("function _autoGrow(input)", _MATH_INPUT_JS)
        self.assertIn("_autoGrow(input);", _MATH_INPUT_JS)


if __name__ == "__main__":
    unittest.main()
