"""
Home Screen - Main landing screen with 3 action cards
"""

from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
                              QLabel, QFrame, QSpacerItem, QSizePolicy, QBoxLayout,
                              QGraphicsEffect)
from PySide6.QtCore import (Signal, Qt, QSize, QPoint, QPointF, QPropertyAnimation,
                            QEasingCurve, QParallelAnimationGroup, QSequentialAnimationGroup,
                            QTimer, Property)
from PySide6.QtGui import QFont, QIcon, QPixmap, QPainter
from eduplay.ui.icon_factory import build_line_icon
from eduplay.ui.motion import ms as _motion_ms

from eduplay.core.asset_loader import materialize_asset_file


class _CardEntranceEffect(QGraphicsEffect):
    """Trượt lên + mờ dần cho 3 thẻ trang chủ.

    Vẽ lại chính nội dung thẻ với một độ lệch dọc (offsetY) và độ mờ
    (fadeOpacity). Vì nội dung chỉ được vẽ trong khung của thẻ nên phần trượt
    KHÔNG tràn sang vị trí của thẻ khác (khác hẳn việc move() widget trong
    layout - vốn bị layout ghi đè và đè lên thẻ bên cạnh).
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        self._offset_y = 0.0
        self._fade = 1.0

    def _get_offset_y(self):
        return self._offset_y

    def _set_offset_y(self, value):
        try:
            v = float(value)
        except Exception:
            v = 0.0
        if v != self._offset_y:
            self._offset_y = v
            try:
                self.update()
            except Exception:
                pass

    offsetY = Property(float, _get_offset_y, _set_offset_y)

    def _get_fade(self):
        return self._fade

    def _set_fade(self, value):
        try:
            v = max(0.0, min(1.0, float(value)))
        except Exception:
            v = 1.0
        if v != self._fade:
            self._fade = v
            try:
                self.update()
            except Exception:
                pass

    fadeOpacity = Property(float, _get_fade, _set_fade)

    def draw(self, painter: QPainter):
        offset = QPoint(0, 0)
        try:
            pixmap = self.sourcePixmap(Qt.LogicalCoordinates, offset)
        except Exception:
            try:
                pixmap = self.sourcePixmap()
            except Exception:
                pixmap = None
        if not pixmap or pixmap.isNull():
            return
        painter.save()
        try:
            painter.setOpacity(self._fade)
            dy = int(round(self._offset_y))
            painter.drawPixmap(offset.x(), offset.y() + dy, pixmap)
        finally:
            painter.restore()


class _TetPetalOverlay(QWidget):
    """Lớp phủ trong suốt vẽ cánh hoa rơi ĐÈ LÊN trên cùng màn hình."""

    def __init__(self, home: "HomeScreen"):
        super().__init__(home)
        self._home = home
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setStyleSheet("background: transparent;")
        self.hide()

    def paintEvent(self, event):
        home = self._home
        petals = getattr(home, "_tet_petals", None)
        if not petals:
            return
        try:
            import math, time as _time
            from PySide6.QtGui import QPainter
            from PySide6.QtCore import QRect
            from eduplay.core.event_theme import load_tet_pixmap
            p = QPainter(self)
            p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
            p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
            W, H = self.width(), self.height()
            now = _time.monotonic()
            last = getattr(home, "_tet_last_petal_t", None)
            dt = 0.016 if last is None else max(0.0, min(0.05, now - last))
            home._tet_last_petal_t = now
            alive = []
            for pt in petals:
                pt["age"] = pt.get("age", 0.0) + dt
                life = pt.get("life", 5.0)
                if pt["age"] >= life or pt.get("y", 0) > H + 40:
                    continue
                pt["phase"] = pt.get("phase", 0.0) + dt * pt.get("sway", 1.0)
                pt["x"] = pt.get("x", 0.0) + (pt.get("vx", 0.0) + math.sin(pt["phase"]) * 22.0) * dt
                pt["y"] = pt.get("y", 0.0) + pt.get("vy", 50.0) * dt
                pt["rot"] = pt.get("rot", 0.0) + pt.get("vr", 40.0) * dt
                age = pt["age"]
                fade_in = min(1.0, age / 0.4)
                fade_out = min(1.0, max(0.0, (life - age) / 0.8))
                alpha = pt.get("opacity", 0.7) * fade_in * fade_out
                kind = pt.get("kind", "tet_petal_peach.png")
                ppm = load_tet_pixmap(kind)
                if ppm is None or ppm.isNull():
                    alive.append(pt)
                    continue
                psz = int(pt.get("size", 16))
                spm = ppm.scaled(psz, psz, Qt.AspectRatioMode.KeepAspectRatio,
                                 Qt.TransformationMode.SmoothTransformation)
                p.save()
                p.setOpacity(alpha)
                p.translate(pt["x"] + psz / 2, pt["y"] + psz / 2)
                p.rotate(pt["rot"])
                p.drawPixmap(QRect(-psz // 2, -psz // 2, psz, psz), spm)
                p.restore()
                alive.append(pt)
            home._tet_petals = alive
            p.end()
        except Exception:
            pass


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

        # Event Tết Đinh Mùi 2027: trang trí NỀN (đèn lồng 2 góc trên, hoa rải
        # mép dưới) vẽ trong paintEvent — không thêm chữ, không chiếm layout.
        # Tự ẩn sau sự kiện (15/12/2026 – 28/02/2027).
        self._tet_banner = None
        self._tet_title_label = None
        self._tet_sub_label = None
        self._tet_pixmaps = []
        try:
            from eduplay.core.event_theme import is_tet_event_active, asset_path
            if is_tet_event_active():
                def _pm(name: str) -> QPixmap:
                    p = QPixmap(asset_path(name))
                    return p if not p.isNull() else QPixmap()
                self._tet_pixmaps = [
                    # góc trên: đèn lồng treo 2 bên
                    ("top_l", _pm("tet_lantern.png"), 86),
                    ("top_r", _pm("tet_lantern.png"), 86),
                    # rải hoa/bao lì xì/pháo đối xứng 2 bên quanh đèn
                    ("bot_1", _pm("tet_blossom.png"), 28),
                    ("bot_2", _pm("tet_red_envelope.png"), 26),
                    ("bot_3", _pm("tet_blossom.png"), 22),
                    ("bot_4", _pm("tet_firecracker.png"), 24),
                    ("bot_5", _pm("tet_blossom.png"), 28),
                    # thêm điểm trang trí giữa 2 bên
                    ("mid_l", _pm("tet_red_envelope.png"), 24),
                    ("mid_r", _pm("tet_blossom.png"), 24),
                    # góc dưới: cành hoa điểm xuyết (mờ dần vào nền)
                    ("foot_l", _pm("tet_blossom.png"), 40),
                    ("foot_r", _pm("tet_cherry.png"), 36),
                    # thêm hoa góc trên phụ
                    ("top_l2", _pm("tet_blossom.png"), 22),
                    ("top_r2", _pm("tet_blossom.png"), 22),
                ]
                self._tet_banner = True  # cờ "đang hiện"
                # Hiệu ứng: trôi lơ lửng + xoay nhẹ (vẽ nền, không đụng layout)
                self._tet_phase = 0.0
                self._tet_anim_p = None
                try:
                    self._tet_anim_p = QPropertyAnimation(self, b"tetPhase", self)
                    self._tet_anim_p.setDuration(6000)
                    self._tet_anim_p.setStartValue(0.0)
                    self._tet_anim_p.setEndValue(6.2832)
                    self._tet_anim_p.setLoopCount(-1)
                    self._tet_anim_p.setEasingCurve(QEasingCurve.Type.Linear)
                    self._tet_anim_p.start()
                except Exception:
                    self._tet_anim_p = None
                if self._tet_anim_p is None:
                    self._tet_timer = QTimer(self)
                    self._tet_timer.setInterval(60)
                    self._tet_timer.timeout.connect(self._tick_tet_anim)
                    self._tet_timer.start()
                # Cánh hoa rơi đợt (burst) — lần đầu khi khởi động, sau đó ngẫu nhiên
                self._tet_petals = []
                self._tet_last_petal_t = None
                self._tet_burst_timer = QTimer(self)
                self._tet_burst_timer.setSingleShot(True)
                self._tet_burst_timer.timeout.connect(self._spawn_tet_petal_burst)
                # Lần đầu: ngay sau khi khởi động app (delay nhỏ để widget sẵn sàng)
                QTimer.singleShot(900, self._spawn_tet_petal_burst)
                # Overlay phủ lên trên cùng để cánh hoa rơi đè lên mọi thứ
                try:
                    self._tet_overlay = _TetPetalOverlay(self)
                    self._tet_overlay.setGeometry(self.rect())
                    self._tet_overlay.show()
                    self._tet_overlay.raise_()
                except Exception:
                    self._tet_overlay = None
        except Exception:
            pass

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

    def _apply_tet_texts(self, lang: str | None = None):
        """Event Tết 2027: cập nhật dòng chào Tết theo ngôn ngữ + theme hiện tại."""
        try:
            if getattr(self, "_tet_banner", None) is None:
                return
            from eduplay.core.i18n import I18n
            if not lang:
                from eduplay.core.settings_manager import SettingsManager
                lang = SettingsManager().get_language() or "en"
            l = lang
            try:
                _dark = (getattr(self, "theme", None) or "") == "dark"
            except Exception:
                _dark = False
            if not getattr(self, "theme", None):
                # HomeScreen chưa có thuộc tính theme → đọc từ cài đặt
                try:
                    from eduplay.core.settings_manager import SettingsManager as _SM2
                    _dark = (_SM2().get("theme", "light") or "light") == "dark"
                except Exception:
                    _dark = False
            if _dark:
                title_c, sub_c = "#FFB74D", "#E8C07A"
            else:
                title_c, sub_c = "#B3261E", "#8A5A00"
            if self._tet_title_label is not None:
                self._tet_title_label.setText(I18n.t("event.tet.banner_title", l))
                self._tet_title_label.setStyleSheet(
                    f"color: {title_c}; font-size: 17px; font-weight: 800;"
                    "background: transparent; border: none;"
                )
            if self._tet_sub_label is not None:
                self._tet_sub_label.setText(I18n.t("event.tet.banner_sub", l))
                self._tet_sub_label.setStyleSheet(
                    f"color: {sub_c}; font-size: 12px;"
                    "background: transparent; border: none;"
                )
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

    def _get_tet_phase(self):
        return float(getattr(self, "_tet_phase", 0.0))

    def _set_tet_phase(self, value):
        self._tet_phase = float(value)
        try:
            self.update()
        except Exception:
            pass
        try:
            ov = getattr(self, "_tet_overlay", None)
            if ov is not None and ov.isVisible():
                ov.update()
        except Exception:
            pass

    tetPhase = Property(float, _get_tet_phase, _set_tet_phase)


    def _spawn_tet_petal_burst(self):
        """Tạo 1 đợt cánh hoa rơi (burst). Lần đầu khi khởi động, sau đó ngẫu nhiên."""
        try:
            import random
            if not getattr(self, "_tet_pixmaps", None):
                return
            W = max(300, self.width())
            H = max(400, self.height())
            count = random.randint(14, 24)
            petals = getattr(self, "_tet_petals", None)
            if petals is None:
                petals = []
                self._tet_petals = petals
            for _ in range(count):
                petals.append({
                    "x": random.uniform(-30, W + 30),
                    "y": random.uniform(-H * 0.7, -10),
                    "vx": random.uniform(-26, 26),
                    "vy": random.uniform(55, 110),
                    "rot": random.uniform(0, 360),
                    "vr": random.uniform(-120, 120),
                    "size": random.randint(14, 28),
                    "opacity": random.uniform(0.55, 0.95),
                    "sway": random.uniform(0.8, 2.0),
                    "phase": random.uniform(0, 6.2832),
                    "life": random.uniform(10.0, 18.0),
                    "age": 0.0,
                    "kind": random.choice([
                        "tet_petal_peach.png", "tet_petal_pink.png",
                        "tet_petal_light.png", "tet_petal_round.png",
                        "tet_petal_peach.png",
                    ]),
                })
            # Giới hạn tổng để tránh tích tụ
            if len(petals) > 400:
                del petals[:-400]
            # Đảm bảo overlay nằm trên cùng
            try:
                ov = getattr(self, "_tet_overlay", None)
                if ov is not None:
                    ov.setGeometry(self.rect())
                    ov.show()
                    ov.raise_()
            except Exception:
                pass
            # Lên lịch đợt tiếp theo (~1 phút, có ngẫu nhiên nhẹ)
            delay = random.randint(55000, 70000)
            t = getattr(self, "_tet_burst_timer", None)
            if t is not None:
                t.start(delay)
        except Exception:
            pass
    def _tick_tet_anim(self):
        self._tet_phase = (self._tet_phase + 0.02) % 6.2832
        try:
            self.update()
        except Exception:
            pass
        try:
            ov = getattr(self, "_tet_overlay", None)
            if ov is not None and ov.isVisible():
                ov.update()
        except Exception:
            pass

    def paintEvent(self, event):
        """Trang trí Tết trên nền: vẽ SAU nền, TRƯỚC các widget con."""
        super().paintEvent(event)
        items = getattr(self, "_tet_pixmaps", None)
        if not items:
            return
        try:
            import math
            from PySide6.QtGui import QPainter
            from PySide6.QtCore import QRect
            p = QPainter(self)
            p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
            p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
            phase = float(getattr(self, "_tet_phase", 0.0))
            W, H = self.width(), self.height()
            # Nền hoa mai mờ nhẹ rải khắp màn hình
            try:
                from eduplay.core.event_theme import load_tet_pixmap
                pm_bg = load_tet_pixmap("tet_blossom.png")
                if not pm_bg.isNull():
                    sp = pm_bg.scaled(14, 14, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
                    p.save()
                    p.setOpacity(0.08)
                    cols = max(10, W // 90)
                    rows = max(6, H // 90)
                    for i in range(cols + 1):
                        for j in range(rows + 1):
                            x = int(W * (i / max(1, cols)) + math.sin(i*0.7 + j*1.3) * 18) - 7
                            y = int(H * (j / max(1, rows)) + math.cos(i*1.1 + j*0.9) * 14) - 7
                            if 60 < y < H - 60:
                                p.drawPixmap(x, y, sp)
                    p.restore()
                pm_bg2 = load_tet_pixmap("tet_cherry.png")
                if not pm_bg2.isNull():
                    sp2 = pm_bg2.scaled(11, 11, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
                    p.save()
                    p.setOpacity(0.05)
                    for i in range(0, cols + 1, 2):
                        for j in range(0, rows + 1, 2):
                            x = int(W * (i / max(1, cols)) + 35 + math.sin(i*1.4 + j*0.8) * 14)
                            y = int(H * (j / max(1, rows)) + 25 + math.cos(i*0.6 + j*1.5) * 12)
                            if 60 < y < H - 60:
                                p.drawPixmap(x, y, sp2)
                    p.restore()
            except Exception:
                pass
            # Dây đèn lồng nhỏ treo ngang mép trên
            try:
                from eduplay.core.event_theme import load_tet_pixmap
                pm_small = load_tet_pixmap("tet_lantern.png")
                if not pm_small.isNull():
                    n = max(3, min(7, W // 200))
                    for i in range(n):
                        frac = (i + 1) / (n + 1)
                        lx = int(W * frac) - 14
                        # bỏ vùng giữa (chỗ tiêu đề) — chỉ để 2 bên
                        if 0.35 < frac < 0.65:
                            continue
                        bob = math.sin(phase * 0.8 + i * 0.9) * 2.5
                        ang = math.sin(phase * 0.6 + i) * 6.0
                        sz = 28
                        sp = pm_small.scaled(sz, sz, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
                        p.save()
                        p.setOpacity(0.72)
                        p.translate(lx + sz/2, 70 + bob + sz/2)
                        p.rotate(ang)
                        p.drawPixmap(QRect(-sz//2, -sz//2, sz, sz), sp)
                        p.restore()
            except Exception:
                pass
            # Vầng sáng ấm nhẹ phía sau đèn lồng (nền)
            try:
                from PySide6.QtGui import QRadialGradient, QColor, QBrush, QPen
                for lx in (48 + 43, W - 48 - 43):
                    rg = QRadialGradient(lx, 100, 90)
                    rg.setColorAt(0.0, QColor(255, 190, 80, 55))
                    rg.setColorAt(0.5, QColor(255, 120, 60, 22))
                    rg.setColorAt(1.0, QColor(255, 120, 60, 0))
                    p.save()
                    p.setPen(QPen(Qt.PenStyle.NoPen))
                    p.setBrush(QBrush(rg))
                    p.drawEllipse(int(lx - 90), 10, 180, 180)
                    p.restore()
            except Exception:
                pass
            for slot, pm, size in items:
                if pm.isNull():
                    continue
                scaled = pm.scaled(
                    size, size, Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation)
                angle = 0.0
                opacity = 1.0
                bob = 0.0
                if slot == "top_l":
                    rect = QRect(48, 64, size, size)
                    bob = math.sin(phase) * 3.0
                    angle = math.sin(phase) * 4.0
                elif slot == "top_r":
                    rect = QRect(W - size - 48, 64, size, size)
                    bob = math.sin(phase + 1.2) * 3.0
                    angle = math.sin(phase + 1.2) * 4.0
                elif slot == "foot_l":
                    rect = QRect(34, H - size - 34, size, size)
                    opacity = 0.45
                    angle = -18.0
                elif slot == "foot_r":
                    rect = QRect(W - size - 34, H - size - 34, size, size)
                    opacity = 0.40
                    angle = 22.0
                elif slot == "mid_l":
                    rect = QRect(22, int(H * 0.52), size, size)
                    opacity = 0.55
                    bob = math.sin(phase + 0.6) * 2.0
                    angle = math.sin(phase * 0.7) * 6.0
                elif slot == "mid_r":
                    rect = QRect(W - size - 22, int(H * 0.50), size, size)
                    opacity = 0.55
                    bob = math.sin(phase + 2.0) * 2.0
                    angle = math.sin(phase * 0.7 + 1.0) * 6.0
                elif slot == "top_l2":
                    rect = QRect(96, 118, size, size)
                    opacity = 0.75
                    bob = math.sin(phase + 0.4) * 2.0
                    angle = math.sin(phase + 0.4) * 10.0
                elif slot == "top_r2":
                    rect = QRect(W - size - 96, 118, size, size)
                    opacity = 0.75
                    bob = math.sin(phase + 1.8) * 2.0
                    angle = math.sin(phase + 1.8) * 10.0
                else:
                    # hoa nhỏ rải đối xứng quanh hai đèn lồng (vùng trống trên)
                    idx = int(slot.split("_")[1])
                    layout = {
                        1: ("left", 38, 162),
                        2: ("left", 46, 198),
                        3: ("right", 42, 158),
                        4: ("right", 38, 196),
                        5: ("left", 30, 228),
                    }
                    side, off, y = layout.get(idx, ("left", 40, 180))
                    x = off if side == "left" else W - size - off
                    rect = QRect(x, y, size, size)
                    bob = math.sin(phase + idx) * 2.5
                    angle = math.sin(phase + idx * 0.8) * 8.0
                    opacity = 0.9
                p.save()
                p.setOpacity(opacity)
                cx, cy = rect.center().x(), rect.center().y() + bob
                p.translate(cx, cy)
                if angle:
                    p.rotate(angle)
                p.drawPixmap(QRect(-size // 2, -size // 2, size, size), scaled)
                p.restore()

            # Thành phần đặc biệt: cụm hoa lớn góc phải dưới (nền)
            try:
                pm_big = load_tet_pixmap("tet_blossom.png")
                if not pm_big.isNull() and W > 400 and H > 400:
                    sz = min(120, int(min(W, H) * 0.12))
                    sp = pm_big.scaled(sz, sz, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
                    p.save()
                    p.setOpacity(0.28)
                    x = W - sz - 30
                    y = H - sz - 20
                    ang = math.sin(phase * 0.5) * 8.0
                    p.translate(x + sz/2, y + sz/2)
                    p.rotate(ang)
                    p.drawPixmap(QRect(-sz//2, -sz//2, sz, sz), sp)
                    p.restore()
                pm_big2 = load_tet_pixmap("tet_cherry.png")
                if not pm_big2.isNull() and W > 400 and H > 400:
                    sz2 = min(90, int(min(W, H) * 0.09))
                    sp2 = pm_big2.scaled(sz2, sz2, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
                    p.save()
                    p.setOpacity(0.22)
                    x2 = 30
                    y2 = H - sz2 - 20
                    ang2 = math.sin(phase * 0.4 + 1.0) * 6.0
                    p.translate(x2 + sz2/2, y2 + sz2/2)
                    p.rotate(ang2)
                    p.drawPixmap(QRect(-sz2//2, -sz2//2, sz2, sz2), sp2)
                    p.restore()
            except Exception:
                pass
            # Cánh hoa rơi nhẹ (trang trí động) — tính theo pha, không cần state.
            # Dùng pixmap hoa mai có sẵn (nhỏ, mờ).
            petal_src = None
            for slot, pm, _sz in items:
                if slot == "bot_1" and not pm.isNull():
                    petal_src = pm
                    break
            if petal_src is not None and W > 200 and H > 200:
                petal_specs = [
                    (0.10, 0.06, 18, 0.35, 0.0),
                    (0.28, 0.12, 14, 0.28, 1.1),
                    (0.72, 0.08, 16, 0.30, 2.4),
                    (0.88, 0.15, 13, 0.26, 3.2),
                    (0.52, 0.04, 12, 0.22, 4.1),
                ]
                for fx, fy0, psz, pop, phs in petal_specs:
                    drift = ((phase * 0.12 + phs) % 1.0)
                    x = int(W * fx + math.sin(phase + phs) * 22)
                    y = int((fy0 + drift * 0.55) * H)
                    if y > H - 40:
                        continue
                    spm = petal_src.scaled(
                        psz, psz, Qt.AspectRatioMode.KeepAspectRatio,
                        Qt.TransformationMode.SmoothTransformation)
                    p.save()
                    p.setOpacity(pop)
                    p.translate(x + psz / 2, y + psz / 2)
                    p.rotate(math.sin(phase * 1.3 + phs) * 35.0)
                    p.drawPixmap(QRect(-psz // 2, -psz // 2, psz, psz), spm)
                    p.restore()

            try:
                from eduplay.core.event_theme import paint_tet_petals
                paint_tet_petals(p, self.width(), self.height(), float(getattr(self, "_tet_phase", 0.0)), count=8, alpha=0.34)
            except Exception:
                pass
            p.end()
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
        try:
            ov = getattr(self, "_tet_overlay", None)
            if ov is not None:
                ov.setGeometry(self.rect())
                ov.raise_()
        except Exception:
            pass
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
        # Event Tết: đổi banner theo theme (dark/light)
        try:
            from eduplay.core.event_theme import banner_path, is_tet_event_active
            if getattr(self, "_tet_banner", None) is not None and is_tet_event_active():
                self._apply_tet_texts()
        except Exception:
            pass

    def set_language(self, lang: str):
        from eduplay.core.i18n import I18n
        # Event Tết: banner theo ngôn ngữ
        try:
            self._apply_tet_texts(lang)
        except Exception:
            pass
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

    _ENTRANCE_LIFT = 26

    def _action_cards(self):
        """Trả về 3 thẻ hành động (bỏ qua thẻ chưa tạo)."""
        return [c for c in (getattr(self, "create_card", None),
                            getattr(self, "edit_card", None),
                            getattr(self, "play_card", None)) if c is not None]

    def _ensure_entrance_effect(self, card):
        eff = card.graphicsEffect()
        if not isinstance(eff, _CardEntranceEffect):
            eff = _CardEntranceEffect(card)
            card.setGraphicsEffect(eff)
        return eff

    def prepare_cards_entrance(self):
        """Ẩn 3 thẻ (mờ hẳn + tụt xuống) NGAY, trước khi màn Home lộ ra.

        Gọi hàm này khi overlay khởi động còn đang che màn hình để người dùng
        KHÔNG thấy thẻ nằm sẵn ở vị trí cuối rồi mới chạy hiệu ứng.
        """
        for card in self._action_cards():
            try:
                eff = self._ensure_entrance_effect(card)
                eff._set_offset_y(float(self._ENTRANCE_LIFT))
                eff._set_fade(0.0)
            except Exception:
                pass

    def animate_cards_entrance(self):
        """3 thẻ trượt từ dưới lên + mờ dần, hiện lần lượt.

        Dùng _CardEntranceEffect (vẽ lệch nội dung trong khung của chính thẻ)
        thay cho move() widget, nên không đụng layout và không lấn sang thẻ kế.
        """
        try:
            cards = self._action_cards()
            if not cards:
                return
            # Huỷ mọi lần chạy cũ (kể cả phần chờ so le chưa kịp bắt đầu) để
            # một lần vào Home chỉ có MỘT hiệu ứng - tránh nhấp/nháy 3 thẻ khi
            # người dùng vào lại màn Home liên tiếp.
            for old_grp in getattr(self, "_entrance_anim_refs", []) or []:
                try:
                    old_grp.stop()
                    old_grp.deleteLater()
                except Exception:
                    pass
            self._entrance_anim_refs = []
            base_delay = 40
            stagger = 110
            lift = float(self._ENTRANCE_LIFT)
            duration = _motion_ms(360)
            if duration <= 0:
                # Giảm chuyển động: hiện thẳng, không animation.
                for card in cards:
                    try:
                        if isinstance(card.graphicsEffect(), _CardEntranceEffect):
                            card.setGraphicsEffect(None)
                    except Exception:
                        pass
                return
            for i, card in enumerate(cards):
                try:
                    eff = self._ensure_entrance_effect(card)
                    # Trạng thái đầu: tụt xuống + trong suốt.
                    eff._set_offset_y(lift)
                    eff._set_fade(0.0)
                    pos_anim = QPropertyAnimation(eff, b"offsetY")
                    pos_anim.setDuration(duration)
                    pos_anim.setStartValue(lift)
                    pos_anim.setEndValue(0.0)
                    pos_anim.setEasingCurve(QEasingCurve.OutCubic)
                    op_anim = QPropertyAnimation(eff, b"fadeOpacity")
                    op_anim.setDuration(max(1, duration - 40))
                    op_anim.setStartValue(0.0)
                    op_anim.setEndValue(1.0)
                    op_anim.setEasingCurve(QEasingCurve.OutCubic)
                    par = QParallelAnimationGroup()
                    par.addAnimation(pos_anim)
                    par.addAnimation(op_anim)

                    def _done(c=card, e=eff, g=par):
                        # Gỡ effect SAU khi chạy xong để nội dung con hiển thị bình
                        # thường; chỉ gỡ nếu effect vẫn là của chính lần chạy này.
                        try:
                            if c.graphicsEffect() is e:
                                c.setGraphicsEffect(None)
                        except Exception:
                            pass

                    # So le bằng QPauseAnimation nằm trong chính nhóm: dừng nhóm
                    # là huỷ luôn phần chờ, không để lại QTimer mồ côi.
                    seq = QSequentialAnimationGroup(self)
                    seq.addPause(base_delay + i * stagger)
                    seq.addAnimation(par)
                    seq.finished.connect(_done)
                    self._entrance_anim_refs.append(seq)
                    seq.start()
                except Exception:
                    continue
        except Exception:
            pass

    def fade_out_cards(self):
        """Ẩn 3 thẻ khi rời Home - KHÔNG đụng tới layout.

        Chỉ đặt effect về trạng thái trong suốt (fade=0, tụt xuống) thay vì
        setVisible(False). Nhờ vậy thẻ vẫn luôn chiếm chỗ trong layout nên khi
        quay lại Home khung hình không bị co rồi giãn ra (nguyên nhân gây giật).
        """
        for card in self._action_cards():
            try:
                eff = self._ensure_entrance_effect(card)
                eff._set_offset_y(float(self._ENTRANCE_LIFT))
                eff._set_fade(0.0)
            except Exception:
                pass
