# -*- coding: utf-8 -*-
"""Render gan close-up nhanh Answers (multiple choice) theo 2 theme, offscreen."""
import os, sys, pathlib, tempfile, time

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from PySide6.QtWidgets import QApplication

app = QApplication.instance() or QApplication([])

theme = sys.argv[2] if len(sys.argv) > 2 else "light"
out = sys.argv[1] if len(sys.argv) > 1 else f"answers_{theme}.png"

from eduplay.core.settings_manager import SettingsManager

sm = SettingsManager()
sm.set_theme(theme)
try:
    from eduplay.core.asset_loader import load_asset_text
    qss_name = "dark_theme.qss" if theme == "dark" else "light_theme.qss"
    app.setStyleSheet(load_asset_text(f"eduplay/resources/styles/{qss_name}"))
except Exception as exc:
    print("khong gan duoc QSS:", exc)

from eduplay.core.project_manager import ProjectManager
from eduplay.ui.screens.editor_screen import EditorScreen

TMP_PROJECTS_DIR = pathlib.Path(tempfile.mkdtemp(prefix="eduplay_render_"))
pm = ProjectManager()
pm.projects_dir = TMP_PROJECTS_DIR
pm.ensure_projects_directory()
created = pm.create_project("Demo", "Demo", "quiz", on_duplicate="suffix")
data = pm.load_project(created["id"]) or created
data["questions"] = [
    {"id": "q1", "type": "multiple_choice",
     "question": "Nghiệm của phương trình $x^2 - 4 = 0$ là gì?",
     "options": ["x = 2, x = -2", "x = 4", "x = 0", "x = 1"],
     "correct": 0, "explanation": ""},
]
pm.save_project(data)

screen = EditorScreen(pm, None)
screen.resize(1600, 980)
screen.apply_theme(theme)
screen.show()


def pump(seconds=2.0):
    end = time.time() + seconds
    while time.time() < end:
        app.processEvents()
        time.sleep(0.02)


pump()
screen.load_project(data)
pump(1.2)
try:
    screen.left_panel.questions_list.setCurrentRow(0)
except Exception:
    pass
pump(0.8)

# Crop vao phan nhom Answers (options) cua center panel
try:
    center = screen.center_panel
    group = center.options_group.parentWidget()  # content widget trong scroll
    center.options_group.grab().save(out)
except Exception:
    screen.grab().save(out)
print("saved", out, theme)
