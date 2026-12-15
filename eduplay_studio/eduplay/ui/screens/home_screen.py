"""
Home Screen - Main landing screen with 3 action cards
"""

from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
                              QLabel, QFrame, QSpacerItem, QSizePolicy, QBoxLayout, QGraphicsOpacityEffect)
from PySide6.QtCore import (Signal, Qt, QSize, QPoint, QPointF, QPropertyAnimation,
                            QEasingCurve, QParallelAnimationGroup, QTimer)
from PySide6.QtGui import QFont, QIcon
from eduplay.ui.icon_factory import build_line_icon
from eduplay.ui.motion import ms as _motion_ms

from eduplay.core.asset_loader import materialize_asset_file

class HomeScreen(QWidget):
    """Home screen with 3 main action cards"""
    
    # Signals
    create_new_clicked = Signal()
    edit_project_clicked = Signal()
    play_game_clicked = Signal()
    open_recent_clicked = Signal()
    import_questions_clicked = Signal()
    quick_publish_clicked = Signal()
    resume_clicked = Signal()
    play_recent_clicked = Signal()
    screenshot_clicked = Signal()
    chat_toggled = Signal()
    help_requested = Signal()
    settings_requested = Signal()
    
    def __init__(self):
        super().__init__()
        try:
            self.setObjectName("home-root")
        except Exception:
            pass
        self._entrance_anim_refs = []
        self._hover_anims = []
        self._style_cache_key = None
        self._last_scale = 1.0
        self.init_ui()
    
    def init_ui(self):
        """Initialize the UI"""
        layout = QVBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        
        # Create main content area
        self.create_main_content(layout)
        
        # Global chat button is handled by MainWindow
        
        self.setLayout(layout)
        
        self.apply_style(1.0)
    
    def create_main_content(self, layout):
        """Create main content area"""
        # Header help/settings are provided by MainWindow; avoid duplicates on Home
        
        # Main content area
        content_area = QFrame()
        content_layout = QVBoxLayout(content_area)
        content_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        content_layout.setSpacing(40)
        
        # Title (i18n)
        try:
            from eduplay.core.i18n import I18n
            from eduplay.core.settings_manager import SettingsManager
            l = SettingsManager().get_language() or "en"
            main_title = I18n.t("intro.title", l)
            sub_title = I18n.t("intro.tagline", l)
        except Exception:
            main_title = "EduPlay Studio"
            sub_title = "Learn. Create. Play."
        title_label = QLabel(main_title)
        title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        try:
            title_label.setAccessibleName(main_title)
        except Exception:
            pass
        self._home_title_label = title_label
        subtitle_label = QLabel(sub_title)
        subtitle_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._home_subtitle_label = subtitle_label
        content_layout.addWidget(title_label)
        content_layout.addWidget(subtitle_label)

        self.quick_actions_host = QFrame()
        self.quick_actions_host.setObjectName("home-quick-actions")
        quick_layout = QHBoxLayout(self.quick_actions_host)
        quick_layout.setContentsMargins(0, 0, 0, 0)
        quick_layout.setSpacing(10)
        quick_layout.setAlignment(Qt.AlignCenter)
        self.quick_create_btn = self._create_quick_button("home.quick.create", "Tạo mới", self.on_create_new)
        self.quick_recent_btn = self._create_quick_button("home.quick.recent", "Mở gần đây", self.on_open_recent)
        self.quick_import_btn = self._create_quick_button("home.quick.import", "Import câu hỏi", self.on_import_questions)
        self.quick_play_btn = self._create_quick_button("home.quick.play", "Chơi dự án gần đây", self.on_play_recent)
        self.screenshot_btn = self._create_quick_button("home.quick.screenshot", "Chụp ảnh màn hình", self.on_screenshot)
        self.screenshot_btn.setVisible(True)
        for btn in (
            self.quick_create_btn,
            self.quick_recent_btn,
            self.quick_import_btn,
            self.quick_play_btn,
            self.screenshot_btn,
        ):
            quick_layout.addWidget(btn)
        content_layout.addWidget(self.quick_actions_host)
        # Quick actions now live in the left drawer to keep the home hero area cleaner.
        self.quick_actions_host.setVisible(False)
        
        self.cards_host = QFrame()
        try:
            self.cards_host.setObjectName("cards-host")
        except Exception:
            pass
        cards_layout = QHBoxLayout(self.cards_host)
        cards_layout.setSpacing(30)
        # KHONG dung AlignCenter o day: no lam layout bo qua vie chia be rong
        # nen 3 card co be rong khac nhau (card "Choi" bi hep, mo ta bi cat
        # chu). Chi can canh giua theo chieu doc.
        cards_layout.setAlignment(Qt.AlignmentFlag.AlignVCenter)
        try:
            from PySide6.QtWidgets import QLayout
            cards_layout.setSizeConstraint(QLayout.SizeConstraint.SetMinimumSize)
        except Exception:
            pass
        
        # Create New card (i18n)
        try:
            from eduplay.core.i18n import I18n
            from eduplay.core.settings_manager import SettingsManager
            l = SettingsManager().get_language() or "en"
            create_title = I18n.t("home.create_title", l)
            create_desc = I18n.t("home.create_desc", l)
            create_btn = I18n.t("home.create_btn", l)
        except Exception:
            create_title = "CREATE"
            create_desc = "Create a new learning project with multiple question types and educational games."
            create_btn = "Start creating"
        self.create_card = self.create_action_card(
            icon="+",
            title=create_title,
            description=create_desc,
            button_text=create_btn,
            button_color="#7F56D9",
            on_click=self.on_create_new,
            refs_prefix="create"
        )
        cards_layout.addWidget(self.create_card)
        
        # Edit Project card (i18n)
        try:
            edit_title = I18n.t("home.edit_title", l)
            edit_desc = I18n.t("home.edit_desc", l)
            edit_btn = I18n.t("home.edit_btn", l)
        except Exception:
            edit_title = "EDIT"
            edit_desc = "Open and edit previously created projects."
            edit_btn = "Browse projects"
        self.edit_card = self.create_action_card(
            icon="✎",
            title=edit_title,
            description=edit_desc,
            button_text=edit_btn,
            button_color="#12B76A",
            on_click=self.on_edit_project,
            refs_prefix="edit"
        )
        cards_layout.addWidget(self.edit_card)
        
        # Play Game card (i18n)
        try:
            play_title = I18n.t("home.play_title", l)
            play_desc = I18n.t("home.play_desc", l)
            play_btn = I18n.t("home.play_btn", l)
        except Exception:
            play_title = "PLAY"
            play_desc = "Play test or publish the game you created."
            play_btn = "Play game"
        self.play_card = self.create_action_card(
            icon="▶",
            title=play_title,
            description=play_desc,
            button_text=play_btn,
            button_color="#F79009",
            on_click=self.on_play_game,
            refs_prefix="play"
        )
        cards_layout.addWidget(self.play_card)

        self.cards_layout = cards_layout
        content_layout.addWidget(self.cards_host)

        # Chieu cao that cua doan xuong dong chi biet sau khi co be rong that
        # nen can tinh lai sau layout (xem _sync_card_heights).
        try:
            for _i, _c in enumerate((self.create_card, self.edit_card,
                                     self.play_card)):
                cards_layout.setStretch(_i, 1)
            QTimer.singleShot(0, self._sync_card_heights)
            # Lan nua chay sau khi animation vao chay xong va doan mo ta
            # da co be rong that.
            QTimer.singleShot(700, self._sync_card_heights)
        except Exception:
            pass

        layout.addWidget(content_area, 1)

    def _sync_card_heights(self):
        """Đặt chiều cao thẻ theo nội dung thật (chống cắt chữ mô tả).

        Lưu ý quan trọng: phải HẠ mức sàn về 0 trước khi đo. Trước đây hàm chỉ
        tăng minimumHeight, nên một lần đo nhầm lúc layout còn xếp dọc (cửa sổ
        chưa có kích thước thật) sẽ khoá chiều cao 3 thẻ thành ~340px, kéo
        minimumSize của cả màn lên >1000px và không bao giờ co lại được.
        """
        try:
            cards = [getattr(self, "create_card", None),
                     getattr(self, "edit_card", None),
                     getattr(self, "play_card", None)]
            cards = [c for c in cards if c is not None]
            if not cards:
                return
            if max(1, cards[0].width()) <= 1:
                return  # chưa có bề rộng thật -> chờ layout chạy tiếp

            vertical = False
            try:
                vertical = self.cards_layout.direction() == QBoxLayout.TopToBottom
            except Exception:
                vertical = False

            # Hạ sàn trước khi đo (không ratchet).
            for c in cards:
                try:
                    c.setMinimumHeight(160)
                except Exception:
                    pass
                lbl = c.findChild(QLabel, "card-description")
                if lbl is not None:
                    try:
                        lbl.setMinimumHeight(0)
                    except Exception:
                        pass
            self.cards_layout.activate()

            if vertical:
                # Xếp dọc: mỗi thẻ cao theo nội dung của chính nó, không ép
                # chung một chiều cao (nếu không sẽ thừa khoảng trống rất lớn).
                for c in cards:
                    lbl = c.findChild(QLabel, "card-description")
                    if lbl is not None:
                        text_h = lbl.heightForWidth(max(80, lbl.width()))
                        if text_h > 0:
                            lbl.setMinimumHeight(text_h)
                self.cards_layout.activate()
                for c in cards:
                    try:
                        c.setMinimumHeight(max(190, c.sizeHint().height()))
                    except Exception:
                        pass
                self.cards_layout.activate()
                return

            # Xếp ngang: 3 thẻ cùng một chiều cao = thẻ cần nhiều chỗ nhất.
            for _ in range(3):
                changed = False
                for c in cards:
                    lbl = c.findChild(QLabel, "card-description")
                    if lbl is None:
                        continue
                    # QLabel xuống dòng không tự xin đủ chiều cao (sizeHint tính
                    # theo bề rộng mặc định), nên phải hỏi heightForWidth.
                    text_h = lbl.heightForWidth(max(80, lbl.width()))
                    if text_h > 0 and lbl.minimumHeight() != text_h:
                        lbl.setMinimumHeight(text_h)
                        changed = True
                if not changed:
                    break
                self.cards_layout.activate()

            needed = 240
            for c in cards:
                try:
                    needed = max(needed, c.layout().minimumSize().height())
                except Exception:
                    pass
            for c in cards:
                if c.minimumHeight() != needed:
                    c.setMinimumHeight(needed)
            self.cards_layout.activate()
        except Exception:
            pass

    def create_action_card(self, icon, title, description, button_text, button_color, on_click, refs_prefix: str = None):
        """Create an action card"""
        card = QFrame()
        card.setObjectName("action-card")
        
        card_layout = QVBoxLayout(card)
        card_layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        card_layout.setSpacing(20)

        top_band = QFrame()
        top_band.setObjectName("card-topband")
        top_layout = QVBoxLayout(top_band)
        top_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        top_layout.setSpacing(4)
        top_layout.setContentsMargins(0, 0, 0, 0)
        
        icon_label = QLabel(icon)
        icon_label.setObjectName("card-icon")
        icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        top_layout.addWidget(icon_label)

        title_label = QLabel(title)
        title_label.setObjectName("card-title")
        title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        top_layout.addWidget(title_label)
        
        card_layout.addWidget(top_band)
        
        # Description
        desc_label = QLabel(description)
        desc_label.setObjectName("card-description")
        desc_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        desc_label.setWordWrap(True)
        try:
            desc_label.setMinimumHeight(48)
        except Exception:
            pass
        card_layout.addWidget(desc_label)
        # Khoang trong giua mo ta va nut: 3 card co doan mo ta dai khac nhau
        # nen day nut xuong day card de chung mot duong co dinh.
        card_layout.addStretch(1)

        button = QPushButton(button_text)
        button.setObjectName("card-button")
        try:
            if refs_prefix == "create":
                button.setProperty("primary", True)
            elif refs_prefix == "edit":
                button.setProperty("success", True)
            elif refs_prefix == "play":
                button.setProperty("warning", True)
        except Exception:
            pass
        button.clicked.connect(on_click)
        button.setMinimumHeight(44)
        card_layout.addWidget(button)
        
        card.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        try:
            card.setMinimumHeight(240)
        except Exception:
            pass
        card.setCursor(Qt.PointingHandCursor)
        button.setCursor(Qt.PointingHandCursor)
        try:
            # Cần WA_Hover thì QSS `#action-card:hover` mới đổi viền.
            card.setAttribute(Qt.WidgetAttribute.WA_Hover, True)
            card.setAccessibleName(str(title))
        except Exception:
            pass
        # Click anywhere on card to navigate, but avoid double-trigger when clicking the inner button.
        def _card_mouse_release(event, c=card, b=button, cb=on_click):
            try:
                if event.button() == Qt.MouseButton.LeftButton:
                    p = event.position().toPoint() if hasattr(event, "position") else event.pos()
                    child = c.childAt(p)
                    on_button = (child is b) or (child is not None and b.isAncestorOf(child))
                    if not on_button:
                        cb()
            except Exception:
                pass
            try:
                QFrame.mouseReleaseEvent(c, event)
            except Exception:
                pass
        card.mouseReleaseEvent = _card_mouse_release

        # Hover: quầng sáng màu của chính thẻ nở dần ra (blur + offset),
        # KHÔNG dời widget - dời widget trong layout làm Qt tính lại layout
        # mỗi lần rê chuột và gây giật. Chỉ vẽ lại vùng thẻ nên rất nhẹ.
        try:
            def _card_enter(event, c=card, tint=button_color):
                try:
                    if getattr(c, "_hovered", False):
                        return
                    c._hovered = True
                    self._animate_card_hover(c, True, tint)
                except Exception:
                    pass
                try:
                    QFrame.enterEvent(c, event)
                except Exception:
                    pass

            def _card_leave(event, c=card):
                try:
                    c._hovered = False
                    self._animate_card_hover(c, False, button_color)
                except Exception:
                    pass
                try:
                    QFrame.leaveEvent(c, event)
                except Exception:
                    pass

            card.enterEvent = _card_enter
            card.leaveEvent = _card_leave
        except Exception:
            pass

        if refs_prefix:
            setattr(self, f"{refs_prefix}_title_label", title_label)
            setattr(self, f"{refs_prefix}_desc_label", desc_label)
            setattr(self, f"{refs_prefix}_button", button)
            setattr(self, f"{refs_prefix}_icon_label", icon_label)
        
        return card

    # ------------------------------------------------------------------
    # Hiệu ứng hover của thẻ
    # ------------------------------------------------------------------
    def _animate_card_hover(self, card, entering: bool, tint: str):
        """Nở/thu quầng sáng màu của thẻ bằng animation rất ngắn (~160ms)."""
        try:
            from PySide6.QtWidgets import QGraphicsDropShadowEffect

            effect = card.graphicsEffect()
            # Đang chạy animation vào màn (opacity effect) thì không đụng vào.
            if effect is not None and not isinstance(effect, QGraphicsDropShadowEffect):
                return

            try:
                from eduplay.ui.motion import motion_enabled

                reduce_motion = bool(motion_enabled())
            except Exception:
                reduce_motion = False

            if entering:
                from PySide6.QtGui import QColor

                # Giữ đúng hiệu ứng "nổi lên" cũ: nhấc thẻ 5px, nhưng quầng
                # sáng nở dần thay vì bật ngay.
                try:
                    if getattr(card, "_hover_base", None) is None:
                        card._hover_base = QPoint(card.x(), card.y())
                    if not reduce_motion:
                        base = card._hover_base
                        card.move(base.x(), base.y() - 5)
                except Exception:
                    pass
                if effect is None:
                    try:
                        from eduplay.core.settings_manager import SettingsManager

                        theme = SettingsManager().get_theme() or "dark"
                    except Exception:
                        theme = "dark"
                    glow = QColor(tint)
                    glow.setAlpha(90 if str(theme) == "dark" else 70)
                    effect = QGraphicsDropShadowEffect(card)
                    effect.setColor(glow)
                    effect.setBlurRadius(8.0)
                    effect.setOffset(0.0, 2.0)
                    card.setGraphicsEffect(effect)
                if reduce_motion:
                    effect.setBlurRadius(28)
                    effect.setOffset(0, 8)
                    return
                target_blur, target_dy = 30.0, 12.0
                start_blur, start_dy = float(effect.blurRadius()), float(effect.offset().y())
                duration = 170
            else:
                try:
                    base = getattr(card, "_hover_base", None)
                    if base is not None:
                        card.move(base.x(), base.y())
                    card._hover_base = None
                except Exception:
                    pass
                if not isinstance(effect, QGraphicsDropShadowEffect):
                    return
                if reduce_motion:
                    # Dung animation dang chay truoc khi xoa effect, neu khong
                    # QPropertyAnimation mat target -> Qt canh bao
                    # "Changing state of an animation without target".
                    try:
                        _prev = getattr(card, "_hover_group", None)
                        if _prev is not None:
                            _prev.stop()
                    except Exception:
                        pass
                    card._hover_group = None
                    card.setGraphicsEffect(None)
                    return
                target_blur, target_dy = 0.0, 0.0
                start_blur, start_dy = float(effect.blurRadius()), float(effect.offset().y())
                duration = 130

            group = QParallelAnimationGroup(card)
            blur_anim = QPropertyAnimation(effect, b"blurRadius", group)
            blur_anim.setDuration(_motion_ms(duration))
            blur_anim.setStartValue(start_blur)
            blur_anim.setEndValue(target_blur)
            blur_anim.setEasingCurve(QEasingCurve.OutCubic)
            offset_anim = QPropertyAnimation(effect, b"offset", group)
            offset_anim.setDuration(_motion_ms(duration))
            offset_anim.setStartValue(QPointF(0.0, start_dy))
            offset_anim.setEndValue(QPointF(0.0, target_dy))
            offset_anim.setEasingCurve(QEasingCurve.OutCubic)
            group.addAnimation(blur_anim)
            group.addAnimation(offset_anim)

            def _finished(c=card, entering_=entering, grp=group):
                try:
                    # Chi nhom MOI NHAT cua the duoc phep don dep: neu nguoi
                    # dung hover ra/vao lien tuc, nhom cu ket thuc sau nhom moi
                    # va tung xoa effect cua nhom dang chay -> mat target.
                    if getattr(c, "_hover_group", None) is not grp:
                        return
                    c._hover_group = None
                except Exception:
                    pass
                try:
                    if not entering_:
                        from PySide6.QtWidgets import QGraphicsDropShadowEffect as _Shadow

                        # So sánh theo LOẠI: PySide có thể trả wrapper Python
                        # khác nhau cho cùng một effect C++, nên `is` sai.
                        if isinstance(c.graphicsEffect(), _Shadow):
                            c.setGraphicsEffect(None)
                except Exception:
                    pass
                try:
                    self._hover_anims.remove(grp)
                except Exception:
                    pass

            group.finished.connect(_finished)
            try:
                _prev_group = getattr(card, "_hover_group", None)
                if _prev_group is not None and _prev_group is not group:
                    _prev_group.stop()
            except Exception:
                pass
            card._hover_group = group
            self._hover_anims = [g for g in self._hover_anims if g.state() != QParallelAnimationGroup.State.Running]
            self._hover_anims.append(group)
            group.start()
        except Exception:
            pass

    def _create_quick_button(self, i18n_key: str, fallback: str, callback):
        try:
            from eduplay.core.i18n import I18n
            from eduplay.core.settings_manager import SettingsManager
            l = SettingsManager().get_language() or "en"
            text = I18n.t(i18n_key, l)
            if not isinstance(text, str) or text == i18n_key:
                text = fallback
        except Exception:
            text = fallback
        btn = QPushButton(text)
        btn.setObjectName("home-quick-button")
        btn.setCursor(Qt.PointingHandCursor)
        btn.setMinimumHeight(36)
        btn.clicked.connect(callback)
        return btn

    def set_quick_context(self, has_current_project: bool):
        try:
            self.resume_btn.setVisible(bool(has_current_project))
        except Exception:
            pass
    
    def _apply_dark_style(self, scale):
        root_bg = "#0B0E14"
        card_bg = "#161925"
        card_border = "rgba(57,64,82,0.45)"
        card_hover_border = "rgba(127,86,217,0.65)"
        card_hover_bg = "#1E2436"
        desc_color = "#A0AEC0"
        title_color = "#E5E7EB"
        subtitle_color = "#A0AEC0"
        band_bg = "#0B0E14"
        topband_bg = "#1C2233"
        title_size = int(30 * scale)
        desc_size = int(18 * scale)
        icon_size = int(72 * scale)
        button_font = int(16 * scale)
        padding = int(30 * scale)
        style = f"""
        #home-root {{
            background: {root_bg};
        }}
        #cards-host {{
            background: {band_bg};
            border-radius: 24px;
            padding: {int(16*scale)}px;
        }}
        #action-card {{
            border: 1px solid {card_border};
            border-radius: 18px;
            padding: {padding}px;
            background-color: {card_bg};
        }}
        #action-card:hover {{
            border: 1px solid {card_hover_border};
            border-radius: 18px;
            background-color: {card_hover_bg};
        }}
        #card-topband {{
            background-color: transparent;
            padding: {int(12*scale)}px {int(8*scale)}px {int(10*scale)}px {int(8*scale)}px;
            margin-bottom: {int(8*scale)}px;
        }}
        #card-icon {{
            font-size: {icon_size}px;
            margin-bottom: {int(4*scale)}px;
            color: {title_color};
            background-color: transparent;
            border: none;
        }}
        #card-title {{
            font-size: {title_size}px;
            font-weight: 800;
            margin-top: 0px;
            margin-bottom: 0px;
            background-color: transparent;
            border: none;
            padding: 0px;
            color: {title_color};
        }}
        #card-description {{
            font-size: {desc_size}px;
            line-height: 1.5;
            margin-bottom: {int(12*scale)}px;
            background-color: transparent;
            padding: {int(8*scale)}px {int(14*scale)}px;
            color: {desc_color};
        }}
        #card-button {{
            border: 2px solid;
            border-radius: 12px;
            padding: {int(10*scale)}px {int(22*scale)}px;
            font-size: {button_font}px;
            font-weight: 600;
        }}
        QPushButton#card-button[primary="true"] {{
            background-color: #7F56D9;
            border-color: #7F56D9;
            color: #FFFFFF;
        }}
        QPushButton#card-button[primary="true"]:hover {{
            background-color: #8B66E9;
            border-color: #8B66E9;
        }}
        QPushButton#card-button[primary="true"]:pressed {{
            background-color: #6D28D9;
            border-color: #6D28D9;
        }}
        QPushButton#card-button[success="true"] {{
            background-color: #12B76A;
            border-color: #12B76A;
            color: #FFFFFF;
        }}
        QPushButton#card-button[success="true"]:hover {{
            background-color: #22C77A;
            border-color: #22C77A;
        }}
        QPushButton#card-button[success="true"]:pressed {{
            background-color: #0E9E5C;
            border-color: #0E9E5C;
        }}
        QPushButton#card-button[warning="true"] {{
            background-color: #F79009;
            border-color: #F79009;
            color: #FFFFFF;
        }}
        QPushButton#card-button[warning="true"]:hover {{
            background-color: #FF9F1A;
            border-color: #FF9F1A;
        }}
        QPushButton#card-button[warning="true"]:pressed {{
            background-color: #B54708;
            border-color: #B54708;
        }}
        #home-quick-button {{
            background-color: #182230;
            color: #E5E7EB;
            border: 1px solid rgba(127,86,217,0.35);
            border-radius: 18px;
            padding: {int(8*scale)}px {int(14*scale)}px;
            font-size: {int(13*scale)}px;
            font-weight: 700;
        }}
        #home-quick-button:hover {{
            background-color: #1D2939;
            border-color: rgba(127,86,217,0.8);
        }}
        """
        self.setStyleSheet(style)
        try:
            for pref in ("create", "edit", "play"):
                btn = getattr(self, f"{pref}_button", None)
                if btn:
                    btn.setMinimumHeight(int(40 * scale))
        except Exception:
            pass
        try:
            if hasattr(self, "_home_title_label") and self._home_title_label:
                main_title = int(60 * scale)
                self._home_title_label.setStyleSheet(
                    f"QLabel{{color:{title_color};font-size:{main_title}px;font-weight:800;margin-bottom:{int(16*scale)}px;padding-top:{int(6*scale)}px;}}"
                )
            if hasattr(self, "_home_subtitle_label") and self._home_subtitle_label:
                sub_title = int(22 * scale)
                self._home_subtitle_label.setStyleSheet(
                    f"QLabel{{color:{subtitle_color};font-size:{sub_title}px;font-weight:300;margin-bottom:{int(34*scale)}px;padding-bottom:{int(4*scale)}px;}}"
                )
        except Exception:
            pass
    def _apply_light_style(self, scale):
        root_bg = "transparent"
        card_bg = "#FFFFFF"
        card_border = "rgba(148,163,184,0.35)"
        card_hover_border = "rgba(127,86,217,0.55)"
        card_hover_bg = "#F6F3FF"
        desc_color = "#4B5563"
        title_color = "#374151"
        subtitle_color = "#4B5563"
        band_bg = "rgba(255,255,255,0.75)"
        topband_bg = root_bg
        title_size = int(30 * scale)
        desc_size = int(18 * scale)
        icon_size = int(72 * scale)
        button_font = int(16 * scale)
        padding = int(30 * scale)
        try:
            self.setAttribute(Qt.WA_StyledBackground, True)
        except Exception:
            pass
        style = f"""
        HomeScreen, HomeScreen > QWidget, #home-root {{
            background: {root_bg};
        }}
        HomeScreen QLabel {{
            background: transparent;
        }}
        HomeScreen QFrame {{
            background: transparent;
        }}
        #cards-host {{
            background: {band_bg};
            border-radius: 24px;
            padding: {int(16*scale)}px;
            border: 1px solid rgba(148,163,184,0.30);
        }}
        #action-card {{
            border: 1px solid {card_border};
            border-radius: 18px;
            padding: {padding}px;
            background-color: {card_bg};
        }}
        #action-card:hover {{
            border: 1px solid {card_hover_border};
            border-radius: 18px;
            background-color: {card_hover_bg};
        }}
        #card-topband {{
            background-color: transparent;
            padding: {int(12*scale)}px {int(8*scale)}px {int(10*scale)}px {int(8*scale)}px;
            margin-bottom: {int(8*scale)}px;
        }}
        #card-icon {{
            font-size: {icon_size}px;
            margin-bottom: {int(4*scale)}px;
            color: {title_color};
            background-color: transparent;
            border: none;
        }}
        #card-title {{
            font-size: {title_size}px;
            font-weight: 800;
            margin-top: 0px;
            margin-bottom: 0px;
            background-color: transparent;
            border: none;
            padding: 0px;
            color: {title_color};
        }}
        #card-description {{
            font-size: {desc_size}px;
            line-height: 1.5;
            margin-bottom: {int(12*scale)}px;
            background-color: transparent;
            padding: {int(8*scale)}px {int(14*scale)}px;
            color: {desc_color};
        }}
        #card-button {{
            border: 2px solid;
            border-radius: 12px;
            padding: {int(10*scale)}px {int(22*scale)}px;
            font-size: {button_font}px;
            font-weight: 600;
        }}
        QPushButton#card-button[primary="true"] {{
            background-color: #7F56D9;
            border-color: #7F56D9;
            color: #FFFFFF;
        }}
        QPushButton#card-button[primary="true"]:hover {{
            background-color: #8B66E9;
            border-color: #8B66E9;
        }}
        QPushButton#card-button[primary="true"]:pressed {{
            background-color: #6D28D9;
            border-color: #6D28D9;
        }}
        QPushButton#card-button[success="true"] {{
            background-color: #12B76A;
            border-color: #12B76A;
            color: #FFFFFF;
        }}
        QPushButton#card-button[success="true"]:hover {{
            background-color: #22C77A;
            border-color: #22C77A;
        }}
        QPushButton#card-button[success="true"]:pressed {{
            background-color: #0E9E5C;
            border-color: #0E9E5C;
        }}
        QPushButton#card-button[warning="true"] {{
            background-color: #F79009;
            border-color: #F79009;
            color: #FFFFFF;
        }}
        QPushButton#card-button[warning="true"]:hover {{
            background-color: #FF9F1A;
            border-color: #FF9F1A;
        }}
        QPushButton#card-button[warning="true"]:pressed {{
            background-color: #B54708;
            border-color: #B54708;
        }}
        #home-quick-button {{
            background-color: rgba(255,255,255,0.92);
            color: #334155;
            border: 1px solid rgba(127,86,217,0.28);
            border-radius: 18px;
            padding: {int(8*scale)}px {int(14*scale)}px;
            font-size: {int(13*scale)}px;
            font-weight: 700;
        }}
        #home-quick-button:hover {{
            background-color: #F8FAFC;
            border-color: rgba(127,86,217,0.6);
        }}
        """
        self.setStyleSheet(style)
        try:
            for pref in ("create", "edit", "play"):
                btn = getattr(self, f"{pref}_button", None)
                if btn:
                    btn.setMinimumHeight(int(40 * scale))
        except Exception:
            pass
        try:
            if hasattr(self, "_home_title_label") and self._home_title_label:
                main_title = int(60 * scale)
                # Render gradient pixmap like splash animation
                try:
                    import os
                    from PySide6.QtGui import (QPainter, QLinearGradient, QColor,
                                               QFont, QFontMetrics, QFontDatabase,
                                               QImage, QPixmap, QPainterPath)
                    font_path = str(materialize_asset_file("eduplay/resources/fonts/FC-Ethnocentric-Rg.otf"))
                    family = None
                    if os.path.exists(font_path):
                        fid = QFontDatabase.addApplicationFont(font_path)
                        fams = QFontDatabase.applicationFontFamilies(fid)
                        if fams:
                            family = fams[0]
                    f = QFont(family or "Arial")
                    f.setPointSize(int(42 * scale))
                    f.setBold(True)
                    try:
                        f.setLetterSpacing(QFont.AbsoluteSpacing, -1.2)
                    except Exception:
                        pass
                    text = self._home_title_label.text() or "EduPlay Studio"
                    fm = QFontMetrics(f)
                    margin = 14
                    tw = fm.horizontalAdvance(text)
                    th = fm.height()
                    w = max(1, tw + margin * 2)
                    h = max(1, th + margin * 2)
                    img = QImage(w, h, QImage.Format.Format_ARGB32)
                    img.fill(0)
                    p = QPainter(img)
                    p.setRenderHint(QPainter.Antialiasing, True)
                    p.setRenderHint(QPainter.TextAntialiasing, True)
                    path = QPainterPath()
                    baseline = margin + fm.ascent()
                    path.addText(margin, baseline, f, text)
                    from PySide6.QtCore import Qt as _Qt
                    from PySide6.QtGui import QPen
                    outline = QPen(QColor(255, 255, 255, 200))
                    outline.setWidth(6)
                    outline.setJoinStyle(_Qt.MiterJoin)
                    p.setPen(outline)
                    p.setBrush(_Qt.NoBrush)
                    p.drawPath(path)
                    grad = QLinearGradient(0, margin, w, h - margin)
                    grad.setColorAt(0.0, QColor("#F59E0B"))
                    grad.setColorAt(0.5, QColor("#EF4444"))
                    grad.setColorAt(1.0, QColor("#8B5CF6"))
                    p.setPen(_Qt.NoPen)
                    p.setBrush(grad)
                    p.drawPath(path)
                    p.end()
                    pm = QPixmap.fromImage(img)
                    self._home_title_label.setPixmap(pm)
                    self._home_title_label.setText("")
                    self._home_title_label.setStyleSheet("background:transparent;")
                except Exception:
                    self._home_title_label.setStyleSheet(
                        f"QLabel{{color:{title_color};font-size:{main_title}px;font-weight:800;margin-bottom:{int(16*scale)}px;padding-top:{int(6*scale)}px;background:transparent;}}"
                    )
            if hasattr(self, "_home_subtitle_label") and self._home_subtitle_label:
                sub_title = int(22 * scale)
                self._home_subtitle_label.setStyleSheet(
                    f"QLabel{{color:{subtitle_color};font-size:{sub_title}px;font-weight:300;margin-bottom:{int(34*scale)}px;padding-bottom:{int(4*scale)}px;background:transparent;}}"
                )
        except Exception:
            pass

    def apply_style(self, scale):
        try:
            from eduplay.core.settings_manager import SettingsManager
            theme = SettingsManager().get_theme() or "dark"
        except Exception:
            theme = "dark"
        # Cùng giao diện như trước, chỉ cache để không dựng lại QSS/pixmap
        # tiêu đề ở từng sự kiện resize (nguyên nhân lag khi kéo cửa sổ).
        try:
            bucket = max(0.60, min(1.60, round(float(scale or 1.0), 2)))
        except Exception:
            bucket = 1.0
        key = (str(theme), bucket)
        if getattr(self, "_style_cache_key", None) == key:
            return
        self._style_cache_key = key
        self._last_scale = bucket
        if theme == "dark":
            self._apply_dark_style(bucket)
        else:
            self._apply_light_style(bucket)

    def _lighter(self, hex_color):
        try:
            c = hex_color.lstrip('#')
            r = min(255, int(c[0:2], 16) + 20)
            g = min(255, int(c[2:4], 16) + 20)
            b = min(255, int(c[4:6], 16) + 20)
            return f"#{r:02X}{g:02X}{b:02X}"
        except Exception:
            return hex_color
    
    def create_chat_button(self):
        """Create floating chat button"""
        self.chat_button = QPushButton("")
        self.chat_button.setFixedSize(60, 60)
        try:
            self.chat_button.setIcon(build_line_icon("chat", "#FFFFFF", 26, stroke_width=2))
            self.chat_button.setIconSize(QSize(26, 26))
        except Exception:
            pass
        self.chat_button.setStyleSheet("""
            QPushButton {
                background-color: #7F56D9;
                border: none;
                border-radius: 30px;
                color: #FFFFFF;
                font-size: 24px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #8B66E9;
            }
            QPushButton:pressed {
                background-color: #6B46C1;
            }
        """)
        
        # Position the button (will be set in resize event)
        self.chat_button.setParent(self)
        self.chat_button.clicked.connect(self.toggle_chat)
        self.chat_button.raise_()
        self.chat_button.show()
    
    def resizeEvent(self, event):
        super().resizeEvent(event)
        if getattr(self, "_cards_fit_width", -1) != self.width():
            self._cards_fit_width = self.width()
            # Debounce: kéo cạnh cửa sổ bắn hàng chục resizeEvent; chỉ đo lại
            # chiều cao thẻ MỘT lần sau khi người dùng dừng tay (~90ms).
            try:
                timer = getattr(self, "_height_debounce", None)
                if timer is None:
                    timer = QTimer(self)
                    timer.setSingleShot(True)
                    timer.timeout.connect(self._sync_card_heights)
                    self._height_debounce = timer
                timer.start(90)
            except Exception:
                QTimer.singleShot(0, self._sync_card_heights)
        if hasattr(self, 'chat_button'):
            btn_size = max(48, min(72, int(min(self.width(), self.height()) * 0.06)))
            self.chat_button.setFixedSize(btn_size, btn_size)
            x = self.width() - btn_size - 20
            y = self.height() - btn_size - 20
            self.chat_button.move(x, y)
        try:
            w_scale = self.width() / 1200 if self.width() else 1.0
            h_scale = self.height() / 800 if self.height() else 1.0
            scale = max(0.60, min(1.60, min(w_scale, h_scale)))
        except Exception:
            scale = 1.0
        if hasattr(self, 'help_btn'):
            size = max(40, min(64, int(self.width() * 0.04)))
            self.help_btn.setFixedSize(size, size)
        if hasattr(self, 'settings_btn'):
            size = max(40, min(64, int(self.width() * 0.04)))
            self.settings_btn.setFixedSize(size, size)
        try:
            if hasattr(self, 'cards_layout'):
                if self.width() < 1100:
                    self.cards_layout.setDirection(QBoxLayout.TopToBottom)
                    self.cards_layout.setSpacing(16)
                else:
                    self.cards_layout.setDirection(QBoxLayout.LeftToRight)
                    self.cards_layout.setSpacing(30)
        except Exception:
            pass
        # apply_style tự cache theo (theme, tỉ lệ) nên gọi mỗi lần resize
        # vẫn rẻ; chỉ khi tỉ lệ đổi mới dựng lại QSS/tiêu đề.
        try:
            self.apply_style(scale)
        except Exception:
            pass

    def refresh_theme(self):
        try:
            w_scale = self.width() / 1200 if self.width() else 1.0
            h_scale = self.height() / 800 if self.height() else 1.0
            scale = max(0.60, min(1.60, min(w_scale, h_scale)))
        except Exception:
            scale = 1.0
        # Đổi theme: bỏ cache để QSS + tiêu đề gradient được dựng lại.
        self._style_cache_key = None
        self.apply_style(scale)

    def set_language(self, lang: str):
        from eduplay.core.i18n import I18n
        l = lang or 'en'
        try:
            if hasattr(self, "_home_title_label"):
                self._home_title_label.setText(I18n.t("intro.title", l))
            if hasattr(self, "_home_subtitle_label"):
                self._home_subtitle_label.setText(I18n.t("intro.tagline", l))
            if hasattr(self, 'create_title_label'):
                self.create_title_label.setText(I18n.t('home.create_title', l))
            if hasattr(self, 'create_desc_label'):
                self.create_desc_label.setText(I18n.t('home.create_desc', l))
            if hasattr(self, 'create_button'):
                self.create_button.setText(I18n.t('home.create_btn', l))
            if hasattr(self, 'edit_title_label'):
                self.edit_title_label.setText(I18n.t('home.edit_title', l))
            if hasattr(self, 'edit_desc_label'):
                self.edit_desc_label.setText(I18n.t('home.edit_desc', l))
            if hasattr(self, 'edit_button'):
                self.edit_button.setText(I18n.t('home.edit_btn', l))
            if hasattr(self, 'play_title_label'):
                self.play_title_label.setText(I18n.t('home.play_title', l))
            if hasattr(self, 'play_desc_label'):
                self.play_desc_label.setText(I18n.t('home.play_desc', l))
            if hasattr(self, 'play_button'):
                self.play_button.setText(I18n.t('home.play_btn', l))
            if hasattr(self, 'quick_create_btn'):
                self.quick_create_btn.setText(I18n.t('home.quick.create', l))
            if hasattr(self, 'quick_recent_btn'):
                self.quick_recent_btn.setText(I18n.t('home.quick.recent', l))
            if hasattr(self, 'quick_import_btn'):
                self.quick_import_btn.setText(I18n.t('home.quick.import', l))
            if hasattr(self, 'quick_publish_btn'):
                self.quick_publish_btn.setText(I18n.t('home.quick.publish', l))
            if hasattr(self, 'resume_btn'):
                self.resume_btn.setText(I18n.t('home.quick.resume', l))
        except Exception:
            pass
        # setText() xoá pixmap tiêu đề ở theme sáng -> dựng lại đúng giao diện cũ.
        try:
            self._style_cache_key = None
            self.apply_style(getattr(self, "_last_scale", 1.0))
        except Exception:
            pass
    
    def on_create_new(self):
        """Handle create new button click"""
        self.create_new_clicked.emit()
    
    def on_edit_project(self):
        """Handle edit project button click"""
        self.edit_project_clicked.emit()
    
    def on_play_game(self):
        """Handle play game button click"""
        self.play_game_clicked.emit()

    def on_open_recent(self):
        self.open_recent_clicked.emit()

    def on_import_questions(self):
        self.import_questions_clicked.emit()

    def on_quick_publish(self):
        self.quick_publish_clicked.emit()

    def on_resume(self):
        self.resume_clicked.emit()

    def on_play_recent(self):
        self.play_recent_clicked.emit()

    def on_screenshot(self):
        self.screenshot_clicked.emit()

    def show_help(self):
        """Emit help request to MainWindow"""
        self.help_requested.emit()
    
    def show_settings(self):
        """Emit settings request to MainWindow"""
        self.settings_requested.emit()
    
    def toggle_chat(self):
        """Toggle AI chat widget"""
        self.chat_toggled.emit()

    def animate_cards_entrance(self):
        """Animate action cards from slightly below with fade-in."""
        try:
            cards = [getattr(self, "create_card", None), getattr(self, "edit_card", None), getattr(self, "play_card", None)]
            cards = [c for c in cards if c is not None]
            if not cards:
                return
            try:
                self._entrance_anim_refs = []
            except Exception:
                pass
            base_delay = 40
            stagger = _motion_ms(110)
            lift = 26
            duration = 360
            for i, card in enumerate(cards):
                try:
                    end_pos = card.pos()
                    start_pos = QPoint(end_pos.x(), end_pos.y() + lift)
                    try:
                        card.move(start_pos)
                    except Exception:
                        pass
                    eff = card.graphicsEffect()
                    if not isinstance(eff, QGraphicsOpacityEffect):
                        eff = QGraphicsOpacityEffect(card)
                        card.setGraphicsEffect(eff)
                    eff.setOpacity(0.0)
                    pos_anim = QPropertyAnimation(card, b"pos", self)
                    pos_anim.setDuration(_motion_ms(duration))
                    pos_anim.setStartValue(start_pos)
                    pos_anim.setEndValue(end_pos)
                    pos_anim.setEasingCurve(QEasingCurve.OutCubic)
                    op_anim = QPropertyAnimation(eff, b"opacity", self)
                    op_anim.setDuration(_motion_ms(duration - 40))
                    op_anim.setStartValue(0.0)
                    op_anim.setEndValue(1.0)
                    op_anim.setEasingCurve(QEasingCurve.OutCubic)
                    grp = QParallelAnimationGroup(self)
                    grp.addAnimation(pos_anim)
                    grp.addAnimation(op_anim)

                    def _cleanup_effect(card=card, grp=grp):
                        # QGraphicsOpacityEffect giu nguyen tren card se
                        # lam MOI khung hinh phai ve qua 1 buffer trung gian
                        # (mat ~1 lan render), VA vo hieu hoa quang sang cua
                        # badge con (Qt khong ho tro effect long nhau).
                        # Vi vay phai go bang moi gia: kiem tra theo LOAI chu
                        # khong so sanh identity (PySide co the tra wrapper
                        # Python khac nhau cho cung mot effect C++).
                        try:
                            from PySide6.QtWidgets import QGraphicsOpacityEffect

                            if isinstance(card.graphicsEffect(), QGraphicsOpacityEffect):
                                card.setGraphicsEffect(None)
                        except Exception:
                            pass

                    grp.finished.connect(_cleanup_effect)
                    delay = base_delay + i * stagger
                    QTimer.singleShot(delay, grp.start)
                    # Lưới an toàn: nếu `finished` không phát (duration 0 khi
                    # bật "giảm chuyển động", hoặc group bị huỷ), effect mờ
                    # vẫn phải được gỡ - nếu còn, badge con (có effect riêng)
                    # sẽ không được vẽ vì Qt không hỗ trợ effect lồng nhau.
                    QTimer.singleShot(delay + _motion_ms(duration) + 260,
                                      _cleanup_effect)
                    self._entrance_anim_refs.append(grp)
                except Exception:
                    continue
        except Exception:
            pass

"""
Nguyen-Thanh-Tan ¬_¬
"""
