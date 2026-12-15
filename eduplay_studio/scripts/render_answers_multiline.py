# -*- coding: utf-8 -*-
# -*- coding: utf-8 -*-
"""Render gan close-up Answers voi chuoi da dong (kiem tra wrap + tang kich thuoc).

Dung:
    python scripts/render_answers_multiline.py <out.png> [dark|light]

QUAN TRONG: du lieu mau duoc tao trong THU MUC TAM. ProjectManager mac
dinh ghi vao Documents/EduPlay/Projects cua nguoi dung - khong duoc tao rac o day.
"""
import os
import pathlib
import sys
import tempfile
import time

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from PySide6.QtWidgets import QApplication  # noqa: E402

app = QApplication.instance() or QApplication([])

theme = sys.argv[2] if len(sys.argv) > 2 else "light"
out = sys.argv[1] if len(sys.argv) > 1 else f"answers_multiline_{theme}.png"

from eduplay.core.settings_manager import SettingsManager  # noqa: E402

sm = SettingsManager()
sm.set_theme(theme)
try:
    from eduplay.core.asset_loader import load_asset_text

    qss_name = "dark_theme.qss" if theme == "dark" else "light_theme.qss"
    app.setStyleSheet(load_asset_text(f"eduplay/resources/styles/{qss_name}"))
except Exception as exc:  # noqa: BLE001
    print("khong gan duoc QSS:", exc)

from eduplay.core.project_manager import ProjectManager  # noqa: E402
from eduplay.ui.screens.editor_screen import EditorScreen  # noqa: E402

TMP_PROJECTS_DIR = pathlib.Path(tempfile.mkdtemp(prefix="eduplay_render_"))
pm = ProjectManager()
pm.projects_dir = TMP_PROJECTS_DIR
pm.ensure_projects_directory()
created = pm.create_project("Demo", "Demo", "quiz", on_duplicate="suffix")
data = pm.load_project(created["id"]) or created
data["questions"] = [
    {"id": "q1", "type": "multiple_choice",
     "question": "Vi du dap an nhieu dong",
     "options": [
         "Dong dau\nDong thu hai sau Enter",
         "Day la mot dap an rat dai lam va se tu dong xuong dong o vi tri ranh gioi cua o thay vi bi lat mat",
         "x = 2, x = -2",
         "dap an ngan",
     ],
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
except Exception:  # noqa: BLE001
    pass
pump(1.2)

try:
    center = screen.center_panel
    center.options_group.grab().save(out)
except Exception:  # noqa: BLE001
    screen.grab().save(out)
print("saved", out, theme)
