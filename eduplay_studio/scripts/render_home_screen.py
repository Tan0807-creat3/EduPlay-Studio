"""Render man hinh Trang chu ra PNG de kiem bang mat (offscreen).

Dung:  python scripts/render_home_screen.py <out.png> [dark|light]
"""
import os
import sys
import time

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from PySide6.QtWidgets import QApplication  # noqa: E402
from PySide6.QtCore import QEvent  # noqa: E402

app = QApplication.instance() or QApplication([])

theme = sys.argv[2] if len(sys.argv) > 2 else "dark"
try:
    from eduplay.core.settings_manager import SettingsManager

    SettingsManager().set_theme(theme)
except Exception as exc:
    print("khong doi duoc theme:", exc)

from eduplay.ui.screens.home_screen import HomeScreen  # noqa: E402

win = HomeScreen()
win.resize(1200, 820)
win.show()


def pump(seconds=2.5):
    end = time.time() + seconds
    while time.time() < end:
        app.processEvents()
        time.sleep(0.02)


pump()

out = sys.argv[1] if len(sys.argv) > 1 else f"home_{theme}.png"
win.grab().save(out)
print("saved", out, f"({theme}, normal)")

card = getattr(win, "edit_card", None)
if card is not None:
    card.enterEvent(QEvent(QEvent.Type.Enter))
    pump(0.4)
    p2 = out.replace(".png", "_hover.png")
    win.grab().save(p2)
    print("saved", p2, "(hover)")
    print("effect:", type(card.graphicsEffect()).__name__)

t0 = time.perf_counter()
for _ in range(60):
    win.grab()
print(f"ve 1 khung hinh (hover): {(time.perf_counter() - t0) / 60 * 1000:.1f} ms")

if card is not None:
    card.leaveEvent(QEvent(QEvent.Type.Leave))
    pump(0.3)
t0 = time.perf_counter()
for _ in range(60):
    win.grab()
print(f"ve 1 khung hinh (nghi): {(time.perf_counter() - t0) / 60 * 1000:.1f} ms")