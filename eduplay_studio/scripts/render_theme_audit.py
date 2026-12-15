"""Render tung man/hop thoai o CA HAI theme de rà loi mau sac.

Dung:
    python scripts/render_theme_audit.py [dark|light|both] [ten_man ...]

Moi anh luu vao thu muc tam:
    %TEMP%/eduplay_theme_audit/<theme>/<ten>.png

Cach dung de sua mau:
- Nen TOI nhung chu/button SANG trong theme dark (hoac nguoc lai) = man do
  chua style theo theme.
"""
import os
import sys
import time

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from PySide6.QtWidgets import QApplication  # noqa: E402

OUT_ROOT = os.path.join(
    os.environ.get("TEMP", "/tmp"), "eduplay_theme_audit"
)


def pump(seconds=1.4):
    end = time.time() + seconds
    while time.time() < end:
        QApplication.instance().processEvents()
        time.sleep(0.02)


def build(name):
    """Tra ve widget (va co show khong) theo ten viet gon."""
    if name == "home":
        from eduplay.ui.screens.home_screen import HomeScreen
        return HomeScreen(), True
    if name == "new_project":
        from eduplay.ui.screens.new_project_screen import NewProjectScreen
        return NewProjectScreen(), True
    if name == "browser":
        from eduplay.ui.screens.browser_screen import BrowserScreen
        return BrowserScreen(), True
    if name == "editor":
        from eduplay.ui.screens.editor_screen import EditorScreen
        from eduplay.core.project_manager import ProjectManager
        return EditorScreen(ProjectManager(), None), True
    if name == "player":
        from eduplay.ui.screens.player_screen import PlayerScreen
        return PlayerScreen(), True
    if name == "help":
        return _build_help_dialog(), True
    if name == "settings":
        from eduplay.ui.widgets.settings_dialog import SettingsDialog
        from eduplay.core.settings_manager import SettingsManager
        return SettingsDialog(SettingsManager()), True
    if name == "templates":
        from eduplay.ui.widgets.template_selection_dialog import (
            TemplateSelectionDialog,
        )
        return TemplateSelectionDialog(), True
    if name == "calculator":
        from eduplay.ui.widgets.calculator_dialog import CalculatorDialog
        return CalculatorDialog(), True
    if name == "published_links":
        from eduplay.ui.widgets.published_links_dialog import PublishedLinksDialog
        return PublishedLinksDialog([]), True
    raise KeyError(name)


def _build_help_dialog():
    """Hop thoai Tro giup dung truc tiep trong MainWindow.show_help()."""
    from eduplay.core.settings_manager import SettingsManager
    from eduplay.ui.main_window import MainWindow

    window = MainWindow(settings_manager=SettingsManager())
    holder = {}
    original_show = window.show_help

    def _capture():
        original_show()
        for w in window.findChildren(object):
            if type(w).__name__ == "QDialog" and w.isVisible():
                holder["dialog"] = w

    window.show_help = _capture
    _capture()
    dialog = holder.get("dialog")
    if dialog is None:
        raise RuntimeError("khong tim thay hop thoai tro giup")
    return dialog


ALL = ("home", "new_project", "browser", "editor", "player", "help",
       "settings", "templates", "calculator", "published_links")


def main():
    app = QApplication.instance() or QApplication([])
    from eduplay.core.settings_manager import SettingsManager

    which = sys.argv[1] if len(sys.argv) > 1 else "both"
    names = sys.argv[2:] or list(ALL)
    themes = ["dark", "light"] if which == "both" else [which]

    for theme in themes:
        SettingsManager().set_theme(theme)
        # App that luon co QSS toan cuc (MainWindow.setStyleSheet).
        try:
            from eduplay.core.asset_loader import load_asset_text

            qss_name = "dark_theme.qss" if theme == "dark" else "light_theme.qss"
            app.setStyleSheet(
                load_asset_text(f"eduplay/resources/styles/{qss_name}")
            )
        except Exception as exc:
            print(f"[{theme}] khong gan duoc QSS: {exc}")
        out_dir = os.path.join(OUT_ROOT, theme)
        os.makedirs(out_dir, exist_ok=True)
        for name in names:
            try:
                widget, needs_show = build(name)
            except Exception as exc:
                print(f"[{theme}] {name}: KHONG TAO DUOC ({type(exc).__name__}: {exc})")
                continue
            try:
                widget.resize(1180, 800)
                # MainWindow goi apply_theme() khi doi theme - audit cung
                # phai goi de anh phan anh dung may thuc te.
                if hasattr(widget, "apply_theme"):
                    try:
                        widget.apply_theme(theme)
                    except Exception as exc:
                        print(f"[{theme}] {name}: apply_theme loi ({exc})")
                if needs_show:
                    widget.show()
                pump()
                # Lan nua: resize/show co the ve lai bang theme cu.
                if hasattr(widget, "apply_theme"):
                    widget.apply_theme(theme)
                pump(0.4)
                path = os.path.join(out_dir, f"{name}.png")
                widget.grab().save(path)
                print(f"[{theme}] {name}: OK -> {path}")
            except Exception as exc:
                print(f"[{theme}] {name}: LOI ({type(exc).__name__}: {exc})")
            finally:
                try:
                    widget.close()
                    widget.deleteLater()
                except Exception:
                    pass
                app.processEvents()


if __name__ == "__main__":
    main()