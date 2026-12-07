"""Theme day du: moi man/hop thoai phai to mau theo theme.

Loi da gap truoc day:
- NewProjectScreen giu mot ban chup SettingsManager luc khoi tao, nen
  resizeEvent/set_scale ve lai ma theme CU (dung khi nguoi dung doi theme) ->
  khung form trang tren nen app dark.
- BrowserScreen: o tim kiem chua bao gan stylesheet; nut "Quay lai" dung
  `background-color: transparent` nen Qt van to nen mac dinh (trang).
- PlayerScreen: nut "Quay lai" chi co nhanh light; man hinh + content-area
  khong co nen -> trang giua app dark.
- EditorCenterPanel: QStackedWidget va vung trong thai rong khong nen ->
  Qt to mau mac dinh (xam sang) giua app dark.

Cach kiem tra: o theme dark, widget nao stylesheet (cua no hoac cua cha)
khong chua `background` se duoc Qt to bang mau mac dinh.
"""
import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from PySide6.QtWidgets import (QApplication, QWidget, QAbstractButton,  # noqa: E402
                               QLineEdit, QTextEdit, QComboBox,
                               QAbstractSpinBox, QScrollArea, QGroupBox,
                               QListWidget, QTreeWidget)

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

INTERESTING = (QAbstractButton, QLineEdit, QTextEdit, QComboBox,
               QAbstractSpinBox, QScrollArea, QGroupBox, QListWidget,
               QTreeWidget)

# Nhung widget ma bo QSS toan cuc se to mau cho ho - danh sach nay chi de
# doc, khong tinh vao loi.
GLOBAL_QSS_COVERS = {"published_links": ("Copy", "Open", "Renew", "Delete"),
                     "templates": ("Chung", "tr\u00f6")}


def _has_background(sheet):
    return "background" in (sheet or "").lower()


def _effective_stylesheet(widget, root):
    """Gop stylesheet cua widget va toan bo cha len (ke ca popup).

    Widget trong dropdown popup khong phai con cua man hinh (popup la cua so
    rieng), nen phai dung chuoi cha day du chu khong dung tim den `root`.
    """
    parts = []
    node = widget
    seen = 0
    while node is not None and seen < 40:
        try:
            if node.styleSheet():
                parts.append(node.styleSheet())
            if node is root:
                break
            node = node.parentWidget()
        except Exception:
            break
        seen += 1
    return "\n".join(parts)


def _unstyled_widgets(root, theme):
    # KHONG xet isVisible: widget chua show van bi Qt to bang mau mac dinh khi
    # hien ra, va test khong duoc mo vong lap su kien (xem ghi chu duoi).
    gaps = []
    for child in root.findChildren(QWidget):
        if not isinstance(child, INTERESTING):
            continue
        if _has_background(_effective_stylesheet(child, root)):
            continue
        label = ""
        try:
            label = (child.text() or "")[:24]
        except Exception:
            pass
        ignored = any(key.lower() in label.lower()
                      for key in GLOBAL_QSS_COVERS.get(theme, ()))
        if not ignored:
            gaps.append(f"{type(child).__name__}:{label}")
    return gaps


class TestThemeCompleteness(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def _load_global_qss(self, theme):
        try:
            from eduplay.core.asset_loader import load_asset_text

            name = "dark_theme.qss" if theme == "dark" else "light_theme.qss"
            self.app.setStyleSheet(
                load_asset_text(f"eduplay/resources/styles/{name}")
            )
        except Exception:
            self.app.setStyleSheet("")

    def _pump(self, seconds=0.4):
        import time

        end = time.time() + seconds
        while time.time() < end:
            self.app.processEvents()
            time.sleep(0.01)

    # --- tung man: kiem tra nen + khong dung theme cu ---

    def test_new_project_screen_keeps_current_theme(self):
        """Khong duoc ve lai bang theme cu khi doi kich thuoc cua so."""
        from eduplay.core.settings_manager import SettingsManager
        from eduplay.ui.screens.new_project_screen import NewProjectScreen

        with mock.patch.object(SettingsManager, "get_theme", return_value="light"):
            screen = NewProjectScreen()
        # Nguoi dung doi sang DARK (MainWindow goi apply_theme)
        screen.apply_theme("dark")
        screen.resize(900, 700)

        self.assertNotIn(
            "#FFFFFF", screen.form_container.styleSheet(),
            "form van ve bang mau LIGHT sau khi doi sang dark",
        )
        self.assertEqual(getattr(screen, "_current_theme", None), "dark")
        screen.close()

    def test_new_project_screen_styles_its_buttons_per_theme(self):
        from eduplay.ui.screens.new_project_screen import NewProjectScreen

        screen = NewProjectScreen()
        screen.apply_theme("dark")
        cancel = screen.cancel_btn.styleSheet()
        create = screen.create_btn.styleSheet()
        self.assertIn("background-color: #1F2937", cancel,
                      "nut Huy phai co nen TOI o theme dark")
        self.assertIn("background-color: #7F56D9", create,
                      "nut Tao phai co nen mau thuong hieu")

        screen.apply_theme("light")
        self.assertIn("background-color: #FFFFFF", screen.cancel_btn.styleSheet(),
                      "nut Huy phai có nền sáng ở theme light")
        screen.close()

    def test_browser_search_input_is_themed(self):
        from eduplay.ui.screens.browser_screen import BrowserScreen

        screen = BrowserScreen()
        screen.apply_theme("dark")
        self.assertIn("#111827", screen.search_input.styleSheet(),
                      "o tim kiem cua man Duy an chua duoc to nen cho dark")
        screen.apply_theme("light")
        self.assertIn("#FFFFFF", screen.search_input.styleSheet())
        screen.close()

    def test_player_back_button_and_background_are_themed(self):
        from eduplay.ui.screens.player_screen import PlayerScreen

        screen = PlayerScreen()
        screen.apply_theme("dark")
        self.assertIn("background", screen.back_btn.styleSheet(),
                      "nut Quay lai cua man Choi chua co nen o theme dark")
        self.assertIn("#0B0E14", screen.styleSheet(),
                      "nen man Choi chua duoc to mau toi")
        screen.apply_theme("light")
        self.assertIn("#F5F7FB", screen.styleSheet())
        screen.close()

    def test_editor_center_panel_styles_its_stack(self):
        from eduplay.core.project_manager import ProjectManager
        from eduplay.ui.widgets.editor_center_panel import EditorCenterPanel

        panel = EditorCenterPanel()
        panel.apply_theme("dark")
        sheet = panel.styleSheet()
        self.assertIn("#141A28", sheet)
        self.assertIn("#1C2436", sheet,
                      "mau nen cac the ben trong phai sang hon nen panel")
        self.assertIn("editorCenterEmptyState", sheet,
                      "vung trang thai rong chua duoc gan nen theo theme")
        self.assertIn("QStackedWidget", sheet,
                      "stacked widget chua gan nen -> Qt to mau mac dinh")
        panel.close()

    # --- quet tong: khong widget nao thieu nen khi app dark ---

    def _build(self, name):
        if name == "home":
            from eduplay.ui.screens.home_screen import HomeScreen
            return HomeScreen()
        if name == "new_project":
            from eduplay.ui.screens.new_project_screen import NewProjectScreen
            return NewProjectScreen()
        if name == "browser":
            from eduplay.ui.screens.browser_screen import BrowserScreen
            return BrowserScreen()
        if name == "player":
            from eduplay.ui.screens.player_screen import PlayerScreen
            return PlayerScreen()
        if name == "settings":
            from eduplay.core.settings_manager import SettingsManager
            from eduplay.ui.widgets.settings_dialog import SettingsDialog
            return SettingsDialog(SettingsManager())
        if name == "calculator":
            from eduplay.ui.widgets.calculator_dialog import CalculatorDialog
            return CalculatorDialog()
        return None

    def test_no_widget_is_left_unpainted_in_dark_theme(self):
        from eduplay.core.settings_manager import SettingsManager

        self._load_global_qss("dark")
        problems = []
        for name in ("home", "new_project", "browser", "player", "settings",
                     "calculator"):
            with mock.patch.object(SettingsManager, "get_theme",
                                   return_value="dark"):
                try:
                    widget = self._build(name)
                except Exception as exc:  # pragma: no cover
                    problems.append(f"{name}: khong tao duoc ({exc})")
                    continue
            if widget is None:
                continue
            try:
                widget.resize(1100, 760)
                if hasattr(widget, "apply_theme"):
                    widget.apply_theme("dark")
                gaps = _unstyled_widgets(widget, "dark")
                if gaps:
                    problems.append(f"{name}: {', '.join(gaps[:6])}")
            finally:
                try:
                    widget.close()
                    widget.deleteLater()
                except Exception:
                    pass
        self.assertEqual(problems, [], "Widget chua duoc to nen trong theme dark")


if __name__ == "__main__":
    unittest.main()