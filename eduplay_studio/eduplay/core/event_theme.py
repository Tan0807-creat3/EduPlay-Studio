# -*- coding: utf-8 -*-
"""Event theme - Tết Nguyên Đán Đinh Mùi 2027.

Quản lý cửa sổ thời gian sự kiện + tài nguyên trang trí (banner hoa mai,
đèn lồng). Ngoài cửa sổ sự kiện app trở về giao diện thường, KHÔNG cần
phát hành bản mới để tắt trang trí.

Cửa sổ sự kiện: 15/12/2026 -> 28/02/2027 (Tết Đinh Mùi = 06/02/2027,
bao gồm cả "sắp đến Tết" và sau Tết một tháng).
"""

from __future__ import annotations

import os
from datetime import date

from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QPixmap

EVENT_START = date(2026, 12, 15)
EVENT_END = date(2027, 2, 28)
TET_DAY = date(2027, 2, 6)
EVENT_YEAR = 2027
# Can chi: 2027 = Đinh Mùi (năm con Dê)
EVENT_CAN_CHI = "Đinh Mùi"
EVENT_ZODIAC_KEY = "goat"

_BANNER_CACHE: dict = {}
_PIX_CACHE: dict = {}


def is_tet_event_active(now: date | None = None) -> bool:
    try:
        d = now or date.today()
    except Exception:
        return False
    return EVENT_START <= d <= EVENT_END


def days_to_tet(now: date | None = None) -> int:
    try:
        d = now or date.today()
    except Exception:
        return 0
    return max(0, (TET_DAY - d).days)


def _resource_dir() -> str:
    # <pkg>/ui/widgets|core/... -> resources cùng cấp với package eduplay
    here = os.path.dirname(os.path.abspath(__file__))
    return os.path.normpath(os.path.join(here, "..", "resources", "images", "tet"))


def asset_path(name: str) -> str:
    """Đường dẫn 1 asset Tết trong resources/images/tet (vd 'tet_lantern.png')."""
    return os.path.join(_resource_dir(), name)


def banner_path(dark: bool = True) -> str:
    name = "tet_banner_dark.png" if dark else "tet_banner_light.png"
    return os.path.join(_resource_dir(), name)


def banner_pixmap(dark: bool = True, size: QSize | None = None) -> QPixmap:
    """Pixmap banner (cache theo theme). Gọi lại khi đổi theme."""
    key = ("dark" if dark else "light")
    pm = _BANNER_CACHE.get(key)
    if pm is None:
        pm = QPixmap(banner_path(dark))
        _BANNER_CACHE[key] = pm
    if size is not None and not pm.isNull():
        return pm.scaled(
            size,
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )
    return pm


def clear_cache() -> None:
    _BANNER_CACHE.clear()
    _PIX_CACHE.clear()


def paint_tet_petals(painter, width: int, height: int, phase: float = 0.0,
                     count: int = 5, alpha: float = 0.28) -> None:
    """Vẽ vài cánh hoa rơi nhẹ (nền). Gọi trong paintEvent, nuốt lỗi."""
    try:
        import math
        from PySide6.QtCore import QRect
        pm = load_tet_pixmap("tet_blossom.png")
        if pm is None or pm.isNull() or width < 200 or height < 200:
            return
        specs = [
            (0.08, 0.06, 20, 1.0, 0.0),
            (0.18, 0.14, 14, 0.82, 1.1),
            (0.30, 0.04, 16, 0.90, 2.4),
            (0.46, 0.16, 13, 0.75, 3.2),
            (0.58, 0.07, 18, 0.85, 4.1),
            (0.70, 0.13, 12, 0.65, 5.0),
            (0.82, 0.05, 17, 0.88, 1.8),
            (0.92, 0.18, 14, 0.72, 2.9),
            (0.38, 0.20, 11, 0.60, 3.8),
            (0.64, 0.22, 12, 0.58, 0.7),
        ]
        for i, (fx, fy0, psz, a, phs) in enumerate(specs[:max(1, int(count))]):
            drift = ((phase * 0.10 + phs * 0.17) % 1.0)
            x = int(width * fx + math.sin(phase + phs) * 22)
            y = int((fy0 + drift * 0.60) * height)
            if y > height - 40 or y < 6:
                continue
            spm = pm.scaled(psz, psz, Qt.AspectRatioMode.KeepAspectRatio,
                            Qt.TransformationMode.SmoothTransformation)
            painter.save()
            painter.setOpacity(float(alpha) * a)
            painter.translate(x + psz / 2, y + psz / 2)
            painter.rotate(math.sin(phase * 1.2 + phs) * 35.0)
            painter.drawPixmap(QRect(-psz // 2, -psz // 2, psz, psz), spm)
            painter.restore()
    except Exception:
        pass


def load_tet_pixmap(name: str) -> QPixmap:
    """Load (và cache) 1 pixmap trang trí Tết theo tên file."""
    pm = _PIX_CACHE.get(name)
    if pm is None:
        pm = QPixmap(asset_path(name))
        _PIX_CACHE[name] = pm
    return pm


def paint_tet_corners(painter, width: int, height: int, items, phase: float = 0.0) -> None:
    """Vẽ trang trí Tết ở góc/vị trí cố định. Không ném lỗi ra ngoài.

    items: list[tuple(slot, name, size, opacity, angle_base)]
        slot: 'tl'|'tr'|'bl'|'br' hoặc ('x', px, py) với px/py là toạ độ góc trái
    """
    import math
    from PySide6.QtCore import QRect
    # Nền hoa mai mờ rải nhẹ
    try:
        pm_bg = load_tet_pixmap("tet_blossom.png")
        if pm_bg is not None and not pm_bg.isNull() and width > 200 and height > 200:
            sp = pm_bg.scaled(13, 13, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
            painter.save()
            painter.setOpacity(0.07)
            cols = max(8, width // 100)
            rows = max(5, height // 100)
            for i in range(cols + 1):
                for j in range(rows + 1):
                    x = int(width * (i / max(1, cols)) + math.sin(i*0.7 + j*1.3) * 16) - 7
                    y = int(height * (j / max(1, rows)) + math.cos(i*1.1 + j*0.9) * 12) - 7
                    if 40 < y < height - 40:
                        painter.drawPixmap(x, y, sp)
            painter.restore()
    except Exception:
        pass
    # Dây lồng đèn nhỏ treo mép trên (2 bên, tránh giữa)
    try:
        pm_small = load_tet_pixmap("tet_lantern.png")
        if pm_small is not None and not pm_small.isNull() and width > 500:
            n = max(2, min(6, width // 220))
            for i in range(n):
                frac = (i + 1) / (n + 1)
                if 0.35 < frac < 0.65:
                    continue
                lx = int(width * frac) - 12
                bob = math.sin(phase * 0.8 + i * 0.9) * 2.0
                ang = math.sin(phase * 0.6 + i) * 5.0
                sz = 24
                sp = pm_small.scaled(sz, sz, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
                painter.save()
                painter.setOpacity(0.55)
                painter.translate(lx + sz/2, 26 + bob + sz/2)
                painter.rotate(ang)
                painter.drawPixmap(QRect(-sz//2, -sz//2, sz, sz), sp)
                painter.restore()
    except Exception:
        pass
    # Thành phần đặc biệt: hoa lớn góc dưới + pháo hoa góc trên (nền)
    try:
        if width > 400 and height > 400:
            pm_big = load_tet_pixmap("tet_blossom.png")
            if pm_big is not None and not pm_big.isNull():
                sz = min(90, int(min(width, height) * 0.09))
                sp = pm_big.scaled(sz, sz, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
                painter.save()
                painter.setOpacity(0.22)
                painter.translate(width - sz - 24 + sz/2, height - sz - 18 + sz/2)
                painter.rotate(math.sin(phase * 0.5) * 8.0)
                painter.drawPixmap(QRect(-sz//2, -sz//2, sz, sz), sp)
                painter.restore()
            pm_big2 = load_tet_pixmap("tet_cherry.png")
            if pm_big2 is not None and not pm_big2.isNull():
                sz2 = min(70, int(min(width, height) * 0.07))
                sp2 = pm_big2.scaled(sz2, sz2, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
                painter.save()
                painter.setOpacity(0.18)
                painter.translate(24 + sz2/2, height - sz2 - 18 + sz2/2)
                painter.rotate(math.sin(phase * 0.4 + 1.0) * 6.0)
                painter.drawPixmap(QRect(-sz2//2, -sz2//2, sz2, sz2), sp2)
                painter.restore()
    except Exception:
        pass
    for it in items:
        try:
            slot, name, size, opacity, angle_base = it
            pm = load_tet_pixmap(name)
            if pm is None or pm.isNull():
                continue
            size = int(size)
            scaled = pm.scaled(
                size, size,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
            if isinstance(slot, tuple) and len(slot) == 3 and slot[0] == "x":
                x, y = int(slot[1]), int(slot[2])
            elif slot == "tl":
                x, y = 18, 18
            elif slot == "tr":
                x, y = width - size - 18, 18
            elif slot == "bl":
                x, y = 18, height - size - 18
            elif slot == "br":
                x, y = width - size - 18, height - size - 18
            elif slot == "ml":
                x, y = 14, max(18, height // 2 - size // 2)
            elif slot == "mr":
                x, y = width - size - 14, max(18, height // 2 - size // 2)
            elif slot == "tl2":
                x, y = 70, 52
            elif slot == "tr2":
                x, y = width - size - 70, 52
            elif slot == "bl2":
                x, y = 54, height - size - 54
            elif slot == "br2":
                x, y = width - size - 54, height - size - 54
            else:
                continue
            bob = math.sin(phase + (x + y) * 0.01) * 2.0
            angle = float(angle_base) + math.sin(phase * 0.9 + x * 0.02) * 4.0
            # Vầng sáng ấm phía sau đèn lồng (nhịp thở)
            if "lantern" in str(name):
                try:
                    from PySide6.QtGui import QRadialGradient, QColor, QBrush, QPen
                    cxg, cyg = x + size / 2, y + size / 2 + bob
                    pulse = 0.85 + 0.15 * math.sin(phase * 1.2 + x * 0.01)
                    r = int(size * 1.05 * pulse)
                    rg = QRadialGradient(cxg, cyg, r)
                    rg.setColorAt(0.0, QColor(255, 200, 100, int(70 * pulse)))
                    rg.setColorAt(0.5, QColor(255, 140, 60, int(28 * pulse)))
                    rg.setColorAt(1.0, QColor(255, 120, 60, 0))
                    painter.save()
                    painter.setPen(QPen(Qt.PenStyle.NoPen))
                    painter.setBrush(QBrush(rg))
                    painter.drawEllipse(int(cxg - r), int(cyg - r), r * 2, r * 2)
                    painter.restore()
                except Exception:
                    pass
            painter.save()
            painter.setOpacity(float(opacity))
            painter.translate(x + size / 2, y + size / 2 + bob)
            painter.rotate(angle)
            painter.drawPixmap(QRect(-size // 2, -size // 2, size, size), scaled)
            painter.restore()
        except Exception:
            try:
                painter.restore()
            except Exception:
                pass

