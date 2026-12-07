"""Hiệu ứng dùng chung: quầng sáng khi rê chuột vào thẻ.

Chỉ chứa hiệu ứng (không đổi màu sắc/bố cục tĩnh của app). Dùng cho thẻ dự án
ở màn Duyệt dự án và Chơi game.

Vì sao dùng eventFilter: các widget này đã có enterEvent/leaveEvent riêng, nên
không ghi đè. Chỉ gắn effect khi widget chưa có effect khác - Qt không hỗ trợ
lồng graphics effect (widget con có effect sẽ bị ẩn khi cha có effect).
"""
from __future__ import annotations

from PySide6.QtCore import (QEasingCurve, QEvent, QObject,
                            QParallelAnimationGroup, QPointF,
                            QPropertyAnimation)
from PySide6.QtGui import QColor


class HoverGlow(QObject):
    """Gắn quầng sáng màu khi rê chuột vào một widget, không đổi layout."""

    def __init__(self, widget, color: str = "#8B5CF6", blur: float = 24.0,
                 dy: float = 9.0, alpha: int = 78):
        super().__init__(widget)
        self._widget = widget
        self._color = QColor(color)
        self._color.setAlpha(int(alpha))
        self._blur = float(blur)
        self._dy = float(dy)
        self._group = None
        try:
            widget.installEventFilter(self)
        except Exception:
            pass

    def eventFilter(self, obj, event):
        try:
            if obj is self._widget:
                if event.type() == QEvent.Type.Enter:
                    self._animate(True)
                elif event.type() == QEvent.Type.Leave:
                    self._animate(False)
        except Exception:
            pass
        try:
            return super().eventFilter(obj, event)
        except Exception:
            return False

    def _animate(self, entering: bool) -> None:
        try:
            from PySide6.QtWidgets import QGraphicsDropShadowEffect

            from eduplay.ui.motion import motion_enabled, ms as motion_ms

            card = self._widget
            effect = card.graphicsEffect()
            if effect is not None and not isinstance(effect, QGraphicsDropShadowEffect):
                return
            reduce_motion = bool(motion_enabled())

            if entering:
                if effect is None:
                    effect = QGraphicsDropShadowEffect(card)
                    effect.setColor(self._color)
                    effect.setBlurRadius(6.0)
                    effect.setOffset(0.0, 1.5)
                    card.setGraphicsEffect(effect)
                if reduce_motion:
                    effect.setBlurRadius(self._blur)
                    effect.setOffset(0.0, self._dy)
                    return
                start = (float(effect.blurRadius()), float(effect.offset().y()))
                end = (self._blur, self._dy)
                duration = 170
            else:
                if not isinstance(effect, QGraphicsDropShadowEffect):
                    return
                if reduce_motion:
                    try:
                        if self._group is not None:
                            self._group.stop()
                    except Exception:
                        pass
                    self._group = None
                    card.setGraphicsEffect(None)
                    return
                start = (float(effect.blurRadius()), float(effect.offset().y()))
                end = (0.0, 0.0)
                duration = 130

            try:
                old = self._group
                if old is not None:
                    old.stop()
            except Exception:
                pass
            group = QParallelAnimationGroup(card)
            blur_anim = QPropertyAnimation(effect, b"blurRadius", group)
            blur_anim.setDuration(motion_ms(duration))
            blur_anim.setStartValue(start[0])
            blur_anim.setEndValue(end[0])
            blur_anim.setEasingCurve(QEasingCurve.OutCubic)
            offset_anim = QPropertyAnimation(effect, b"offset", group)
            offset_anim.setDuration(motion_ms(duration))
            offset_anim.setStartValue(QPointF(0.0, start[1]))
            offset_anim.setEndValue(QPointF(0.0, end[1]))
            offset_anim.setEasingCurve(QEasingCurve.OutCubic)
            group.addAnimation(blur_anim)
            group.addAnimation(offset_anim)

            def _done(c=card, entering_=entering, grp=group):
                try:
                    # Chi nhom moi nhat moi duoc go effect, tranh viec nhom cu
                    # ket thuc muon xoa effect cua nhom dang chay (Qt bao
                    # "Changing state of an animation without target").
                    if self._group is not grp:
                        return
                    self._group = None
                except Exception:
                    pass
                try:
                    if not entering_:
                        from PySide6.QtWidgets import QGraphicsDropShadowEffect as _Shadow

                        # So sánh theo LOẠI: PySide có thể trả wrapper khác
                        # nhau cho cùng một effect C++ nên `is` không đáng tin.
                        if isinstance(c.graphicsEffect(), _Shadow):
                            c.setGraphicsEffect(None)
                except Exception:
                    pass

            group.finished.connect(_done)
            self._group = group
            group.start()
        except Exception:
            pass
