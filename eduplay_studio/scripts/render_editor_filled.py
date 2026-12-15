"""Render man Editor co san du lieu de kiem tra bo goc / nen (offscreen).

Dung:
    python scripts/render_editor_filled.py <out.png> [dark|light]

QUAN TRONG: du lieu mau duoc tao trong THU MUC TAM. ProjectManager mac
dinh ghi vao Documents/EduPlay/Projects cua nguoi dung - moi du an lai kem
~14 MB file preview nen khong duoc tao rac o day.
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
out = sys.argv[1] if len(sys.argv) > 1 else f"editor_filled_{theme}.png"

from eduplay.core.settings_manager import SettingsManager  # noqa: E402

sm = SettingsManager()
sm.set_theme(theme)
try:
    from eduplay.core.asset_loader import load_asset_text

    qss_name = "dark_theme.qss" if theme == "dark" else "light_theme.qss"
    app.setStyleSheet(load_asset_text(f"eduplay/resources/styles/{qss_name}"))
except Exception as exc:
    print("khong gan duoc QSS:", exc)

from eduplay.core.project_manager import ProjectManager  # noqa: E402
from eduplay.ui.screens.editor_screen import EditorScreen  # noqa: E402

# Chi tao du lieu mau trong thu muc tam - khong cham thu muc du an that.
TMP_PROJECTS_DIR = pathlib.Path(tempfile.mkdtemp(prefix="eduplay_render_"))
pm = ProjectManager()
pm.projects_dir = TMP_PROJECTS_DIR
pm.ensure_projects_directory()
print("du lieu mau nam trong:", TMP_PROJECTS_DIR)
created = pm.create_project("Bao lực học đường", "Bộ câu hỏi về bảo lực học đường",
                            "quiz", on_duplicate="suffix")
data = pm.load_project(created["id"]) or created
questions = [
    {"id": "q1", "type": "multiple_choice",
     "question": "Bảo lực học đường được định nghĩa là gì?",
     "options": ["Trắc nghiệm có điểm", "Đúng/Sai", "Điền vào chỗ trống"],
     "correct": 0, "explanation": ""},
    {"id": "q2", "type": "true_false",
     "question": "Trong các loại bảo lực học đường, 'bảo lực tinh thần' tương ứng với loại nào?",
     "options": ["", "Đúng/Sai"], "correct": 0, "explanation": ""},
    {"id": "q3", "type": "multiple_choice",
     "question": "Một trong những nguyên nhân chính gây ra bảo lực học đường là gì?",
     "options": ["Học tập quá nhiều", "Thiếu tự tin khi trình bày", "Không có thiết bị"],
     "correct": 1, "explanation": ""},
    {"id": "q4", "type": "fill_blank",
     "question": "Biện pháp nào được khuyến nghị để phòng ngừa bạo lực học đường?",
     "options": ["", "Giáo dục kỹ năng sống cho học sinh"], "correct": 0,
     "explanation": ""},
    {"id": "q5", "type": "short_answer",
     "question": "Hãu quả tiêu cực của bạo lực học đường đối với học sinh là gì?",
     "options": ["", "Sụt giảm thành tích học tập"], "correct": 0, "explanation": ""},
]
data["questions"] = questions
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
screen.questions_list_type = None  # khong dung, chi de ro rang
try:
    screen.left_panel.questions_list.setCurrentRow(0)
except Exception:
    pass
pump(0.8)

screen.grab().save(out)
print("saved", out, theme)
