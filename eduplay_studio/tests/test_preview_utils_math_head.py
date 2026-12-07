import os
import sys
import unittest
from pathlib import Path


sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))


class _FakeView:
    """Records how the preview page was loaded."""

    def __init__(self):
        self.html = None
        self.base_url = None
        self.url = None

    def setHtml(self, html, base_url=None):  # noqa: N802 (Qt API name)
        self.html = html
        self.base_url = base_url

    def setUrl(self, url):  # noqa: N802 (Qt API name)
        self.url = url


class TestPreviewHtmlLoading(unittest.TestCase):
    def test_small_page_uses_sethtml(self):
        from eduplay.core.preview_utils import load_html_in_webview

        view = _FakeView()
        served_from_file = load_html_in_webview(view, "<html><body>hi</body></html>")
        self.assertFalse(served_from_file)
        self.assertIsNotNone(view.html)
        self.assertIsNone(view.url)

    def test_huge_page_is_written_to_file(self):
        """setHtml truncates around 1.87 MB; the MathLive head is bigger than that."""
        from eduplay.core.preview_utils import load_html_in_webview

        big = "<html><head></head><body>" + ("x" * 2_000_000) + "</body></html>"
        view = _FakeView()
        served_from_file = load_html_in_webview(view, big)
        self.assertTrue(served_from_file)
        self.assertIsNone(view.html)
        self.assertIsNotNone(view.url)
        path = Path(view.url.toLocalFile())
        self.assertTrue(path.is_file())
        self.assertEqual(path.stat().st_size, len(big.encode("utf-8")))

    def test_huge_page_keeps_base_href_for_assets(self):
        from PySide6.QtCore import QUrl

        from eduplay.core.preview_utils import write_preview_html_file

        big = "<html><head><title>t</title></head><body>" + ("y" * 2_000_000) + "</body></html>"
        path = write_preview_html_file(big, QUrl.fromLocalFile("C:/tmp/assets"))
        self.assertTrue(path)
        head = Path(path).read_text(encoding="utf-8")[:400]
        self.assertIn("<base href=", head)
        self.assertIn("assets", head)

    def test_mathlive_head_is_too_big_for_sethtml(self):
        """Guard rail: if MathLive ever gets inlined into a setHtml preview it breaks."""
        from eduplay.core.math_render import build_offline_math_head
        from eduplay.core.preview_utils import SETHTML_SIZE_LIMIT

        self.assertGreater(len(build_offline_math_head()), SETHTML_SIZE_LIMIT)


if __name__ == "__main__":
    unittest.main()
