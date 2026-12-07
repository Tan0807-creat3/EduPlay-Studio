"""Hieu ung loading (GIF) phai chay, khong dung hinh.

Loi da gap: `_apply_settings()` bat overlay xong chay ngay
`on_settings_changed()` - ham nay nap lai toan bo stylesheet + ngon ngu DONG
BO tren luong chinh. Trong khi luong chinh bi chan thi vong lap su kien Qt
khong chay, QMovie khong kip ve khung nao -> nguoi dung chi thay 1 anh dung
(GIF "dung hinh") roi overlay bi an ngay.
"""
import os
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

STUDIO = Path(__file__).parent.parent
MAIN_WINDOW = STUDIO / "eduplay" / "ui" / "main_window.py"
ICONS = STUDIO / "eduplay" / "resources" / "icons"


class TestLoadingGif(unittest.TestCase):
    def test_loading_gif_files_have_more_than_one_frame(self):
        """File GIF phai la hinh DONG (nhieu khung), khong phai 1 anh."""
        from PySide6.QtGui import QMovie
        from PySide6.QtWidgets import QApplication

        app = QApplication.instance() or QApplication([])
        gifs = sorted(ICONS.glob("loading*.gif"))
        self.assertTrue(gifs, "khong tim thay file loading*.gif")
        for gif in gifs:
            movie = QMovie(str(gif))
            self.assertTrue(movie.isValid(), f"{gif.name}: doc khong duoc")
            self.assertGreater(
                movie.frameCount(), 1,
                f"{gif.name}: chi co {movie.frameCount()} khung -> se dung hinh",
            )

    def test_settings_loading_is_deferred_not_blocking(self):
        """Viec nap lai cau hinh phai hoi vong lap su kien truoc, khong chay
        ngay sau khi bat overlay."""
        source = MAIN_WINDOW.read_text(encoding="utf-8", errors="replace")
        start = source.find("def _apply_settings")
        self.assertNotEqual(start, -1, "khong tim thay _apply_settings")
        end = source.find("def _after_settings_applied", start)
        body = source[start:end if end != -1 else start + 4000]

        self.assertIn(
            "singleShot", body,
            "_apply_settings phai hoi bang QTimer.singleShot de GIF kip ve khung",
        )
        # on_settings_changed phai nam trong _finish (chay sau), khong phai
        # chay ngay o than con goc cua _apply_settings.
        finish_at = body.find("def _finish")
        apply_at = body.find("self.on_settings_changed()")
        self.assertNotEqual(apply_at, -1, "khong goi on_settings_changed nua")
        if finish_at != -1:
            self.assertGreater(
                apply_at, finish_at,
                "on_settings_changed() phai chay trong _finish (sau timer), "
                "khong chay ngay tren luong chinh",
            )

    def test_loading_overlay_stays_visible_for_a_minimum_time(self):
        """Overlay phai duoc giu it nhat mot luc de hieu ung dong chay duoc."""
        source = MAIN_WINDOW.read_text(encoding="utf-8", errors="replace")
        start = source.find("def _apply_settings")
        end = source.find("def _after_settings_applied", start)
        body = source[start:end if end != -1 else start + 4000]
        self.assertTrue(
            re.search(r"elapsed_ms\s*<\s*\d+", body),
            "thieu logic giu overlay toi thieu (vi du elapsed_ms < 600)",
        )

    def test_loading_movie_is_kept_alive_on_window(self):
        """QMovie phai duoc giu boi thuoc tinh cua MainWindow, neu khong se bi
        thu gom bo nho (GC) ngay khi ham tao ket thuc -> GIF dung."""
        source = MAIN_WINDOW.read_text(encoding="utf-8", errors="replace")
        self.assertIn("self._loading_movie = movie", source)
        self.assertIn("self._loading_movie = None", source)
        self.assertIn("icon_label.setMovie(movie)", source)


if __name__ == "__main__":
    unittest.main()