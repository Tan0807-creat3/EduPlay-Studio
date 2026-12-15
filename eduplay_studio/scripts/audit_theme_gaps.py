"""Rà theme: tim widget nao KHONG duoc to mau nen theo theme.

Cach kiem tra: o theme dark, bat ky widget nao ma stylesheet cua no khong
chua `background` se duoc Qt ve bang mau mac dinh cua bo QSS hien tai - mac
dinh la TRANG -> no se "ban" giua app nen toi.

Dung:
    python scripts/audit_theme_gaps.py [dark|light]
"""
import os
import sys
import time

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from PySide6.QtWidgets import (QApplication, QWidget, QAbstractButton,
                               QLineEdit, QTextEdit, QComboBox, QAbstractSpinBox,
                               QScrollArea, QGroupBox, QListWidget, QTreeWidget)

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from render_theme_audit import build  # noqa: E402
from render_theme_audit import ALL as _ALL  # noqa: E402

# "help" dung nguyen MainWindow nen rat cham - bo ra khoi danh sach mac dinh.
ALL = tuple(n for n in _ALL if n != "help")

INTERESTING = (QAbstractButton, QLineEdit, QTextEdit, QComboBox,
               QAbstractSpinBox, QScrollArea, QGroupBox, QListWidget,
               QTreeWidget)


def has_background(sheet: str) -> bool:
    low = (sheet or "").lower()
    return "background" in low


def main():
    app = QApplication.instance() or QApplication([])
    from eduplay.core.settings_manager import SettingsManager

    theme = sys.argv[1] if len(sys.argv) > 1 else "dark"
    SettingsManager().set_theme(theme)

    # App that luon gan QSS toan cuc (MainWindow.setStyleSheet) - phai gan
    # o day thi moi dung thuc te; widget nao van trong sau do moi la LOI.
    try:
        from eduplay.core.asset_loader import load_asset_text

        name = "dark_theme.qss" if theme == "dark" else "light_theme.qss"
        app.setStyleSheet(load_asset_text(f"eduplay/resources/styles/{name}"))
    except Exception as exc:
        print("KHONG gan duoc QSS toan cuc:", exc)

    limit = int(sys.argv[2]) if len(sys.argv) > 2 else 12

    for name in ALL:
        try:
            widget, needs_show = build(name)
        except Exception as exc:
            print(f"[{theme}] {name}: bo qua ({exc})")
            continue
        try:
            widget.resize(1180, 800)
            if hasattr(widget, "apply_theme"):
                widget.apply_theme(theme)
            if needs_show:
                widget.show()
            end = time.time() + 1.2
            while time.time() < end:
                app.processEvents()
                time.sleep(0.01)

            gaps = []
            for child in widget.findChildren(QWidget):
                if not isinstance(child, INTERESTING):
                    continue
                if not hasattr(child, "isVisible") or not child.isVisible():
                    continue
                # stylesheet cua chinh no, hoac cua cha gan nhat (QSS ke thua)
                sheet = ""
                node = child
                while node is not None:
                    if node.styleSheet():
                        sheet = node.styleSheet()
                        break
                    node = node.parentWidget()
                if not has_background(sheet):
                    label = ""
                    try:
                        label = child.text()[:22]
                    except Exception:
                        pass
                    gaps.append(f"{type(child).__name__}({child.objectName() or '-'}"
                                f"{' ' + label if label else ''})")
            if gaps:
                print(f"[{theme}] {name}: {len(gaps)} widget CHUA to nen")
                for g in gaps[:limit]:
                    print("   -", g)
            else:
                print(f"[{theme}] {name}: OK (het widget thieu nen)")
        except Exception as exc:
            print(f"[{theme}] {name}: loi ({exc})")
        finally:
            try:
                widget.close()
                widget.deleteLater()
            except Exception:
                pass
            app.processEvents()


if __name__ == "__main__":
    main()