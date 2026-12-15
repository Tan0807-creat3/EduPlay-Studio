"""
Editor Center Panel - Question editor and game configuration editor
"""

from PySide6.QtWidgets import (QApplication, QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QStackedWidget,
                               QTextEdit, QPlainTextEdit, QLineEdit, QSpinBox, QCheckBox,
                               QPushButton, QLabel, QGroupBox, QFrame, QScrollArea,
                               QListWidget, QListWidgetItem, QRadioButton, QButtonGroup,
                               QComboBox, QSizePolicy, QAbstractItemView, QStyle)
from PySide6.QtCore import Signal, Qt, Slot, QSignalBlocker, QEvent, QTimer, QSize
import re
import os
from PySide6.QtGui import QFont, QIcon, QTextOption, QPixmap, QTextDocument, QTextCursor
from eduplay.core.import_service import ImportService
from eduplay.core.asset_loader import materialize_asset_file
from eduplay.ui.widgets.custom_dropdown import FlatDropdown
from eduplay.ui.widgets.math_inline import MathTextEdit
from eduplay.core.i18n import I18n
from eduplay.core.settings_manager import SettingsManager


class _BaseInlineAnswerRow(QWidget):
    activated = Signal()
    delete_requested = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._focus_widgets = []
        self._delete_button = QPushButton(self)
        self._delete_button.setObjectName("answerDeleteButton")
        self._delete_button.setCursor(Qt.PointingHandCursor)
        self._delete_button.setFlat(True)
        self._delete_button.setFixedSize(22, 22)
        self._delete_button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self._delete_button.setToolTip(I18n.t("editor.center.remove_btn"))
        try:
            self._delete_button.setIcon(self.style().standardIcon(QStyle.StandardPixmap.SP_TrashIcon))
            self._delete_button.setIconSize(self._delete_button.size() * 0.58)
        except Exception:
            self._delete_button.setText("x")
        self._delete_button.clicked.connect(self.delete_requested.emit)
        self.setMouseTracking(True)

    def _register_focus_widget(self, widget: QWidget):
        if widget and widget not in self._focus_widgets:
            self._focus_widgets.append(widget)
            widget.installEventFilter(self)

    def _has_focus_inside(self) -> bool:
        return any(widget.hasFocus() for widget in self._focus_widgets)

    def _update_delete_visibility(self, visible: bool):
        # Keep the trash button visible at all times: users reported the row had
        # no delete button because it only appeared on hover.
        try:
            self._delete_button.setVisible(True)
        except Exception:
            pass

    def eventFilter(self, watched, event):
        if watched in self._focus_widgets:
            if event.type() == QEvent.Type.FocusIn:
                self._update_delete_visibility(True)
                self.activated.emit()
            elif event.type() == QEvent.Type.FocusOut and not self._has_focus_inside():
                self._update_delete_visibility(False)
        return super().eventFilter(watched, event)

    def enterEvent(self, event):
        self._update_delete_visibility(True)
        super().enterEvent(event)

    def leaveEvent(self, event):
        if not self._has_focus_inside():
            self._update_delete_visibility(False)
        super().leaveEvent(event)

    def mousePressEvent(self, event):
        self.activated.emit()
        super().mousePressEvent(event)


class MathToolbar(QWidget):
    """Single dropdown button for maths / chemistry.

    Clicking the button opens the dropdown immediately (no split button and
    no extra action).  Picking a template inserts it right where the caret is
    and opens the in-place editor inside the text box; picking a symbol just
    writes the symbol.
    """

    structure_requested = Signal(str)
    insert_requested = Signal(str)

    STRUCTURE_SYMBOLS = [
        ("a/b", "frac", "editor.math.struct_frac"),
        ("√", "sqrt", "editor.math.struct_sqrt"),
        ("ⁿ√", "root", "editor.math.struct_root"),
        ("xⁿ", "sup", "editor.math.struct_sup"),
        ("xₙ", "sub", "editor.math.struct_sub"),
        ("xₙⁿ", "supsub", "editor.math.struct_supsub"),
        ("∑", "sum", "editor.math.struct_sum"),
        ("∏", "prod", "editor.math.struct_prod"),
        ("∫", "int", "editor.math.struct_int"),
        ("∬", "iint", "editor.math.struct_iint"),
        ("∮", "oint", "editor.math.struct_oint"),
        ("( )", "paren", "editor.math.struct_paren"),
        ("[ ]", "bracket", "editor.math.struct_bracket"),
        ("| |", "abs", "editor.math.struct_abs"),
        ("x̄", "overline", "editor.math.struct_overline"),
        ("∠ABC", "widehat", "editor.math.struct_widehat"),
        ("x⃗", "vec", "editor.math.struct_vec"),
    ]

    # Symbols are split into themed groups so the dropdown stays readable
    # instead of showing one enormous wall of buttons.
    MATH_GROUPS = [
        ("editor.math.group_numbers", [
            ("±", "±"), ("∓", "∓"), ("×", "×"), ("÷", "÷"), ("·", "·"), ("⋅", "⋅"),
            ("%", "%"), ("‰", "‰"), ("°", "°"), ("′", "′"), ("″", "″"), ("∞", "∞"),
            ("π", "π"), ("½", "½"), ("⅓", "⅓"), ("¼", "¼"), ("¾", "¾"), ("⅔", "⅔"),
        ]),
        ("editor.math.group_compare", [
            ("<", "<"), (">", ">"), ("≤", "≤"), ("≥", "≥"), ("≠", "≠"), ("≈", "≈"),
            ("≡", "≡"), ("≅", "≅"), ("∼", "∼"), ("∝", "∝"), ("≪", "≪"), ("≫", "≫"),
        ]),
        ("editor.math.group_greek", [
            ("α", "α"), ("β", "β"), ("γ", "γ"), ("δ", "δ"), ("ε", "ε"), ("ζ", "ζ"),
            ("η", "η"), ("θ", "θ"), ("λ", "λ"), ("μ", "μ"), ("ν", "ν"), ("ξ", "ξ"),
            ("ρ", "ρ"), ("σ", "σ"), ("τ", "τ"), ("υ", "υ"), ("φ", "φ"), ("χ", "χ"),
            ("ψ", "ψ"), ("ω", "ω"), ("Γ", "Γ"), ("Δ", "Δ"), ("Θ", "Θ"), ("Λ", "Λ"),
            ("Ξ", "Ξ"), ("Π", "Π"), ("Σ", "Σ"), ("Φ", "Φ"), ("Ψ", "Ψ"), ("Ω", "Ω"),
        ]),
        ("editor.math.group_sets", [
            ("∈", "∈"), ("∉", "∉"), ("⊂", "⊂"), ("⊃", "⊃"), ("⊆", "⊆"), ("⊇", "⊇"),
            ("∪", "∪"), ("∩", "∩"), ("∅", "∅"), ("∀", "∀"), ("∃", "∃"), ("¬", "¬"),
            ("∧", "∧"), ("∨", "∨"), ("⊕", "⊕"), ("∴", "∴"), ("∵", "∵"),
            ("ℕ", "ℕ"), ("ℤ", "ℤ"), ("ℚ", "ℚ"), ("ℝ", "ℝ"), ("ℂ", "ℂ"),
        ]),
        ("editor.math.group_arrows", [
            ("→", "→"), ("←", "←"), ("↑", "↑"), ("↓", "↓"), ("↔", "↔"), ("↕", "↕"),
            ("⇒", "⇒"), ("⇐", "⇐"), ("⇔", "⇔"), ("⇑", "⇑"), ("⇓", "⇓"), ("↦", "↦"),
        ]),
        ("editor.math.group_geometry", [
            ("∠", "∠"), ("△", "△"), ("⊥", "⊥"), ("∥", "∥"), ("⌒", "⌒"),
            ("∂", "∂"), ("∇", "∇"), ("∑", "∑"), ("∏", "∏"), ("∫", "∫"),
            ("√", "√"), ("∛", "∛"),
        ]),
    ]

    CHEM_GROUPS = [
        ("editor.math.group_chem_reactions", [
            ("→", "→"), ("⇌", "⇌"), ("⇄", "⇄"), ("↑", "↑"), ("↓", "↓"),
            ("t°", "\\xrightarrow{t^{0}}"),
        ]),
        ("editor.math.group_chem_substances", [
            ("H₂O", "\\text{H}_2\\text{O}"),
            ("CO₂", "\\text{CO}_2"),
            ("O₂", "\\text{O}_2"),
            ("N₂", "\\text{N}_2"),
            ("H₂", "\\text{H}_2"),
            ("NH₃", "\\text{NH}_3"),
            ("CO", "\\text{CO}"),
            ("SO₂", "\\text{SO}_2"),
            ("NO₂", "\\text{NO}_2"),
            ("HCl", "\\text{HCl}"),
            ("HNO₃", "\\text{HNO}_3"),
            ("H₂SO₄", "\\text{H}_2\\text{SO}_4"),
            ("H₃PO₄", "\\text{H}_3\\text{PO}_4"),
            ("NaOH", "\\text{NaOH}"),
            ("KOH", "\\text{KOH}"),
            ("Ca(OH)₂", "\\text{Ca(OH)}_2"),
            ("NaCl", "\\text{NaCl}"),
            ("CaCO₃", "\\text{CaCO}_3"),
            ("CuSO₄", "\\text{CuSO}_4"),
            ("Fe₂O₃", "\\text{Fe}_2\\text{O}_3"),
            ("KMnO₄", "\\text{KMnO}_4"),
            ("CH₄", "\\text{CH}_4"),
            ("C₂H₅OH", "\\text{C}_2\\text{H}_5\\text{OH}"),
            ("CH₃COOH", "\\text{CH}_3\\text{COOH}"),
            ("C₆H₁₂O₆", "\\text{C}_6\\text{H}_{12}\\text{O}_6"),
        ]),
        ("editor.math.group_ions", [
            ("H⁺", "\\text{H}^+"),
            ("Na⁺", "\\text{Na}^+"),
            ("K⁺", "\\text{K}^+"),
            ("NH₄⁺", "\\text{NH}_4^+"),
            ("Ca²⁺", "\\text{Ca}^{2+}"),
            ("Mg²⁺", "\\text{Mg}^{2+}"),
            ("Cu²⁺", "\\text{Cu}^{2+}"),
            ("Fe²⁺", "\\text{Fe}^{2+}"),
            ("Fe³⁺", "\\text{Fe}^{3+}"),
            ("Al³⁺", "\\text{Al}^{3+}"),
            ("OH⁻", "\\text{OH}^-"),
            ("Cl⁻", "\\text{Cl}^-"),
            ("NO₃⁻", "\\text{NO}_3^-"),
            ("SO₄²⁻", "\\text{SO}_4^{2-}"),
            ("CO₃²⁻", "\\text{CO}_3^{2-}"),
            ("e⁻", "\\text{e}^-"),
        ]),
    ]

    # Flat views kept for callers/tests that only need the raw catalogue.
    MATH_SYMBOLS = [item for _title, items in MATH_GROUPS for item in items]
    CHEM_SYMBOLS = [item for _title, items in CHEM_GROUPS for item in items]

    def _lang(self):
        try:
            return SettingsManager().get_language() or "vi"
        except Exception:
            return "vi"

    def _t(self, key, fallback):
        try:
            return I18n.t(key, self._lang())
        except Exception:
            return fallback

    def __init__(self, parent=None, compact=False):
        super().__init__(parent)
        self._compact = bool(compact)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        text = "∑" if compact else f"∑  {self._t('editor.math.button_label', 'Toán/Hóa')}  ▾"
        self.btn = QPushButton(text, self)
        self.btn.setObjectName("mathToolbarButton")
        self.btn.setCursor(Qt.PointingHandCursor)
        h = 28 if compact else 30
        self.btn.setFixedHeight(h)
        if compact:
            self.btn.setFixedWidth(42)
        self.btn.setToolTip(self._t("editor.math.tooltip", "Chèn công thức / ký hiệu Toán – Hóa"))
        # the button is styled from the shared row/list stylesheet
        # (_ROW_QSS, #mathToolbarButton) instead of a per-instance sheet.
        self.btn.clicked.connect(self._toggle_popup)
        layout.addWidget(self.btn)

        # popup
        self.popup = QWidget(self, Qt.Popup | Qt.FramelessWindowHint)
        self.popup.setObjectName("mathToolbarPopup")
        # One stylesheet for the whole popup: grid buttons and group labels
        # pick it up through Qt's cascading instead of every button getting
        # its own setStyleSheet() call (thousands of calls while the panel
        # builds - that dominated app startup time).
        _GRID_BUTTON_QSS = (
            "QWidget#mathGridContainer { border: none; background: transparent; }"
            "QWidget#mathToolbarContent { border: none; background: transparent; }"
            "QPushButton#mathGridButton {"
            " background-color: #F8FAFC; color: #1F2937;"
            " border: 1px solid #E5E7EB; border-radius: 5px;"
            " font-size: 12px; font-weight: 600; padding: 0;"
            "}"
            "QPushButton#mathGridButton:hover { background-color: #E0E7FF; border-color: #A5B4FC; }"
            "QPushButton#mathGridButton:pressed { background-color: #C7D2FE; }"
        )
        _GROUP_LABEL_QSS = (
            "QLabel#mathGroupLabel { font-weight: bold; font-size: 10px; color: #64748B;"
            " border: none; background: transparent; padding: 2px 0; }"
        )
        self.popup.setStyleSheet(
            "QWidget#mathToolbarPopup {"
            " background-color: #FFFFFF; border: 1px solid #CBD5E1;"
            " border-radius: 8px; }"
            + _GRID_BUTTON_QSS
            + _GROUP_LABEL_QSS
        )
        outer = QVBoxLayout(self.popup)
        outer.setContentsMargins(1, 1, 1, 1)
        outer.setSpacing(0)
        # The (heavy) popup content is built lazily on first open so that
        # building dozens of these toolbars during editor construction does
        # not create hundreds of buttons up front.
        self._popup_built = False
        self._content = None
        self._scroll = None

    def _build_popup_content(self):
        """Build the symbol/structure grids (on first open)."""
        if getattr(self, "_popup_built", False):
            return
        self._popup_built = True
        self._scroll = QScrollArea(self.popup)
        self._scroll.setFrameShape(QFrame.NoFrame)
        self._scroll.setWidgetResizable(True)
        self._scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._scroll.setStyleSheet(
            "QScrollArea { background: transparent; border: none; }"
            "QScrollBar:vertical { width: 8px; background: transparent; }"
            "QScrollBar::handle:vertical { background: #CBD5E1; border-radius: 4px; min-height: 24px; }"
            "QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }"
        )
        self.popup.layout().addWidget(self._scroll)

        content = QWidget()
        content.setObjectName("mathToolbarContent")
        popup_layout = QVBoxLayout(content)
        popup_layout.setContentsMargins(10, 8, 10, 10)
        popup_layout.setSpacing(6)

        popup_layout.addWidget(self._make_group_label("editor.math.templates_group"))
        popup_layout.addWidget(
            self._make_grid(self.STRUCTURE_SYMBOLS, columns=4, btn_size=(58, 30),
                            prop="insert_kind", handler=self._on_structure_clicked)
        )
        for title, items in self.MATH_GROUPS:
            popup_layout.addWidget(self._make_group_label(title))
            popup_layout.addWidget(
                self._make_grid(items, columns=6, btn_size=(36, 30),
                                prop="insert_text", handler=self._on_symbol_clicked)
            )
        for title, items in self.CHEM_GROUPS:
            popup_layout.addWidget(self._make_group_label(title))
            popup_layout.addWidget(
                self._make_grid(items, columns=4, btn_size=(62, 30),
                                prop="insert_text", handler=self._on_symbol_clicked)
            )
        popup_layout.addStretch(1)
        self._scroll.setWidget(content)
        self._content = content

    def _make_group_label(self, text):
        # Styled once via the popup stylesheet (see __init__); no per-label
        # setStyleSheet() call.
        label = QLabel(self._t(text, text), self.popup)
        label.setObjectName("mathGroupLabel")
        return label

    def _make_grid(self, items, columns, btn_size, prop, handler):
        """Uniform grid so every group lines up in clean columns."""
        container = QWidget(self.popup)
        container.setObjectName("mathGridContainer")
        grid = QGridLayout(container)
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setHorizontalSpacing(4)
        grid.setVerticalSpacing(4)
        width, height = btn_size
        for index, item in enumerate(items):
            if isinstance(item, (list, tuple)):
                label, value = item[0], item[1]
                tip = item[2] if len(item) > 2 else value
            else:
                label = value = item
                tip = value
            btn = QPushButton(label, container)
            btn.setObjectName("mathGridButton")
            btn.setCursor(Qt.PointingHandCursor)
            btn.setFixedSize(width, height)
            btn.setToolTip(self._t(str(tip), str(tip)) if str(tip).startswith("editor.") else str(tip))
            btn.setProperty(prop, value)
            btn.clicked.connect(handler)
            grid.addWidget(btn, index // columns, index % columns, Qt.AlignmentFlag.AlignLeft)
        for column in range(columns):
            grid.setColumnMinimumWidth(column, width)
        grid.setColumnStretch(columns, 1)
        return container

    def _toggle_popup(self):
        if self.popup.isVisible():
            self.popup.hide()
            return
        if not getattr(self, "_popup_built", False):
            self._build_popup_content()
        self._content.adjustSize()
        content_hint = self._content.sizeHint()
        max_height = 560
        try:
            screen = self.btn.screen() or QApplication.primaryScreen()
            if screen is not None:
                max_height = min(max_height, int(screen.availableGeometry().height() * 0.72))
        except Exception:
            pass
        width = max(300, content_hint.width() + 22)
        height = min(max(220, content_hint.height() + 4), max_height)
        self.popup.setFixedSize(width, height)
        point = self.btn.mapToGlobal(self.btn.rect().bottomLeft())
        x = point.x()
        y = point.y() + 2
        try:
            screen = self.btn.screen() or QApplication.primaryScreen()
            if screen is not None:
                available = screen.availableGeometry()
                x = max(available.left() + 4, min(x, available.right() - width - 4))
                if y + height > available.bottom() - 4:
                    y = self.btn.mapToGlobal(self.btn.rect().topLeft()).y() - height - 2
                y = max(available.top() + 4, y)
        except Exception:
            pass
        self.popup.move(x, y)
        self.popup.show()

    def _on_structure_clicked(self):
        button = self.sender()
        if not button:
            return
        kind = button.property("insert_kind")
        self.popup.hide()
        if kind:
            self.structure_requested.emit(str(kind))

    def _on_symbol_clicked(self):
        button = self.sender()
        if not button:
            return
        text = button.property("insert_text")
        self.popup.hide()
        if text:
            self.insert_requested.emit(str(text))


class MathInputWidget(QWidget):
    """Text input with a math/chemistry dropdown and auto-growing frame."""

    text_changed = Signal(str)
    height_changed = Signal()

    def __init__(self, placeholder="", parent=None, min_height=34, max_height=128):
        super().__init__(parent)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)

        self.toolbar = MathToolbar(self, compact=True)
        layout.addWidget(self.toolbar, 0, Qt.AlignTop)

        self.editor = MathTextEdit(
            self, min_height=min_height, max_height=max_height, flat=True
        )
        if placeholder:
            self.editor.setPlaceholderText(placeholder)
        layout.addWidget(self.editor, 1)

        self.toolbar.structure_requested.connect(self.insert_structure)
        self.toolbar.insert_requested.connect(self.insert_text)
        self.editor.textChanged.connect(self._emit_text_changed)
        self.editor.height_changed.connect(self.height_changed.emit)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Minimum)

    def _emit_text_changed(self):
        self.text_changed.emit(self.editor.toPlainText())

    def insert_empty_formula(self):
        """Start an equation right where the caret is (edited in place)."""
        self.editor.setFocus()
        self.editor.insert_formula("")

    def insert_structure(self, kind):
        self.editor.setFocus()
        self.editor.insert_formula("", kind=str(kind or ""))

    def insert_text(self, text):
        if not text:
            return
        try:
            self.editor.setFocus()
            self.editor.insert_math(str(text))
        except Exception:
            cursor = self.editor.textCursor()
            cursor.insertText(str(text))
            self.editor.setTextCursor(cursor)

    def open_formula_dialog(self):
        """Open the big formula builder (kept for callers/tests, not on the UI)."""
        try:
            from eduplay.ui.widgets.math_formula_dialog import MathFormulaDialog

            cursor = self.editor.textCursor()
            initial = cursor.selectedText().replace("\u2029", "\n")
            formula = MathFormulaDialog.get_formula(self, initial)
            if formula:
                self.insert_text(formula)
        except Exception:
            pass

    def set_text(self, text):
        self.editor.setPlainText(str(text or ""))

    def text(self):
        return self.editor.toPlainText()

    def set_placeholder(self, text):
        self.editor.setPlaceholderText(str(text or ""))

    def refresh_height(self):
        self.editor.refresh_height()

    def focus(self):
        self.editor.setFocus()


# Row styles live ONCE on the owning list widgets below (Qt cascades them to
# descendants through the object names) instead of being re-parsed by
# setStyleSheet() for every single row - that per-row call dominated app
# startup time while building the editor.
_ROW_QSS = (
    "#optionRow, #matchingRow { background-color: transparent; border-radius: 8px; }"
    # KHONG co font-size o day: font cua cac o nay theo QFont duoc dat boi
    # apply_editor_font() (Cai dat phong chu). QSS font-size cung se de len
    # font nguoi dung chon.
    "QTextEdit#optionEditor, QTextEdit#matchingLeftEditor, QTextEdit#matchingRightEditor {"
    " background-color: #FFFFFF; color: #1F2937; border: 1px solid #E2E6EF;"
    " border-radius: 9px; padding: 4px 10px; }"
    "QTextEdit#optionEditor:focus, QTextEdit#matchingLeftEditor:focus, QTextEdit#matchingRightEditor:focus {"
    " background-color: #FBFCFF; border: 1px solid #93A5F8; }"
    "QPushButton#answerDeleteButton { border: none; background: transparent; padding: 0; }"
    "QPushButton#answerDeleteButton:hover { background-color: rgba(239, 68, 68, 0.12); border-radius: 14px; }"
    "QPushButton#optionCorrectButton { border: 1px solid #CBD5E1; border-radius: 12px;"
    " font-size: 15px; font-weight: 700; background-color: #FFFFFF; color: transparent; padding: 0; }"
    "QPushButton#optionCorrectButton:hover { border: 1px solid #10B981; background-color: #FFFFFF; }"
    "QPushButton#optionCorrectButton:checked { border: 1px solid #10B981;"
    " background-color: #ECFDF3; color: #10B981; }"
    "QPushButton#mathToolbarButton { background-color: #EEF2FF; color: #3730A3;"
    " border: 1px solid #C7D2FE; border-radius: 6px;"
    " font-size: 12px; font-weight: 700; padding: 0 6px; }"
    "QPushButton#mathToolbarButton:hover { background-color: #E0E7FF; border-color: #A5B4FC; }"
)


class _MultipleChoiceOptionRow(_BaseInlineAnswerRow):
    text_changed = Signal(str)
    correct_requested = Signal()
    height_changed = Signal()

    def __init__(self, text: str = "", is_correct: bool = False, parent=None):
        super().__init__(parent)
        self.setObjectName("optionRow")
        self._base_min_height = 40
        self._syncing_height = False
        layout = QHBoxLayout(self)
        layout.setContentsMargins(6, 3, 6, 3)
        layout.setSpacing(5)

        self.correct_button = QPushButton(self)
        self.correct_button.setObjectName("optionCorrectButton")
        self.correct_button.setCursor(Qt.PointingHandCursor)
        self.correct_button.setCheckable(True)
        self.correct_button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.correct_button.setFixedSize(24, 24)
        self.correct_button.clicked.connect(lambda _checked=False: self.correct_requested.emit())
        layout.addWidget(self.correct_button, 0, Qt.AlignTop)

        self.math_input = MathInputWidget(
            I18n.t("editor.center.option_placeholder"),
            self,
            min_height=34,
            max_height=140,
        )
        self.editor = self.math_input.editor
        self.editor.setObjectName("optionEditor")
        self.editor.textChanged.connect(self._emit_text_changed)
        layout.addWidget(self.math_input, 1)

        layout.addWidget(self._delete_button, 0, Qt.AlignTop)
        self._register_focus_widget(self.editor)
        self.update_state(text, is_correct)
        self._base_min_height = 40
        self._syncing_height = False
        self.editor.height_changed.connect(self._apply_row_height)
        self._apply_row_height()

    def _emit_text_changed(self):
        self.text_changed.emit(self.editor.toPlainText())

    def _apply_row_height(self):
        if self._syncing_height:
            return
        self._syncing_height = True
        try:
            margins = self.layout().contentsMargins() if self.layout() is not None else None
            pad = int(margins.top() + margins.bottom()) if margins is not None else 6
            natural = max(int(self.editor.height()) + pad + 2, int(self._base_min_height))
            if int(self.height()) != natural:
                self.setFixedHeight(natural)
        finally:
            self._syncing_height = False
        self.height_changed.emit()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if self.editor.width() > 0:
            self.editor.refresh_height()

    def update_state(self, text: str, is_correct: bool):
        text = str(text or "")
        if self.editor.toPlainText() != text:
            blocker = QSignalBlocker(self.editor)
            position = self.editor.textCursor().position()
            self.editor.setPlainText(text)
            cursor = self.editor.textCursor()
            cursor.setPosition(max(0, min(position, len(text))))
            self.editor.setTextCursor(cursor)
            del blocker
        btn_blocker = QSignalBlocker(self.correct_button)
        self.correct_button.setChecked(bool(is_correct))
        self.correct_button.setText("✓" if is_correct else "")
        del btn_blocker
        # correct-button look comes from the list stylesheet (_ROW_QSS)
        self.editor.refresh_height()
        self._apply_row_height()

    def focus_editor(self):
        self.editor.setFocus()
        self.editor.selectAll()


class _MatchingPairRow(_BaseInlineAnswerRow):
    values_changed = Signal(str, str)
    height_changed = Signal()

    def __init__(self, left: str = "", right: str = "", parent=None):
        super().__init__(parent)
        self.setObjectName("matchingRow")
        self._base_min_height = 40
        self._syncing_height = False
        layout = QHBoxLayout(self)
        layout.setContentsMargins(6, 3, 6, 3)
        layout.setSpacing(5)

        self.left_input = MathInputWidget(
            I18n.t("editor.center.left_column"), self, min_height=34, max_height=140
        )
        self.left_editor = self.left_input.editor
        self.left_editor.setObjectName("matchingLeftEditor")
        layout.addWidget(self.left_input, 1, Qt.AlignTop)

        self.right_input = MathInputWidget(
            I18n.t("editor.center.right_column"), self, min_height=34, max_height=140
        )
        self.right_editor = self.right_input.editor
        self.right_editor.setObjectName("matchingRightEditor")
        layout.addWidget(self.right_input, 1, Qt.AlignTop)

        layout.addWidget(self._delete_button, 0, Qt.AlignTop)
        self.left_editor.textChanged.connect(self._emit_values_changed)
        self.right_editor.textChanged.connect(self._emit_values_changed)
        self._register_focus_widget(self.left_editor)
        self._register_focus_widget(self.right_editor)
        self.update_values(left, right)
        self._base_min_height = 40
        self._syncing_height = False
        self.left_editor.height_changed.connect(self._apply_row_height)
        self.right_editor.height_changed.connect(self._apply_row_height)
        self._apply_row_height()

    def _apply_row_height(self):
        if self._syncing_height:
            return
        self._syncing_height = True
        try:
            margins = self.layout().contentsMargins() if self.layout() is not None else None
            pad = int(margins.top() + margins.bottom()) if margins is not None else 6
            tallest = max(int(self.left_editor.height()), int(self.right_editor.height()))
            natural = max(tallest + pad + 2, int(self._base_min_height))
            if int(self.height()) != natural:
                self.setFixedHeight(natural)
        finally:
            self._syncing_height = False
        self.height_changed.emit()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if self.left_editor.width() > 0:
            self.left_editor.refresh_height()
        if self.right_editor.width() > 0:
            self.right_editor.refresh_height()

    def _emit_values_changed(self):
        self.values_changed.emit(self.left_editor.toPlainText(), self.right_editor.toPlainText())

    def update_values(self, left: str, right: str):
        for editor, value in ((self.left_editor, left), (self.right_editor, right)):
            value = str(value or "")
            if editor.toPlainText() == value:
                continue
            blocker = QSignalBlocker(editor)
            position = editor.textCursor().position()
            editor.setPlainText(value)
            cursor = editor.textCursor()
            cursor.setPosition(max(0, min(position, len(value))))
            editor.setTextCursor(cursor)
            del blocker
        self.left_editor.refresh_height()
        self.right_editor.refresh_height()
        self._apply_row_height()

    def focus_left(self):
        self.left_editor.setFocus()
        self.left_editor.selectAll()

class EditorCenterPanel(QWidget):
    """Center panel for editing questions and game configuration"""
    
    # Signals
    question_updated = Signal(dict)  # Emits updated question data
    preview_requested = Signal()  # Request to update preview
    quick_preview_requested = Signal()  # Request quick preview for current question (single-question)
    unsaved_changed = Signal(bool)  # Notify when content becomes dirty
    game_config_updated = Signal(dict)  # Emits updated game config
    notice = Signal(str)  # Canh bao nhe (vd anh qua lon) - khong chan nguoi dung
    
    def __init__(self):
        super().__init__()
        self.current_project = None
        self.current_question = None
        self.current_mode = "question"  # "question" or "game_config"
        self.import_service = ImportService()
        self.is_processing_paste = False
        self._loading_question = False
        self._is_adjusting_points = False
        self._is_syncing_option_item = False
        self.init_ui()

    def _lang(self) -> str:
        try:
            return SettingsManager().get_language() or I18n.locale or "en"
        except Exception:
            return getattr(I18n, "locale", "en") or "en"

    def _t(self, key: str, fallback: str) -> str:
        try:
            return I18n.t(key, self._lang())
        except Exception:
            return fallback

    def _icon_text(self, icon: str, key: str, fallback: str) -> str:
        return f"{icon} {self._t(key, fallback)}"
    
    def init_ui(self):
        """Initialize the UI"""
        layout = QVBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        
        # Create stacked widget for different editing modes
        self.stacked_widget = QStackedWidget()
        self._empty_state_index = -1
        
        # Create question editor
        self.create_question_editor()
        
        # Create game config editor
        self.create_game_config_editor()

        self.create_empty_state()
        
        layout.addWidget(self.stacked_widget)
        self.setLayout(layout)
        
        # Apply theme-aware styling for container elements; let common widgets use global QSS
        try:
            from eduplay.core.settings_manager import SettingsManager
            theme = SettingsManager().get_theme() or 'dark'
        except Exception:
            theme = 'dark'
        bg = '#141A28' if theme == 'dark' else '#FFFFFF'
        panel = '#1C2436' if theme == 'dark' else '#F8FAFC'
        border = '#2B3346' if theme == 'dark' else '#CBD5E1'
        text_primary = '#FFFFFF' if theme == 'dark' else '#1A1A1A'
        alt = '#243050' if theme == 'dark' else '#F1F5F9'
        style = f"""
            EditorCenterPanel {{
                background-color: {bg};
                border: 1px solid {border};
            }}
            .editor-header {{
                background-color: {panel};
                color: {text_primary};
                font-size: 16px;
                font-weight: 700;
                padding: 15px 20px;
                border-bottom: 1px solid {border};
            }}
            QStackedWidget {{
                background-color: {bg};
            }}
            QWidget#editorCenterEmptyState {{
                background-color: {bg};
            }}
            QLabel#editorCenterEmptyArt {{
                background-color: transparent;
            }}
            .editor-content {{
                padding: 20px;
            }}
            .question-type-selector {{
                background-color: {panel};
                border: 1px solid {border};
                border-radius: 8px;
                padding: 10px;
                margin-bottom: 20px;
            }}
            QListWidget {{
                background-color: {panel};
                color: {text_primary};
                border: 1px solid {border};
                border-radius: 6px;
                outline: none;
                alternate-background-color: {alt};
            }}
            QListWidget::item {{
                padding: 10px 12px;
                border: none;
            }}
            QListWidget::item:selected {{
                background-color: #10B981;
                color: #FFFFFF;
            }}
            QListWidget::item:hover {{
                background-color: {alt};
                color: {text_primary};
            }}
        """
        # (style is defined above; row/button rules live in _ROW_QSS so they
        # survive theme changes that rewrite this sheet.)
        self.setStyleSheet(style + "\n" + _ROW_QSS)
        try:
            self.stacked_widget.setCurrentIndex(self._empty_state_index if self._empty_state_index >= 0 else 0)
        except Exception:
            pass

    def create_empty_state(self):
        widget = QWidget()
        widget.setObjectName("editorCenterEmptyState")
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(42, 34, 42, 34)
        layout.setSpacing(16)
        layout.addStretch()
        try:
            lang = SettingsManager().get_language() or "vi"
        except Exception:
            lang = "vi"

        self.empty_state_art = QLabel()
        self.empty_state_art.setAlignment(Qt.AlignCenter)
        self.empty_state_art.setMinimumHeight(260)
        self.empty_state_art.setObjectName("editorCenterEmptyArt")
        self._empty_state_art_loaded = False
        try:
            art_path = materialize_asset_file("eduplay/resources/icons/editing_frame.png")
            pixmap = QPixmap(str(art_path))
            if not pixmap.isNull():
                self.empty_state_art.setPixmap(
                    pixmap.scaled(460, 280, Qt.KeepAspectRatio, Qt.SmoothTransformation)
                )
                self._empty_state_art_loaded = True
        except Exception:
            pass
        if not self._empty_state_art_loaded:
            self.empty_state_art.setText("✏️")
            self.empty_state_art.setStyleSheet("font-size:120px;background:transparent;")
        layout.addWidget(self.empty_state_art, 0, Qt.AlignCenter)

        self.empty_state_title = QLabel(I18n.t("editor.center.welcome", lang))
        self.empty_state_title.setObjectName("editorCenterEmptyTitle")
        self.empty_state_title.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.empty_state_title)

        self.empty_state_subtitle = QLabel(I18n.t("editor.center.no_question", lang))
        self.empty_state_subtitle.setObjectName("editorCenterEmptySubtitle")
        self.empty_state_subtitle.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.empty_state_subtitle)
        layout.addStretch()
        self._empty_state_index = self.stacked_widget.addWidget(widget)
    
    def _content_font_family(self):
        """Family font noi dung theo Cai dat (mac dinh Segoe UI)."""
        try:
            from eduplay.core.settings_manager import SettingsManager

            editor = SettingsManager().get_editor_settings() or {}
            return str(editor.get("font_family") or "Segoe UI").replace('"', "").strip() or "Segoe UI"
        except Exception:
            return "Segoe UI"

    def _content_font_size(self):
        """Cỡ font noi dung theo Cai dat (mac dinh 12, gioi han 8-32)."""
        try:
            from eduplay.core.settings_manager import SettingsManager

            editor = SettingsManager().get_editor_settings() or {}
            return max(8, min(32, int(editor.get("font_size") or 12)))
        except Exception:
            return 12

    def _fade_stack_page(self):
        """Mo dan trang vua xuat hien trong stacked (~140ms).

        Dung khi doi giua trang trong, trang cau hoi va cau hinh tro choi.
        effect dat tren TRANG (khong tren ca panel) nen chi 1 lan render
        buffer nho. Reduce-motion thi khong lam gi.
        """
        try:
            from eduplay.ui.motion import motion_enabled

            if bool(motion_enabled()):
                return
        except Exception:
            return
        try:
            from PySide6.QtWidgets import QGraphicsOpacityEffect

            page = self.stacked_widget.currentWidget()
            if page is None or page.graphicsEffect() is not None:
                return
            eff = QGraphicsOpacityEffect(page)
            page.setGraphicsEffect(eff)
            eff.setOpacity(0.0)
            from PySide6.QtCore import QPropertyAnimation

            anim = QPropertyAnimation(eff, b"opacity", page)
            anim.setDuration(140)
            anim.setStartValue(0.0)
            anim.setEndValue(1.0)
            anim.finished.connect(lambda pg=page: pg.setGraphicsEffect(None))
            anim.start(QPropertyAnimation.DeleteWhenStopped)
        except Exception:
            pass

    def apply_editor_font(self, family=None, size=None):
        """Áp dụng font người dùng chọn trong Cài đặt cho các ô soạn NỘI DUNG
        câu hỏi (đề bài, giải thích, đáp án, ghép cặp).

        Lưu ý: đây KHÔNG phải font giao diện - chỉ các QTextEdit soạn nội dung
        mới nhận font này, phần còn lại của app vẫn dùng font hệ thống.
        """
        try:
            from eduplay.core.settings_manager import SettingsManager
            editor = SettingsManager().get_editor_settings() or {}
        except Exception:
            editor = {}
        try:
            fam = str(family or editor.get("font_family") or "Segoe UI").replace('"', "").strip() or "Segoe UI"
        except Exception:
            fam = "Segoe UI"
        try:
            sz = int(size if size is not None else (editor.get("font_size") or 12))
            sz = max(8, min(32, sz))
        except Exception:
            sz = 12
        try:
            from PySide6.QtGui import QFont
            font = QFont(fam, sz)
            # Tất cả QTextEdit trong panel trung tâm đều là ô soạn nội dung.
            for w in self.findChildren(QTextEdit):
                try:
                    w.setFont(font)
                except Exception:
                    pass
                # QSS theme (QWidget { font-size: 14px; }) ĐÈ lên setFont —
                # nên phải tiêm font vào stylesheet CỦA CHÍNH widget (ưu tiên
                # cao nhất) thì cỡ/font người dùng mới thật sự áp dụng.
                try:
                    base = w.property("_base_content_qss")
                    if base is None:
                        base = w.styleSheet() or ""
                        w.setProperty("_base_content_qss", base)
                    w.setStyleSheet(
                        (str(base)
                         + "\n/*content-font*/QTextEdit { font-family: '%s'; font-size: %dpt; }"
                           % (fam.replace("'", ""), sz)).strip()
                    )
                except Exception:
                    pass
        except Exception:
            pass

    def apply_theme(self, theme: str):
        t = 'dark' if str(theme).lower() == 'dark' else 'light'
        bg = '#141A28' if t == 'dark' else '#FFFFFF'
        panel = '#1C2436' if t == 'dark' else '#F8FAFC'
        border = '#2B3346' if t == 'dark' else '#E2E8F0'
        text_primary = '#FFFFFF' if t == 'dark' else '#1A1A1A'
        alt = '#243050' if t == 'dark' else '#F1F5F9'
        empty_title = '#F8FAFC' if t == 'dark' else '#111827'
        empty_subtitle = '#98A2B3' if t == 'dark' else '#667085'
        style = f"""
            EditorCenterPanel {{
                background-color: {bg};
                border: 1px solid {border};
                border-radius: 18px;
            }}
            .editor-header {{
                background-color: {panel};
                color: {text_primary};
                font-size: 16px;
                font-weight: 700;
                padding: 15px 20px;
                border-bottom: 1px solid {border};
            }}
            QStackedWidget {{
                background-color: {bg};
            }}
            QWidget#editorCenterEmptyState {{
                background-color: {bg};
            }}
            QLabel#editorCenterEmptyArt {{
                background-color: transparent;
            }}
            .editor-content {{
                padding: 20px;
            }}
            .question-type-selector {{
                background-color: {panel};
                border: 1px solid {border};
                border-radius: 8px;
                padding: 10px;
                margin-bottom: 20px;
            }}
            QListWidget {{
                background-color: {panel};
                color: {text_primary};
                border: 1px solid {border};
                border-radius: 6px;
                outline: none;
                alternate-background-color: {alt};
            }}
            QListWidget::item {{
                padding: 10px 12px;
                border: none;
            }}
            QListWidget::item:selected {{
                background-color: #10B981;
                color: #FFFFFF;
            }}
            QListWidget::item:hover {{
                background-color: {alt};
                color: {text_primary};
            }}
        """
        try:
            self.setStyleSheet(style + "\n" + _ROW_QSS)
        except Exception:
            pass
        try:
            if hasattr(self, "empty_state_title") and self.empty_state_title:
                self.empty_state_title.setStyleSheet(
                    f"QLabel#editorCenterEmptyTitle{{color:{empty_title};font-size:28px;font-weight:800;background:transparent;}}"
                )
            if hasattr(self, "empty_state_subtitle") and self.empty_state_subtitle:
                self.empty_state_subtitle.setStyleSheet(
                    f"QLabel#editorCenterEmptySubtitle{{color:{empty_subtitle};font-size:14px;font-weight:500;background:transparent;}}"
                )
            if hasattr(self, "empty_state_art") and self.empty_state_art and not getattr(self, "_empty_state_art_loaded", False):
                art_color = '#7F56D9' if t == 'dark' else '#7F56D9'
                self.empty_state_art.setStyleSheet(
                    f"font-size:120px;color:{art_color};background:transparent;"
                )
        except Exception:
            pass
        self._apply_math_theme(t == 'dark')

    def _apply_math_theme(self, dark: bool):
        """Repaint inline formulas so they stay readable on every theme."""
        dark = bool(dark)
        for name in ("question_text", "explanation_text", "fill_blank_answers", "short_answer_answers"):
            widget = getattr(self, name, None)
            setter = getattr(widget, "set_dark", None)
            if callable(setter):
                try:
                    setter(dark)
                except Exception:
                    pass
        try:
            for editor in self.findChildren(MathTextEdit):
                editor.set_dark(dark)
        except Exception:
            pass

    def _minimize_widget(self, w):
        try:
            w.setEnabled(False)
        except Exception:
            pass
        try:
            from PySide6.QtWidgets import QSizePolicy
            w.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
        except Exception:
            pass
        try:
            w.setMinimumSize(0, 0)
            w.setMaximumSize(0, 0)
        except Exception:
            pass
    
    def _restore_widget(self, w):
        try:
            w.setEnabled(True)
        except Exception:
            pass
        try:
            from PySide6.QtWidgets import QSizePolicy
            w.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Preferred)
        except Exception:
            pass
        try:
            w.setMinimumSize(0, 0)
            w.setMaximumSize(16777215, 16777215)
        except Exception:
            pass
    
    def create_question_editor(self):
        """Create question editor widget"""
        widget = QWidget()
        layout = QVBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        
        # Header
        header = QLabel(self._t("editor.center.question_editor_header", "Edit Question"))
        header.setObjectName("editor-header")
        layout.addWidget(header)
        
        # Scroll area for content
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        
        content_widget = QWidget()
        content_layout = QVBoxLayout()
        content_layout.setSpacing(20)
        
        # Question type selector
        type_group = self.create_question_type_selector()
        content_layout.addWidget(type_group)
        
        # Question content
        question_group = self.create_question_content_group()
        content_layout.addWidget(question_group)
        
        # Options/answers section (varies by question type)
        self.options_group = self.create_options_group()
        content_layout.addWidget(self.options_group)
        
        # Question settings
        settings_group = self.create_question_settings_group()
        content_layout.addWidget(settings_group)
        try:
            self._force_hide_question_type_if_millionaire()
        except Exception:
            pass
        
        explanation_group = self.create_explanation_group()
        content_layout.addWidget(explanation_group)
        content_layout.addStretch()
        
        content_widget.setLayout(content_layout)
        scroll.setWidget(content_widget)
        layout.addWidget(scroll)

        action_bar = QFrame()
        try:
            action_bar.setFrameShape(QFrame.NoFrame)
        except Exception:
            pass
        try:
            action_bar.setStyleSheet("QFrame { background: transparent; }")
        except Exception:
            pass
        action_layout = QHBoxLayout(action_bar)
        action_layout.setContentsMargins(20, 10, 20, 10)
        action_layout.addStretch()

        self.duplicate_question_btn = QPushButton(self._icon_text("⧉", "editor.center.duplicate", "Duplicate"))
        self.duplicate_question_btn.setObjectName("action-button warning")
        try:
            self.duplicate_question_btn.setStyleSheet("QPushButton { background-color:#F59E0B; color:#fff; border:none; padding:8px 16px; border-radius:6px; font-weight:bold; } QPushButton:hover { background-color:#D97706; }")
        except Exception:
            pass
        self.duplicate_question_btn.clicked.connect(self.duplicate_current_question)
        action_layout.addWidget(self.duplicate_question_btn)

        self.save_question_btn = QPushButton(self._icon_text("💾", "editor.center.save_question", "Save Question"))
        self.save_question_btn.setObjectName("action-button success")
        self.save_question_btn.clicked.connect(self.save_question)
        action_layout.addWidget(self.save_question_btn)

        self.quick_preview_question_btn = QPushButton(self._icon_text("👁", "editor.center.quick_preview", "Preview Question"))
        self.quick_preview_question_btn.setObjectName("action-button info")
        try:
            self.quick_preview_question_btn.setStyleSheet("QPushButton { background-color:#3B82F6; color:#fff; border:none; padding:8px 16px; border-radius:6px; font-weight:bold; } QPushButton:hover { background-color:#2563EB; }")
        except Exception:
            pass
        self.quick_preview_question_btn.clicked.connect(self.request_quick_preview_current_question)
        action_layout.addWidget(self.quick_preview_question_btn)

        self.delete_question_btn = QPushButton(self._icon_text("🗑", "editor.center.delete", "Delete Question"))
        self.delete_question_btn.setObjectName("action-button danger")
        try:
            self.delete_question_btn.setStyleSheet("QPushButton { background-color:#EF4444; color:#fff; border:none; padding:8px 16px; border-radius:6px; font-weight:bold; } QPushButton:hover { background-color:#DC2626; }")
        except Exception:
            pass
        self.delete_question_btn.clicked.connect(self.delete_current_question)
        action_layout.addWidget(self.delete_question_btn)

        layout.addWidget(action_bar)
        
        widget.setLayout(layout)
        self.stacked_widget.addWidget(widget)
        try:
            self.on_game_type_changed(self.game_type_combo.currentText())
        except Exception:
            pass
        try:
            self._force_hide_question_type_if_millionaire()
        except Exception:
            pass
        try:
            self._force_hide_question_type_if_millionaire()
        except Exception:
            pass

    def request_quick_preview_current_question(self):
        try:
            self.quick_preview_requested.emit()
        except Exception:
            pass
    
    def create_game_config_editor(self):
        """Create game configuration editor widget"""
        widget = QWidget()
        layout = QVBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        
        # Header
        header = QLabel(self._t("editor.center.game_config_header", "Edit Game Configuration"))
        header.setObjectName("editor-header")
        layout.addWidget(header)
        
        # Scroll area for content
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        
        content_widget = QWidget()
        content_layout = QVBoxLayout()
        content_layout.setSpacing(20)
        
        # Game type selection
        game_type_group = QGroupBox(self._t("editor.center.game_type_group", "Game Type"))
        game_type_layout = QVBoxLayout()
        
        self.game_type_combo = FlatDropdown()
        self.game_type_combo.addItems([
            self._t("editor.left.game_type_quiz", "Quiz Classic"),
            self._t("editor.left.game_type_fishing", "Fishing Game"),
            self._t("editor.left.game_type_millionaire", "Who Wants to Be a Millionaire"),
        ])
        self.game_type_combo.currentTextChanged.connect(self.on_game_type_changed)
        game_type_layout.addWidget(self.game_type_combo)
        
        game_type_group.setLayout(game_type_layout)
        content_layout.addWidget(game_type_group)
        
        # General settings
        general_group = QGroupBox(self._t("editor.center.general_settings_group", "General Settings"))
        general_layout = QVBoxLayout()
        general_layout.setSpacing(15)
        
        # Time limit
        time_layout = QHBoxLayout()
        time_layout.addWidget(QLabel(self._t("editor.center.default_question_time", "Default time per question:")))
        self.time_limit_spin = QSpinBox()
        self.time_limit_spin.setRange(0, 300)
        self.time_limit_spin.setSuffix(self._t("editor.center.seconds_suffix", " sec"))
        self.time_limit_spin.setValue(30)
        time_layout.addWidget(self.time_limit_spin)
        time_layout.addStretch()
        general_layout.addLayout(time_layout)
        
        # Points controls
        points_layout = QVBoxLayout()
        # Auto distribute toggle
        auto_row = QHBoxLayout()
        self.auto_points_check = QCheckBox(self._t("editor.center.auto_points", "Auto-distribute points"))
        self.auto_points_check.setChecked(True)
        auto_row.addWidget(self.auto_points_check)
        auto_row.addStretch()
        points_layout.addLayout(auto_row)
        # Total points
        total_row = QHBoxLayout()
        total_row.addWidget(QLabel(self._t("editor.center.default_points_total", "Total points (quiz and fishing):")))
        self.total_points_spin = QSpinBox()
        self.total_points_spin.setRange(1, 100)
        self.total_points_spin.setValue(100)
        total_row.addWidget(self.total_points_spin)
        total_row.addStretch()
        points_layout.addLayout(total_row)
        # Manual points per question (used khi tắt tự động)
        per_row = QHBoxLayout()
        per_row.addWidget(QLabel(self._t("editor.center.manual_points_per_question", "Points per question (when auto is off):")))
        self.points_spin = QSpinBox()
        self.points_spin.setRange(1, 100)
        self.points_spin.setValue(10)
        per_row.addWidget(self.points_spin)
        per_row.addStretch()
        points_layout.addLayout(per_row)
        general_layout.addLayout(points_layout)
        
        # Tie auto-points to control availability and distribution
        try:
            self.auto_points_check.toggled.connect(self.on_auto_points_toggled)
            self.total_points_spin.valueChanged.connect(self.on_total_points_changed)
        except Exception:
            pass
        try:
            # Moved primary toggle to the left settings tab; keep this one hidden for compatibility.
            self.auto_points_check.setVisible(False)
        except Exception:
            pass
        
        # Show correct answer
        self.show_correct_check = QCheckBox(self._t("editor.center.show_correct_answer", "Show correct answer after each question"))
        self.show_correct_check.setChecked(True)
        self.show_correct_check.toggled.connect(self.save_game_config)
        general_layout.addWidget(self.show_correct_check)
        
        # Randomize questions
        self.randomize_check = QCheckBox(self._t("editor.left.randomize_questions", "Shuffle question order"))
        self.randomize_check.setChecked(True)
        self.randomize_check.toggled.connect(self.save_game_config)
        general_layout.addWidget(self.randomize_check)
        
        general_group.setLayout(general_layout)
        content_layout.addWidget(general_group)
        
        # Quiz-specific settings
        self.quiz_settings_group = QGroupBox(self._t("editor.center.quiz_settings_group", "Quiz Settings"))
        quiz_layout = QVBoxLayout()
        quiz_layout.setSpacing(15)
        
        # Number of options
        options_layout = QHBoxLayout()
        options_layout.addWidget(QLabel(self._t("editor.center.options_per_question", "Options per question:")))
        self.num_options_spin = QSpinBox()
        self.num_options_spin.setRange(2, 6)
        self.num_options_spin.setValue(4)
        options_layout.addWidget(self.num_options_spin)
        options_layout.addStretch()
        quiz_layout.addLayout(options_layout)
        
        # Allow multiple answers
        self.multiple_answers_check = QCheckBox(self._t("editor.center.allow_multiple_answers", "Allow multiple answers"))
        quiz_layout.addWidget(self.multiple_answers_check)
        
        # Show progress bar
        self.show_progress_check = QCheckBox(self._t("editor.center.show_progress", "Show progress bar"))
        self.show_progress_check.setChecked(True)
        quiz_layout.addWidget(self.show_progress_check)
        
        self.quiz_settings_group.setLayout(quiz_layout)
        content_layout.addWidget(self.quiz_settings_group)
        
        # Fishing game settings
        self.fishing_settings_group = QGroupBox(self._t("fishing.settings_title", "Fishing Settings"))
        fishing_layout = QVBoxLayout()
        fishing_layout.setSpacing(15)
        
        # Fish speed
        speed_layout = QHBoxLayout()
        speed_layout.addWidget(QLabel(self._t("editor.center.fish_swim_speed", "Fish swim speed:")))
        self.fish_speed_spin = QSpinBox()
        self.fish_speed_spin.setRange(1, 10)
        self.fish_speed_spin.setValue(5)
        speed_layout.addWidget(self.fish_speed_spin)
        speed_layout.addStretch()
        fishing_layout.addLayout(speed_layout)
        
        # Number of fish
        count_layout = QHBoxLayout()
        count_layout.addWidget(QLabel(self._t("fishing.count", "Fish count:")))
        self.fish_count_spin = QSpinBox()
        self.fish_count_spin.setRange(5, 20)
        self.fish_count_spin.setValue(10)
        count_layout.addWidget(self.fish_count_spin)
        count_layout.addStretch()
        fishing_layout.addLayout(count_layout)
        
        # Fish size
        size_layout = QHBoxLayout()
        size_layout.addWidget(QLabel(self._t("editor.center.fish_size", "Fish size:")))
        self.fish_size_combo = FlatDropdown()
        self.fish_size_combo.addItems([
            self._t("editor.center.fish_size_small", "Small"),
            self._t("editor.center.fish_size_medium", "Medium"),
            self._t("editor.center.fish_size_large", "Large"),
        ])
        try:
            self.fish_size_combo.setCurrentIndex(1)
        except Exception:
            pass
        size_layout.addWidget(self.fish_size_combo)
        size_layout.addStretch()
        fishing_layout.addLayout(size_layout)

        # Cute effects toggle
        self.cute_effects_check = QCheckBox(self._t("editor.center.cute_effects", "Cute effects (hearts/sparkles)"))
        self.cute_effects_check.setChecked(False)
        fishing_layout.addWidget(self.cute_effects_check)
        
        self.fishing_settings_group.setLayout(fishing_layout)
        content_layout.addWidget(self.fishing_settings_group)
        
        # Action buttons
        button_layout = QHBoxLayout()
        button_layout.addStretch()
        
        self.preview_config_btn = QPushButton(self._icon_text("👁️", "editor.center.preview_config", "Preview"))
        self.preview_config_btn.setObjectName("action-button secondary")
        self.preview_config_btn.clicked.connect(self.preview_game_config)
        button_layout.addWidget(self.preview_config_btn)
        
        self.save_config_btn = QPushButton(self._icon_text("💾", "editor.center.save_config", "Save Configuration"))
        self.save_config_btn.setObjectName("action-button success")
        self.save_config_btn.clicked.connect(self.save_game_config)
        button_layout.addWidget(self.save_config_btn)
        
        content_layout.addLayout(button_layout)
        content_layout.addStretch()
        
        content_widget.setLayout(content_layout)
        scroll.setWidget(content_widget)
        layout.addWidget(scroll)
        try:
            self.on_game_type_changed(self.game_type_combo.currentText())
        except Exception:
            pass
        
        widget.setLayout(layout)
        self.stacked_widget.addWidget(widget)
        
        # Initially hide fishing settings
        self.fishing_settings_group.setVisible(False)
    
    def create_question_type_selector(self):
        """Create question type selector"""
        group = QGroupBox(self._t("editor.center.question_type_label", "Question Type"))
        layout = QHBoxLayout()
        layout.setSpacing(10)
        
        self.question_type_group = QButtonGroup()
        self._question_type_buttons = {}
        question_types = [
            ("multiple_choice", self._t("editor.type.multiple_choice", "Multiple Choice")),
            ("true_false", self._t("editor.type.true_false", "True/False")),
            ("fill_blank", self._t("editor.type.fill_blank", "Fill in the Blank")),
            ("matching", self._t("editor.type.matching", "Matching")),
            ("short_answer", self._t("editor.type.short_answer", "Short Answer")),
        ]
        
        for type_id, type_name in question_types:
            btn = QRadioButton(type_name)
            btn.setChecked(type_id == "multiple_choice")
            self.question_type_group.addButton(btn)
            self.question_type_group.setId(btn, len(self.question_type_group.buttons()) - 1)
            layout.addWidget(btn)
            self._question_type_buttons[type_id] = btn
        
        self.question_type_group.buttonClicked.connect(self.on_question_type_changed)
        
        group.setLayout(layout)
        # keep reference to toggle visibility when game type is Millionaire
        self.question_type_group_box = group
        try:
            self._force_hide_question_type_if_millionaire()
        except Exception:
            pass
        return group
    
    def on_auto_points_toggled(self, checked: bool):
        try:
            if hasattr(self, "question_auto_points_check"):
                blocker = QSignalBlocker(self.question_auto_points_check)
                self.question_auto_points_check.setChecked(bool(checked))
                del blocker
        except Exception:
            pass
        try:
            # Disable manual per-question (global default) when auto is on
            if hasattr(self, 'points_spin'):
                self.points_spin.setEnabled(not checked)
            if hasattr(self, 'question_points_spin'):
                self.question_points_spin.setEnabled(not checked)
            # Always allow total points editing
            if hasattr(self, 'total_points_spin'):
                self.total_points_spin.setEnabled(True)
        except Exception:
            pass
        try:
            self._is_adjusting_points = True
            self._distribute_points_across_questions()
            current_question = self._get_current_project_question()
            shared_value = self._auto_points_value()
            if hasattr(self, "points_spin"):
                self.points_spin.setValue(shared_value)
            if hasattr(self, 'question_points_spin'):
                if isinstance(current_question, dict):
                    self.question_points_spin.setValue(int(current_question.get("points", shared_value)))
                else:
                    self.question_points_spin.setValue(shared_value)
        except Exception:
            pass
        finally:
            try:
                self._is_adjusting_points = False
            except Exception:
                pass
    
    def on_total_points_changed(self, _v: int):
        try:
            if hasattr(self, "points_spin"):
                self.points_spin.setValue(self._auto_points_value())
            if hasattr(self, 'auto_points_check') and self.auto_points_check.isChecked():
                try:
                    self._is_adjusting_points = True
                    self._distribute_points_across_questions()
                    current_question = self._get_current_project_question()
                    if hasattr(self, 'question_points_spin'):
                        if isinstance(current_question, dict):
                            self.question_points_spin.setValue(int(current_question.get("points", self._auto_points_value())))
                        else:
                            self.question_points_spin.setValue(self._auto_points_value())
                finally:
                    self._is_adjusting_points = False
        except Exception:
            pass
    
    def _auto_points_value(self) -> int:
        try:
            total = int(self.total_points_spin.value())
            n = len((self.current_project or {}).get('questions') or []) or 1
            return max(1, total // max(1, n))
        except Exception:
            return 1

    def _get_project_questions(self) -> list:
        try:
            qs = (self.current_project or {}).get("questions") or []
            return qs if isinstance(qs, list) else []
        except Exception:
            return []

    def _get_current_project_question(self):
        qs = self._get_project_questions()
        try:
            idx = int(getattr(self, "current_index", -1))
        except Exception:
            idx = -1
        if 0 <= idx < len(qs) and isinstance(qs[idx], dict):
            self.current_question = qs[idx]
            return qs[idx]
        try:
            current = self.current_question if isinstance(self.current_question, dict) else None
            cid = current.get("id") if current else None
        except Exception:
            cid = None
        if cid is not None:
            for q in qs:
                if isinstance(q, dict) and q.get("id") == cid:
                    self.current_question = q
                    return q
        if isinstance(self.current_question, dict):
            return self.current_question
        return None
    
    def _distribute_points_across_questions(self):
        try:
            if not self.current_project:
                return
            qs = self.current_project.get('questions') or []
            if not qs:
                return
            total = int(self.total_points_spin.value()) if hasattr(self, "total_points_spin") else 100
            n = len(qs) or 1
            base = max(1, total // n)
            rem = max(0, total - (base * n))
            for i, q in enumerate(qs):
                try:
                    v = base + (1 if i < rem else 0)
                    q["points"] = int(v)
                except Exception:
                    pass
        except Exception:
            pass
    
    def _make_math_toolbar_row(self, editor):
        """Small container holding a math/chemistry insertion dropdown for a text editor."""
        row = QWidget()
        row_layout = QHBoxLayout(row)
        row_layout.setContentsMargins(0, 0, 0, 0)
        row_layout.setSpacing(4)
        toolbar = MathToolbar(row)
        toolbar.structure_requested.connect(
            lambda kind, ed=editor: self._insert_inline_formula(ed, kind)
        )
        toolbar.insert_requested.connect(lambda text, ed=editor: self._insert_math_text(ed, text))
        row_layout.addWidget(toolbar)
        row_layout.addStretch(1)
        return row

    def _insert_inline_formula(self, editor, kind=""):
        """Insert an equation right at the caret and edit it in place."""
        if editor is None:
            return
        try:
            editor.setFocus()
            if hasattr(editor, "insert_formula"):
                editor.insert_formula("", kind=str(kind or ""))
            else:
                cursor = editor.textCursor()
                cursor.insertText("\\frac{}{}" if kind == "frac" else "")
                editor.setTextCursor(cursor)
        except Exception:
            pass

    def _open_formula_dialog_for(self, editor):
        """Open the big formula builder for ``editor`` (optional path)."""
        if editor is None:
            return
        try:
            from eduplay.ui.widgets.math_formula_dialog import MathFormulaDialog

            cursor = editor.textCursor()
            initial = cursor.selectedText().replace("\u2029", "\n")
            formula = MathFormulaDialog.get_formula(self, initial)
            if formula:
                self._insert_math_text(editor, formula)
        except Exception:
            pass

    def _insert_math_text(self, editor, text):
        if not text or editor is None:
            return
        try:
            editor.setFocus()
            if hasattr(editor, "insert_math"):
                editor.insert_math(str(text))
            else:
                cursor = editor.textCursor()
                cursor.insertText(str(text))
                editor.setTextCursor(cursor)
        except Exception:
            pass

    def create_question_content_group(self):
        """Create question content group"""
        group = QGroupBox(self._t("editor.center.question_content_group", "Question Content"))
        layout = QVBoxLayout()
        layout.setSpacing(15)
        
        # Question text
        layout.addWidget(QLabel(self._t("editor.center.question_label", "Question:")))
        self.question_text = MathTextEdit(min_height=120, max_height=560, auto_height=True)
        self._question_placeholder_default = self._t("editor.center.question_placeholder", "Enter your question here...")
        if not self._question_placeholder_default or self._question_placeholder_default == "editor.center.question_placeholder":
            self._question_placeholder_default = "Enter your question here..."
        self._question_placeholder_fill_blank = self._t(
            "editor.center.question_placeholder_fill_blank",
            "Enter your question here... Use ___ where students should fill in the blank."
        )
        if (
            not self._question_placeholder_fill_blank
            or self._question_placeholder_fill_blank == "editor.center.question_placeholder_fill_blank"
        ):
            self._question_placeholder_fill_blank = "Enter your question here... Use ___ where students should fill in the blank."
        self.question_text.setPlaceholderText(self._question_placeholder_default)
        # Let height be responsive instead of fixed small maximum
        self.question_text.setMinimumHeight(120)
        self.question_text.setLineWrapMode(QTextEdit.WidgetWidth)
        try:
            self.question_text.setWordWrapMode(QTextOption.WrapAtWordBoundaryOrAnywhere)
        except Exception:
            pass
        try:
            self.question_text.setTabChangesFocus(False)
        except Exception:
            pass
        try:
            self.question_text.setAcceptRichText(False)
        except Exception:
            pass
        self.question_text.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Minimum)
        self.question_text.textChanged.connect(self.on_content_changed)
        layout.addWidget(self._make_math_toolbar_row(self.question_text))
        layout.addWidget(self.question_text)
        fill_blank_hint_text = self._t(
            "editor.center.fill_blank_hint",
            "Luu y: voi cau hoi dien vao cho trong, hay dung ___ (3 dau _) de app nhan dien dung vi tri can dien."
        )
        if not fill_blank_hint_text or fill_blank_hint_text == "editor.center.fill_blank_hint":
            fill_blank_hint_text = "Luu y: voi cau hoi dien vao cho trong, hay dung ___ (3 dau _) de app nhan dien dung vi tri can dien."
        self.fill_blank_question_hint = QLabel(fill_blank_hint_text)
        self.fill_blank_question_hint.setWordWrap(True)
        self.fill_blank_question_hint.setVisible(False)
        try:
            self.fill_blank_question_hint.setStyleSheet("QLabel { color: #667085; font-size: 12px; }")
        except Exception:
            pass
        layout.addWidget(self.fill_blank_question_hint)

        # Question images (multi-image support)
        layout.addWidget(QLabel(self._t("editor.center.images_label", "Hình ảnh câu hỏi (hỗ trợ nhiều ảnh):")))
        
        self.current_images = []
        
        # Gallery scroll area for thumbnails
        self.images_scroll = QScrollArea()
        self.images_scroll.setWidgetResizable(True)
        self.images_scroll.setFixedHeight(85)
        self.images_scroll.setStyleSheet("QScrollArea { border: 1px dashed #cbd5e1; border-radius: 8px; background: #f8fafc; }")
        
        self.images_gallery_container = QWidget()
        self.images_gallery_layout = QHBoxLayout()
        self.images_gallery_layout.setContentsMargins(6, 4, 6, 4)
        self.images_gallery_layout.setSpacing(8)
        self.images_gallery_layout.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        self.images_gallery_container.setLayout(self.images_gallery_layout)
        self.images_scroll.setWidget(self.images_gallery_container)
        layout.addWidget(self.images_scroll)
        
        # Actions row
        image_layout = QHBoxLayout()
        self.question_image_path = QLineEdit()
        self.question_image_path.setPlaceholderText(self._t("editor.center.image_path_placeholder", "Đường dẫn file, URL hoặc mã Base64..."))
        self.question_image_path.textChanged.connect(self._on_image_path_text_changed)
        self.question_image_path.returnPressed.connect(self._add_image_from_input)
        image_layout.addWidget(self.question_image_path, 3)
        
        self.add_image_url_btn = QPushButton(self._t("editor.center.add_image_url", "+ Thêm từ URL/Đường dẫn"))
        self.add_image_url_btn.clicked.connect(self._add_image_from_input)
        image_layout.addWidget(self.add_image_url_btn)
        
        self.browse_image_btn = QPushButton(self._t("editor.center.choose_images", "📁 Chọn nhiều ảnh từ máy..."))
        self.browse_image_btn.setObjectName("action-button secondary")
        self.browse_image_btn.clicked.connect(self.browse_image)
        image_layout.addWidget(self.browse_image_btn)
        
        self.clear_images_btn = QPushButton(self._t("editor.center.clear_images", "Xóa hết"))
        self.clear_images_btn.clicked.connect(self.clear_images)
        image_layout.addWidget(self.clear_images_btn)
        
        layout.addLayout(image_layout)
        self._render_images_gallery()
        
        
        
        group.setLayout(layout)
        return group

    def create_explanation_group(self):
        """Create explanation editor group and keep it at the bottom"""
        group = QGroupBox(self._t("editor.center.explanation", "Explanation (optional):"))
        layout = QVBoxLayout()
        self.explanation_text = MathTextEdit(min_height=100, max_height=420, auto_height=True)
        self.explanation_text.setPlaceholderText(self._t("editor.center.explanation_placeholder", "Provide explanation or feedback for this question..."))
        self.explanation_text.setMinimumHeight(100)
        self.explanation_text.setLineWrapMode(QTextEdit.WidgetWidth)
        try:
            self.explanation_text.setWordWrapMode(QTextOption.WrapAtWordBoundaryOrAnywhere)
        except Exception:
            pass
        try:
            self.explanation_text.setTabChangesFocus(False)
        except Exception:
            pass
        try:
            self.explanation_text.setAcceptRichText(False)
        except Exception:
            pass
        self.explanation_text.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Minimum)
        self.explanation_text.textChanged.connect(self.on_content_changed)
        layout.addWidget(self._make_math_toolbar_row(self.explanation_text))
        layout.addWidget(self.explanation_text)
        group.setLayout(layout)
        return group
    
    def create_options_group(self):
        """Create options/answers group (content varies by question type)"""
        group = QGroupBox(self._t("editor.center.answers_group", "Answers"))
        self.options_layout = QVBoxLayout()
        self.options_layout.setSpacing(10)
        
        # Create stacked widget for different option types
        self.options_stacked = QStackedWidget()
        
        # Multiple choice options
        self.create_multiple_choice_options()
        
        # True/False options
        self.create_true_false_options()
        
        # Fill blank options
        self.create_fill_blank_options()
        
        # Matching options
        self.create_matching_options()
        
        # Short answer options
        self.create_short_answer_options()
        
        self.options_layout.addWidget(self.options_stacked)
        self.options_stacked.setMinimumHeight(230)
        
        # Add option button (for types that support it)
        btn_row = QHBoxLayout()
        self.add_option_btn = QPushButton(f"+ {self._t('editor.center.add_option_btn', 'Add Option')}")
        self.add_option_btn.setObjectName("action-button secondary")
        self.add_option_btn.clicked.connect(self.add_option)
        btn_row.addWidget(self.add_option_btn)
        self.bulk_options_btn = QPushButton(self._t("editor.center.bulk_options", "Bulk Edit"))
        self.bulk_options_btn.setObjectName("action-button")
        self.bulk_options_btn.clicked.connect(self.open_options_editor)
        btn_row.addWidget(self.bulk_options_btn)
        btn_row.addStretch()
        self.options_layout.addLayout(btn_row)
        
        group.setLayout(self.options_layout)
        return group
    
    def create_multiple_choice_options(self):
        """Create multiple choice options widget"""
        widget = QWidget()
        layout = QVBoxLayout()
        layout.setSpacing(10)
        
        self.options_list = QListWidget()
        self.options_list.setAlternatingRowColors(True)
        self.options_list.setSpacing(6)
        self.options_list.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.options_list.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.options_list.setStyleSheet(
            "QListWidget::item { padding: 0px; margin: 0px; border: none; background: transparent; }"
            "QListWidget::item:selected { background: transparent; color: inherit; }"
            "QListWidget::item:hover { background: transparent; }"
            "QScrollBar:vertical { background: transparent; width: 10px; margin: 2px 1px 2px 0; }"
            "QScrollBar::handle:vertical { background: #B6C2D4; min-height: 30px; border-radius: 5px; }"
            "QScrollBar::handle:vertical:hover { background: #8DA0BA; }"
            "QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0px; }"
            "QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { background: transparent; }"
            + _ROW_QSS
        )
        try:
            self.options_list.setWordWrap(True)
        except Exception:
            pass
        self.options_list.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Minimum)
        self.options_list.itemDoubleClicked.connect(self.edit_option)
        try:
            self.options_list.itemClicked.connect(self.toggle_correct_option)
        except Exception:
            pass
        layout.addWidget(self.options_list)
        
        # Add some default options
        for i in range(4):
            self.add_multiple_choice_option(f"{self._t('import.default.option', 'Option')} {i + 1}", i == 0)
        self._update_compact_list_height(self.options_list, min_rows=4, max_rows=4)
        
        widget.setLayout(layout)
        self.options_stacked.addWidget(widget)
    
    def create_true_false_options(self):
        """Create true/false options widget - đẹp, hiện đại, card style"""
        widget = QWidget()
        layout = QVBoxLayout()
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(14)
        
        # Tiêu đề nhỏ
        hint = QLabel(self._t("editor.center.true_false_hint", "Chọn đáp án đúng:"))
        try:
            hint.setStyleSheet("QLabel { color: #475467; font-size: 13px; font-weight: 600; background: transparent; }")
        except Exception:
            pass
        
        cards = QHBoxLayout()
        cards.setSpacing(14)
        
        self.true_false_group = QButtonGroup()
        self.true_false_group.setExclusive(True)
        
        # Style theo theme
        try:
            theme = SettingsManager().get_theme() or 'light'
        except Exception:
            theme = 'light'
        is_dark = str(theme).lower() == 'dark'
        bg = '#141A28' if is_dark else '#FFFFFF'
        fg = '#E5E7EB' if is_dark else '#1F2937'
        border = '#3A3A40' if is_dark else '#E5E7EB'
        hover_true_bg = '#1A2E1A' if is_dark else '#F0FDF4'
        checked_true_bg = '#14332A' if is_dark else '#ECFDF3'
        checked_true_fg = '#6EE7B7' if is_dark else '#065F46'
        hover_false_bg = '#2E1A1A' if is_dark else '#FEF2F2'
        checked_false_bg = '#331414' if is_dark else '#FEF2F2'
        checked_false_fg = '#FCA5A5' if is_dark else '#991B1B'
        card_style_true = f"""
            QRadioButton {{
                background-color: {bg};
                border: 2px solid {border};
                border-radius: 14px;
                padding: 18px 16px;
                font-size: 15px;
                font-weight: 700;
                color: {fg};
                text-align: left;
            }}
            QRadioButton::indicator {{ width: 0px; height: 0px; }}
            QRadioButton:hover {{ border-color: #10B981; background-color: {hover_true_bg}; }}
            QRadioButton:checked {{ border-color: #10B981; background-color: {checked_true_bg}; color: {checked_true_fg}; }}
        """
        card_style_false = f"""
            QRadioButton {{
                background-color: {bg};
                border: 2px solid {border};
                border-radius: 14px;
                padding: 18px 16px;
                font-size: 15px;
                font-weight: 700;
                color: {fg};
                text-align: left;
            }}
            QRadioButton::indicator {{ width: 0px; height: 0px; }}
            QRadioButton:hover {{ border-color: #EF4444; background-color: {hover_false_bg}; }}
            QRadioButton:checked {{ border-color: #EF4444; background-color: {checked_false_bg}; color: {checked_false_fg}; }}
        """
        
        true_text = self._t("editor.center.true", "Đúng")
        false_text = self._t("editor.center.false", "Sai")
        # Thêm icon cho sinh động
        true_radio = QRadioButton(f"  ✓   {true_text}")
        false_radio = QRadioButton(f"  ✗   {false_text}")
        true_radio.setObjectName("trueCard")
        false_radio.setObjectName("falseCard")
        true_radio.setStyleSheet(card_style_true)
        false_radio.setStyleSheet(card_style_false)
        true_radio.setCursor(Qt.PointingHandCursor)
        false_radio.setCursor(Qt.PointingHandCursor)
        # Đặt tooltip
        try:
            true_radio.setToolTip(true_text)
            false_radio.setToolTip(false_text)
        except Exception:
            pass
        # Chọn mặc định Sai như cũ (giữ hành vi)
        false_radio.setChecked(True)
        
        # Đặt chiều cao tối thiểu để card to đẹp, dễ bấm
        for rb in (true_radio, false_radio):
            try:
                rb.setMinimumHeight(64)
                rb.setMinimumWidth(140)
                rb.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
            except Exception:
                pass
        
        self.true_false_group.addButton(true_radio)
        self.true_false_group.setId(true_radio, 1)
        self.true_false_group.addButton(false_radio)
        self.true_false_group.setId(false_radio, 0)
        
        cards.addWidget(true_radio, 1)
        cards.addWidget(false_radio, 1)

        # --- Single true/false statement (legacy) ---
        self.tf_simple_box = QWidget()
        simple_layout = QVBoxLayout(self.tf_simple_box)
        simple_layout.setContentsMargins(0, 0, 0, 0)
        simple_layout.setSpacing(14)
        simple_layout.addWidget(hint)
        simple_layout.addLayout(cards)
        note = QLabel(self._t("editor.center.true_false_note", "Mẹo: Chọn Đúng/Sai cho câu hỏi."))
        try:
            note.setStyleSheet("QLabel { color: #98A2B3; font-size: 12px; background: transparent; }")
            note.setWordWrap(True)
        except Exception:
            pass
        simple_layout.addWidget(note)
        # Chuyển sang chế độ nhiều ý (a, b, c, d...) cho 1 câu Đúng/Sai
        self.tf_use_grouped_btn = QPushButton(self._t("editor.center.tf_use_grouped", "Nhiều ý cho 1 câu (a, b, c, d…)"))
        self.tf_use_grouped_btn.setObjectName("action-button secondary")
        try:
            self.tf_use_grouped_btn.setToolTip(self._t("editor.center.tf_use_grouped_tip", "Đếm điểm theo ý: mỗi ý chọn Đúng/Sai riêng, giống đề thi đúng/sai nhiều ý."))
        except Exception:
            pass
        self.tf_use_grouped_btn.clicked.connect(self._use_tf_grouped)
        simple_layout.addWidget(self.tf_use_grouped_btn)
        layout.addWidget(self.tf_simple_box)

        # --- Grouped true/false (several a) b) c) d) statements) ---
        self.tf_group_box = QWidget()
        group_layout = QVBoxLayout(self.tf_group_box)
        group_layout.setContentsMargins(0, 0, 0, 0)
        group_layout.setSpacing(8)
        group_hint = QLabel(self._t("editor.center.tf_group_hint", "Mỗi ý chọn Đúng/Sai:"))
        try:
            group_hint.setStyleSheet("QLabel { color: #475467; font-size: 13px; font-weight: 600; background: transparent; }")
        except Exception:
            pass
        group_layout.addWidget(group_hint)
        self.tf_group_scroll = QScrollArea()
        self.tf_group_scroll.setWidgetResizable(True)
        self.tf_group_scroll.setMinimumHeight(170)
        try:
            self.tf_group_scroll.setStyleSheet("QScrollArea { border: none; background: transparent; }")
        except Exception:
            pass
        self.tf_group_host = QWidget()
        self.tf_group_layout = QVBoxLayout(self.tf_group_host)
        self.tf_group_layout.setContentsMargins(0, 0, 0, 0)
        self.tf_group_layout.setSpacing(6)
        self.tf_group_scroll.setWidget(self.tf_group_host)
        group_layout.addWidget(self.tf_group_scroll)
        group_btns = QHBoxLayout()
        group_btns.setSpacing(6)
        self.tf_add_statement_btn = QPushButton(self._t("editor.center.tf_add_statement", "+ Thêm ý"))
        self.tf_add_statement_btn.setObjectName("action-button secondary")
        self.tf_add_statement_btn.clicked.connect(lambda: self._add_tf_statement_row())
        group_btns.addWidget(self.tf_add_statement_btn)
        self.tf_use_simple_btn = QPushButton(self._t("editor.center.tf_use_simple", "Về 1 câu Đúng/Sai"))
        self.tf_use_simple_btn.setObjectName("action-button secondary")
        try:
            self.tf_use_simple_btn.setToolTip(self._t("editor.center.tf_use_simple_tip", "Đúng/Sai cho toàn bộ câu hỏi (không chia ý)."))
        except Exception:
            pass
        self.tf_use_simple_btn.clicked.connect(self._use_tf_simple)
        group_btns.addWidget(self.tf_use_simple_btn)
        group_layout.addLayout(group_btns)
        self.tf_group_box.setVisible(False)
        layout.addWidget(self.tf_group_box)

        self._tf_rows = []
        self._tf_grouped = False

        layout.addStretch()
        
        widget.setLayout(layout)
        self.options_stacked.addWidget(widget)

    # ------------------------------------------------------ grouped true/false
    def _add_tf_statement_row(self, text="", correct=True):
        try:
            row = QWidget()
            h = QHBoxLayout(row)
            h.setContentsMargins(0, 0, 0, 0)
            h.setSpacing(6)
            ed = MathTextEdit(max_height=64)
            try:
                ed.set_text(str(text or ""))
            except Exception:
                pass
            combo = QComboBox()
            combo.addItem(self._t("editor.center.true", "Đúng"), True)
            combo.addItem(self._t("editor.center.false", "Sai"), False)
            combo.setCurrentIndex(0 if correct else 1)
            combo.setFixedWidth(96)
            rm = QPushButton("✕")
            rm.setFixedWidth(30)
            rm.setToolTip(self._t("editor.center.tf_remove_statement", "Xóa ý này"))
            h.addWidget(ed, 1)
            h.addWidget(combo)
            h.addWidget(rm)
            self.tf_group_layout.addWidget(row)
            self._tf_rows.append((row, ed, combo))
            rm.clicked.connect(lambda _=False, r=row: self._remove_tf_statement_row(r))
        except Exception:
            pass

    def _remove_tf_statement_row(self, row):
        try:
            for i, (r, _ed, _combo) in enumerate(self._tf_rows):
                if r is row:
                    self._tf_rows.pop(i)
                    break
            self.tf_group_layout.removeWidget(row)
            row.setParent(None)
            row.deleteLater()
        except Exception:
            pass

    def _clear_tf_statements(self):
        try:
            while self.tf_group_layout.count():
                item = self.tf_group_layout.takeAt(0)
                w = item.widget()
                if w is not None:
                    w.setParent(None)
                    w.deleteLater()
        except Exception:
            pass
        self._tf_rows = []

    def _set_tf_statements(self, statements):
        self._clear_tf_statements()
        for s in (statements or []):
            if isinstance(s, dict):
                self._add_tf_statement_row(str(s.get("text") or ""), bool(s.get("correct")))
        if not self._tf_rows:
            self._add_tf_statement_row("", True)
        self._tf_grouped = True
        try:
            self.tf_group_box.setVisible(True)
            self.tf_simple_box.setVisible(False)
        except Exception:
            pass

    def _use_tf_simple(self):
        self._tf_grouped = False
        try:
            self.tf_group_box.setVisible(False)
            self.tf_simple_box.setVisible(True)
        except Exception:
            pass

    def _use_tf_grouped(self):
        """Chuyển câu Đúng/Sai hiện tại sang chế độ nhiều ý (a, b, c, d…)."""
        try:
            if not getattr(self, "_tf_rows", []):
                # Gốc ban đầu: dùng nội dung câu hỏi làm ý a)
                try:
                    base = self.question_text.toPlainText().strip()
                except Exception:
                    base = ""
                self._add_tf_statement_row(str(base or ""), True)
            self._tf_grouped = True
            self.tf_group_box.setVisible(True)
            self.tf_simple_box.setVisible(False)
        except Exception:
            pass

    def _collect_tf_statements(self):
        out = []
        for _row, ed, combo in getattr(self, "_tf_rows", []):
            try:
                text = ed.latex_text().strip() if hasattr(ed, "latex_text") else ed.toPlainText().strip()
            except Exception:
                text = ""
            try:
                correct = bool(combo.currentData())
            except Exception:
                correct = combo.currentIndex() == 0
            if text:
                out.append({"text": text, "correct": correct})
        return out
    
    def create_fill_blank_options(self):
        """Create fill-in-the-blank options widget"""
        widget = QWidget()
        layout = QVBoxLayout()
        layout.setSpacing(10)
        
        layout.addWidget(QLabel(self._t("editor.center.correct_answers_multiline", "Accepted answers (one per line):")))
        self.fill_blank_answers = MathTextEdit(max_height=100)
        self.fill_blank_answers.setPlaceholderText(self._t("editor.center.answers_placeholder_multiline", "answer 1\nanswer 2\nanswer 3"))
        layout.addWidget(self._make_math_toolbar_row(self.fill_blank_answers))
        layout.addWidget(self.fill_blank_answers)
        
        # Case sensitivity
        self.case_sensitive_check = QCheckBox(self._t("editor.center.case_sensitive", "Case Sensitive"))
        layout.addWidget(self.case_sensitive_check)
        
        layout.addStretch()
        
        widget.setLayout(layout)
        self.options_stacked.addWidget(widget)

        # Configure editor behavior for Tab key
        try:
            self.fill_blank_answers.setTabChangesFocus(False)
        except Exception:
            pass
        try:
            self.fill_blank_answers.setAcceptRichText(False)
        except Exception:
            pass
    
    def create_matching_options(self):
        """Create matching options widget"""
        widget = QWidget()
        layout = QVBoxLayout()
        layout.setSpacing(10)
        
        header = QFrame()
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(12, 0, 12, 0)
        header_layout.setSpacing(8)
        left_label = QLabel(self._t("editor.center.left_column", "Left"))
        right_label = QLabel(self._t("editor.center.right_column", "Right"))
        try:
            left_label.setStyleSheet("QLabel { font-weight: 700; color: #475467; }")
            right_label.setStyleSheet("QLabel { font-weight: 700; color: #475467; }")
        except Exception:
            pass
        header_layout.addWidget(left_label, 1)
        header_layout.addWidget(right_label, 1)
        header_layout.addSpacing(28)
        layout.addWidget(header)
        
        self.matching_pairs_list = QListWidget()
        self.matching_pairs_list.setAlternatingRowColors(True)
        self.matching_pairs_list.setSpacing(6)
        self.matching_pairs_list.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.matching_pairs_list.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.matching_pairs_list.setStyleSheet(
            "QListWidget::item { padding: 0px; margin: 0px; border: none; background: transparent; }"
            "QListWidget::item:selected { background: transparent; color: inherit; }"
            "QListWidget::item:hover { background: transparent; }"
            "QScrollBar:vertical { background: transparent; width: 10px; margin: 2px 1px 2px 0; }"
            "QScrollBar::handle:vertical { background: #B6C2D4; min-height: 30px; border-radius: 5px; }"
            "QScrollBar::handle:vertical:hover { background: #8DA0BA; }"
            "QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0px; }"
            "QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { background: transparent; }"
            + _ROW_QSS
        )
        layout.addWidget(self.matching_pairs_list)
        
        # Add some default pairs
        for i in range(3):
            self.add_matching_pair(f"{self._t('editor.center.item_prefix', 'Item')} {i + 1}", f"{self._t('editor.center.content_prefix', 'Content')} {i + 1}")
        self._update_compact_list_height(self.matching_pairs_list, min_rows=3, max_rows=4)
        
        widget.setLayout(layout)
        self.options_stacked.addWidget(widget)
    
    def create_short_answer_options(self):
        """Create short answer options widget"""
        widget = QWidget()
        layout = QVBoxLayout()
        layout.setSpacing(10)
        
        layout.addWidget(QLabel(self._t("editor.center.correct_answers_multiline", "Accepted answers (one per line):")))
        self.short_answer_answers = MathTextEdit(max_height=100)
        self.short_answer_answers.setPlaceholderText(self._t("editor.center.answers_placeholder_multiline", "answer 1\nanswer 2\nanswer 3"))
        layout.addWidget(self._make_math_toolbar_row(self.short_answer_answers))
        layout.addWidget(self.short_answer_answers)
        
        # Answer length limit
        length_layout = QHBoxLayout()
        length_layout.addWidget(QLabel(self._t("editor.center.answer_length_limit", "Answer length limit:")))
        self.answer_length_spin = QSpinBox()
        self.answer_length_spin.setRange(10, 500)
        self.answer_length_spin.setValue(100)
        self.answer_length_spin.setSuffix(self._t("editor.center.characters_suffix", " chars"))
        length_layout.addWidget(self.answer_length_spin)
        length_layout.addStretch()
        layout.addLayout(length_layout)
        
        layout.addStretch()
        
        widget.setLayout(layout)
        self.options_stacked.addWidget(widget)
    
    def create_question_settings_group(self):
        """Create question settings group"""
        group = QGroupBox(self._t("editor.center.question_settings_group", "Question Settings"))
        layout = QVBoxLayout()
        layout.setSpacing(15)
        
        # Difficulty level
        difficulty_layout = QHBoxLayout()
        difficulty_layout.addWidget(QLabel(self._t("editor.left.difficulty_label", "Difficulty:")))
        self.difficulty_combo = FlatDropdown()
        self.difficulty_combo.addItems([
            self._t("editor.left.difficulty_easy", "Easy"),
            self._t("editor.left.difficulty_medium", "Medium"),
            self._t("editor.left.difficulty_hard", "Hard"),
        ])
        difficulty_layout.addWidget(self.difficulty_combo)
        difficulty_layout.addStretch()
        layout.addLayout(difficulty_layout)
        
        # Time limit for this question
        time_layout = QHBoxLayout()
        time_layout.addWidget(QLabel(self._t("editor.center.time_limit", "Time for this question (seconds):")))
        self.question_time_spin = QSpinBox()
        self.question_time_spin.setRange(0, 300)
        self.question_time_spin.setSuffix(self._t("editor.center.seconds_suffix", " sec"))
        self.question_time_spin.setValue(30)
        time_layout.addWidget(self.question_time_spin)
        time_layout.addStretch()
        layout.addLayout(time_layout)
        
        # Auto points mirror toggle (global) for quick access
        auto_mirror_layout = QHBoxLayout()
        self.question_auto_points_check = QCheckBox(self._t("editor.center.auto_points_global", "Auto-distribute points (global)"))
        try:
            # Default to True; will sync after game config loads
            self.question_auto_points_check.setChecked(True)
        except Exception:
            pass
        try:
            self.question_auto_points_check.toggled.connect(self.on_question_auto_points_toggled)
        except Exception:
            pass
        try:
            # Global auto-points toggle now lives in the left settings tab.
            self.question_auto_points_check.setVisible(False)
        except Exception:
            pass
        auto_mirror_layout.addWidget(self.question_auto_points_check)
        auto_mirror_layout.addStretch()
        layout.addLayout(auto_mirror_layout)
        
        # Points for this question
        points_layout = QHBoxLayout()
        points_layout.addWidget(QLabel(self._t("editor.center.points_label", "Points:")))
        self.question_points_spin = QSpinBox()
        self.question_points_spin.setRange(1, 100)
        self.question_points_spin.setValue(10)
        points_layout.addWidget(self.question_points_spin)
        points_layout.addStretch()
        layout.addLayout(points_layout)

        try:
            self.question_time_spin.valueChanged.connect(self._on_question_settings_spin_changed)
            self.question_points_spin.valueChanged.connect(self._on_question_settings_spin_changed)
        except Exception:
            pass
        
        # Question tags (optional)
        layout.addWidget(QLabel(self._t("editor.center.question_tags", "Tags (optional):")))
        self.question_tags = QLineEdit()
        self.question_tags.setPlaceholderText(self._t("editor.center.question_tags_placeholder", "math, grade 6, algebra (comma-separated)"))
        layout.addWidget(self.question_tags)
        
        group.setLayout(layout)
        return group
    
    def on_question_auto_points_toggled(self, checked: bool):
        try:
            # Mirror to global toggle if available
            if hasattr(self, 'auto_points_check') and self.auto_points_check.isChecked() != checked:
                blocker = QSignalBlocker(self.auto_points_check)
                self.auto_points_check.setChecked(checked)
                del blocker
        except Exception:
            pass
        # Reuse the same logic as global toggle
        self.on_auto_points_toggled(checked)

    def on_question_type_changed(self, button):
        """Handle question type change"""
        type_index = self.question_type_group.id(button)
        question_types = ["multiple_choice", "true_false", "fill_blank", "matching", "short_answer"]
        
        if type_index < len(question_types):
            self.current_question_type = question_types[type_index]
            self.options_stacked.setCurrentIndex(type_index)
            is_fill_blank = self.current_question_type == "fill_blank"
            if hasattr(self, "fill_blank_question_hint"):
                self.fill_blank_question_hint.setVisible(is_fill_blank)
            if hasattr(self, "question_text"):
                self.question_text.setPlaceholderText(
                    self._question_placeholder_fill_blank if is_fill_blank else self._question_placeholder_default
                )
            
            # Show/hide add option button
            show_add_button = self.current_question_type in ["multiple_choice", "matching"]
            self.add_option_btn.setVisible(show_add_button)
            if hasattr(self, 'bulk_options_btn'):
                self.bulk_options_btn.setVisible(self.current_question_type == "multiple_choice")
    
    def on_content_changed(self):
        """Handle content changes"""
        # Try smart parse if content looks like a pasted block.  Programmatic
        # loads (opening a project, switching questions) must never be parsed:
        # the parser can re-populate the box and re-insert the formulas.
        if not self.is_processing_paste and not self._loading_question:
            self._try_smart_parse()
            
        self.preview_requested.emit()
        try:
            self.unsaved_changed.emit(True)
        except Exception:
            pass

    def _on_question_settings_spin_changed(self, _v: int):
        try:
            current_question = self._get_current_project_question()
            if isinstance(current_question, dict):
                current_question["time_limit"] = int(self.question_time_spin.value())
                if getattr(self, "_is_adjusting_points", False):
                    current_question["points"] = int(self.question_points_spin.value())
                else:
                    self._on_manual_question_points_changed(int(self.question_points_spin.value()))
        except Exception:
            pass
        self.on_content_changed()

    def _on_manual_question_points_changed(self, new_points: int):
        try:
            current_question = self._get_current_project_question()
            if not isinstance(current_question, dict):
                return
            if hasattr(self, "auto_points_check") and bool(self.auto_points_check.isChecked()):
                try:
                    self._is_adjusting_points = True
                    self._distribute_points_across_questions()
                    current_question = self._get_current_project_question()
                    self.question_points_spin.setValue(int(current_question.get("points", self._auto_points_value())))
                finally:
                    self._is_adjusting_points = False
                return
            qs = self._get_project_questions()
            if not isinstance(qs, list) or len(qs) <= 1:
                current_question["points"] = int(max(1, new_points))
                return
            total = int(self.total_points_spin.value()) if hasattr(self, "total_points_spin") else 100
            try:
                idx = int(getattr(self, "current_index", -1))
            except Exception:
                idx = -1
            if idx < 0 or idx >= len(qs) or qs[idx] is not current_question:
                idx = -1
                for i, q in enumerate(qs):
                    if q is current_question:
                        idx = i
                        break
            if idx < 0:
                current_question["points"] = int(max(1, new_points))
                return

            other_count = len(qs) - 1
            min_others_sum = other_count * 1
            target_for_current = int(max(1, min(int(new_points), total - min_others_sum)))
            remaining = int(total - target_for_current)
            base = remaining // other_count if other_count > 0 else 0
            rem = remaining - (base * other_count)
            try:
                self._is_adjusting_points = True
                current_question["points"] = target_for_current
                j = 0
                for i, q in enumerate(qs):
                    if i == idx or not isinstance(q, dict):
                        continue
                    v = int(max(1, base + (1 if j < rem else 0)))
                    q["points"] = v
                    j += 1
                try:
                    self.question_points_spin.setValue(int(current_question.get("points", target_for_current)))
                except Exception:
                    pass
            finally:
                self._is_adjusting_points = False
        except Exception:
            try:
                current_question = self._get_current_project_question()
                if isinstance(current_question, dict):
                    current_question["points"] = int(max(1, new_points))
            except Exception:
                pass

    def _try_smart_parse(self):
        """Try to parse content as a smart question block"""
        text = self.question_text.toPlainText()
        if not text or len(text) < 20:  # Too short
            return

        # Check for indicators of a full question block
        has_newlines = text.count('\n') >= 2
        # Stronger heuristics to avoid false positives while typing
        has_mc_indicators = (
            (('A.' in text or 'A)' in text or 'A:' in text) and ('B.' in text or 'B)' in text or 'B:' in text)) or
            ('- ' in text and '\n- ' in text) or
            ('* ' in text and '\n* ' in text) or
            (re.search(r'\n1[\\.)]\\s', text) and re.search(r'\n2[\\.)]\\s', text))
        )
        has_answer = ('Answer:' in text or 'Đáp án:' in text or 'Câu:' in text or 'Question:' in text)
        has_tf = 'True' in text and 'False' in text
        
        # Only proceed if it looks like a structured block
        if not (has_newlines and (has_mc_indicators or has_answer or has_tf)):
            return

        try:
            # Parse
            questions = self.import_service.parse_smart_format(text)
            if questions and len(questions) > 0:
                q = questions[0]
                
                # Check if parse actually extracted something meaningful (not just the text as question)
                if len(q.get('options', [])) > 0 or q.get('answers') or q.get('pairs'):
                    self.is_processing_paste = True
                    # Update UI with parsed data
                    self._populate_question_from_data(q)
        except Exception:
            pass
        finally:
            self.is_processing_paste = False

    def _set_question_type(self, type_str: str):
        """Set question type by string"""
        mapping = {
            "multiple_choice": 0,
            "true_false": 1,
            "fill_blank": 2,
            "matching": 3,
            "short_answer": 4
        }
        idx = mapping.get(type_str, 0)
        btn = self.question_type_group.button(idx)
        if btn:
            btn.setChecked(True)
            self.on_question_type_changed(btn)

    def _populate_question_from_data(self, data: dict):
        """Populate UI from question data"""
        # Set type
        q_type = data.get("type", "multiple_choice")
        self._set_question_type(q_type)
        
        # Set question text
        self.question_text.setPlainText(data.get("question", ""))
        
        # Set explanation
        if data.get("explanation"):
            self.explanation_text.setPlainText(data.get("explanation", ""))
            
        # Set options based on type
        if q_type == "multiple_choice":
            self.options_list.clear()
            ca = data.get("correct_answer", 0)
            correct_idx = 0
            if isinstance(ca, int):
                correct_idx = ca
            else:
                s = str(ca).strip().upper()
                if len(s) == 1 and s in "ABCDEF":
                    correct_idx = ord(s) - ord('A')
                elif s.isdigit():
                    try:
                        correct_idx = int(s)
                    except Exception:
                        correct_idx = 0
            
            options = data.get("options", [])
            for i, opt in enumerate(options):
                # Determine if correct
                is_correct = (i == correct_idx)
                
                self.add_multiple_choice_option(opt, is_correct)
            self._update_compact_list_height(self.options_list, min_rows=4, max_rows=4)
                
        elif q_type == "true_false":
            is_true = data.get("correct_answer") is True or str(data.get("correct_answer")).lower() == "true"
            try:
                btn = self.true_false_group.button(1 if is_true else 0)
                if btn:
                    btn.setChecked(True)
            except Exception:
                pass
                    
        elif q_type == "fill_blank":
            answers = data.get("answers", []) or data.get("correct_answers", [])
            self.fill_blank_answers.setPlainText("\n".join(answers))
            if "case_sensitive" in data:
                self.case_sensitive_check.setChecked(data["case_sensitive"])
        elif q_type == "matching":
            self.matching_pairs_list.clear()
            pairs = data.get("pairs", [])
            for pair in pairs:
                self.add_matching_pair(pair.get("left", ""), pair.get("right", ""))
            self._update_compact_list_height(self.matching_pairs_list, min_rows=3, max_rows=4)
        elif q_type == "short_answer":
            answers = data.get("answers", [])
            self.short_answer_answers.setPlainText("\n".join(answers))
    
    def open_options_editor(self):
        """Open a simple bulk editor for multiple-choice options"""
        try:
            from PySide6.QtWidgets import QDialog, QVBoxLayout, QTextEdit, QHBoxLayout, QLabel, QSpinBox, QPushButton
            if self.get_current_question_type() != "multiple_choice":
                return
            
            dlg = QDialog(self)
            dlg.setWindowTitle(self._t("editor.center.bulk_options_dialog_title", "Answer Options"))
            
            # Get current theme
            try:
                theme = SettingsManager().get_theme() or 'dark'
            except:
                theme = 'dark'
            
            # Style the dialog from the active ThemeManager palette (dark or
            # light) instead of hard-coded colors.  Every selector is scoped
            # to an objectName so the generic rules cannot clobber the inline
            # math-toolbar button (its text used to get clipped here).
            _theme_name = "dark"
            try:
                from eduplay.ui.theme import ThemeManager
                _theme_name = str(theme or "dark").strip().lower()
                if _theme_name not in ("dark", "light"):
                    _theme_name = "dark"
                pal = ThemeManager().get_theme(_theme_name)
            except Exception:
                from eduplay.ui.theme import ThemeManager as _TM
                pal = _TM().get_theme("dark")
            if _theme_name == "light":
                # Light: trang thuan + chu den
                dlg_bg = "#FFFFFF"
                lbl_color = "#111827"
                input_text_c = "#1F2937"
            else:
                # Dark: chu sang de de doc
                dlg_bg = pal["background"]
                lbl_color = "#FFFFFF"
                input_text_c = "#F1F5F9"

            dlg.setStyleSheet(f"""
                QDialog {{
                    background-color: {dlg_bg};
                }}
                QLabel {{
                    color: {lbl_color};
                    font-size: 13px;
                    background: transparent;
                }}
                QTextEdit {{
                    background-color: {pal['input_bg']};
                    color: {input_text_c};
                    border: 1px solid {pal['input_border']};
                    border-radius: 8px;
                    padding: 8px;
                    font-size: 13px;
                    selection-background-color: {pal['primary']};
                }}
                QTextEdit:focus {{
                    border: 1px solid {pal['primary']};
                }}
                QSpinBox {{
                    background-color: {pal['input_bg']};
                    color: {input_text_c};
                    border: 1px solid {pal['input_border']};
                    border-radius: 8px;
                    padding: 6px 8px;
                    min-width: 80px;
                }}
                QSpinBox::up-button, QSpinBox::down-button {{
                    background-color: {pal['card_bg']};
                    border: none;
                    width: 18px;
                }}
                QSpinBox::up-button:hover, QSpinBox::down-button:hover {{
                    background-color: {pal['button_hover']};
                }}
                QSpinBox::up-arrow {{
                    image: none;
                    border-left: 4px solid transparent;
                    border-right: 4px solid transparent;
                    border-bottom: 5px solid {pal['secondary']};
                }}
                QSpinBox::down-arrow {{
                    image: none;
                    border-left: 4px solid transparent;
                    border-right: 4px solid transparent;
                    border-top: 5px solid {pal['secondary']};
                }}
                QPushButton#dialogPrimaryBtn {{
                    background-color: {pal['button_bg']};
                    color: {pal['button_text']};
                    border: none;
                    border-radius: 10px;
                    padding: 10px 22px;
                    font-size: 13px;
                    font-weight: 700;
                }}
                QPushButton#dialogPrimaryBtn:hover {{
                    background-color: {pal['button_hover']};
                }}
                QPushButton#dialogPrimaryBtn:pressed {{
                    background-color: {pal['button_hover']};
                }}
                QPushButton#cancelBtn {{
                    background-color: {pal['card_bg']};
                    color: {lbl_color};
                    border: 1px solid {pal['card_border']};
                    border-radius: 10px;
                    padding: 10px 22px;
                    font-size: 13px;
                    font-weight: 600;
                }}
                QPushButton#cancelBtn:hover {{
                    background-color: {pal['input_bg']};
                }}
                QPushButton#mathToolbarButton {{
                    background-color: #EEF2FF;
                    color: #3730A3;
                    border: 1px solid #C7D2FE;
                    border-radius: 6px;
                    font-size: 12px;
                    font-weight: 700;
                    padding: 0 10px;
                }}
                QPushButton#mathToolbarButton:hover {{
                    background-color: #E0E7FF;
                    border-color: #A5B4FC;
                }}
            """)

            lay = QVBoxLayout(dlg)
            lay.setSpacing(10)
            lay.setContentsMargins(20, 20, 20, 20)
            
            txt = MathTextEdit(min_height=160, auto_height=False)
            txt.setPlaceholderText(self._t("editor.center.bulk_options_dialog_placeholder", "Enter each option on a new line..."))
            
            current_options = []
            correct_idx = 0
            for i in range(self.options_list.count()):
                it = self.options_list.item(i)
                d = it.data(Qt.ItemDataRole.UserRole) or {}
                current_options.append(str(d.get("text","")).strip())
                if bool(d.get("correct", False)):
                    correct_idx = i
            txt.setPlainText("\n".join([o for o in current_options if o]))
            
            lay.addWidget(QLabel(self._t("editor.center.bulk_options_dialog_hint", "Each line is one answer:")))
            lay.addWidget(self._make_math_toolbar_row(txt))
            lay.addWidget(txt)
            
            row = QHBoxLayout()
            row.setSpacing(10)
            row.addWidget(QLabel(self._t("editor.center.bulk_options_dialog_correct_index", "Correct answer (index starting from 1):")))
            spin = QSpinBox()
            spin.setMinimum(1)
            spin.setMaximum(max(1, max(4, len(current_options))))
            spin.setValue(max(1, correct_idx+1))
            row.addWidget(spin)
            row.addStretch()
            lay.addLayout(row)
            
            btns = QHBoxLayout()
            btns.setSpacing(10)
            btns.addStretch()
            ok = QPushButton(self._t("common.save", "Save"))
            ok.setObjectName("dialogPrimaryBtn")
            ok.setCursor(Qt.PointingHandCursor)
            cancel = QPushButton(self._t("common.cancel", "Cancel"))
            cancel.setObjectName("cancelBtn")
            cancel.setCursor(Qt.PointingHandCursor)
            btns.addWidget(cancel)
            btns.addWidget(ok)
            lay.addLayout(btns)
            
            cancel.clicked.connect(dlg.reject)
            ok.clicked.connect(dlg.accept)
            
            if dlg.exec():
                raw = txt.latex_text() if hasattr(txt, "latex_text") else txt.toPlainText()
                lines = [l.strip() for l in raw.splitlines() if l.strip()]
                idx = max(1, min(spin.value(), max(1, len(lines)))) - 1
                self.options_list.clear()
                for i, line in enumerate(lines):
                    self.add_multiple_choice_option(line, i == idx)
        except Exception:
            pass
    
    def delete_current_question(self):
        """Emit delete action for current question - có xác nhận"""
        try:
            if not self.current_question:
                return
            try:
                from PySide6.QtWidgets import QMessageBox
                from eduplay.core.i18n import I18n
                from eduplay.core.settings_manager import SettingsManager
                try:
                    lang = SettingsManager().get_language() or "en"
                except Exception:
                    lang = "en"
                try:
                    title = I18n.t("editor.left.delete_confirm_title", lang)
                except Exception:
                    title = "Xác nhận xóa" if str(lang).lower().startswith("vi") else "Confirm delete"
                qtext = ""
                try:
                    qtext = str(self.current_question.get("question") or "").strip()
                except Exception:
                    qtext = ""
                preview = (qtext[:120] + "...") if len(qtext) > 120 else qtext
                try:
                    template = I18n.t("editor.left.delete_confirm_message", lang)
                except Exception:
                    template = "Bạn có chắc muốn xóa câu hỏi này?\n\n{question}" if str(lang).lower().startswith("vi") else "Are you sure you want to delete this question?\n\n{question}"
                message = template.format(question=preview or ("Câu hỏi đang chọn" if str(lang).lower().startswith("vi") else "Selected question"))
                from eduplay.ui.widgets.confirm_dialog import ask_confirm
                if not ask_confirm(self, title, message, lang):
                    return
            except Exception:
                pass
            payload = {
                "action": "delete",
                "question": self.current_question,
                "question_id": self.current_question.get("id") if isinstance(self.current_question, dict) else None
            }
            try:
                idx = getattr(self, "current_index", None)
                if isinstance(idx, int) and idx >= 0:
                    payload["index"] = idx
            except Exception:
                pass
            self.question_updated.emit(payload)
        except Exception:
            pass

    def duplicate_current_question(self):
        try:
            if not self.current_question:
                return
            payload = {
                "action": "duplicate",
                "question": self.current_question,
                "question_id": self.current_question.get("id") if isinstance(self.current_question, dict) else None,
            }
            self.question_updated.emit(payload)
        except Exception:
            pass
                


    def resizeEvent(self, event):
        super().resizeEvent(event)
        try:
            h = max(self.height(), 400)
            qh = max(120, int(h * 0.20))
            eh = max(100, int(h * 0.15))
            self.question_text.setMinimumHeight(qh)
            self.explanation_text.setMinimumHeight(eh)
        except Exception:
            pass
    
    def add_option(self):
        """Add a new option (for multiple choice and matching)"""
        qtype = None
        try:
            qtype = self.get_current_question_type()
        except Exception:
            qtype = None
        if qtype == "multiple_choice":
            option_text = f"Đáp án {self.options_list.count() + 1}"
            item = self.add_multiple_choice_option(option_text, False)
            self.edit_option(item)
            try:
                self.unsaved_changed.emit(True)
            except Exception:
                pass
        elif qtype == "matching":
            self.add_matching_pair("Mục mới", "Nội dung mới")
    
    def add_multiple_choice_option(self, text: str, is_correct: bool = False):
        """Add a multiple choice option"""
        item = QListWidgetItem()
        self._apply_multiple_choice_item_state(item, str(text or ""), bool(is_correct))
        self.options_list.addItem(item)
        self._attach_multiple_choice_row_widget(item)
        self._update_compact_list_height(self.options_list, min_rows=4, max_rows=4)
        return item

    def _apply_multiple_choice_item_state(self, item: QListWidgetItem, text: str, is_correct: bool):
        clean_text = str(text or "")
        self._is_syncing_option_item = True
        try:
            item.setData(Qt.ItemDataRole.UserRole, {"text": clean_text, "correct": bool(is_correct)})
            item.setData(Qt.ItemDataRole.EditRole, clean_text)
            item.setText("")
            row_widget = self.options_list.itemWidget(item) if hasattr(self, "options_list") else None
            if isinstance(row_widget, _MultipleChoiceOptionRow):
                row_widget.update_state(clean_text, bool(is_correct))
        finally:
            self._is_syncing_option_item = False

    def _attach_multiple_choice_row_widget(self, item: QListWidgetItem):
        data = item.data(Qt.ItemDataRole.UserRole) or {}
        row_widget = _MultipleChoiceOptionRow(
            text=data.get("text", ""),
            is_correct=bool(data.get("correct", False)),
            parent=self.options_list,
        )
        row_widget.activated.connect(lambda item=item: self._focus_option_item(item))
        row_widget.correct_requested.connect(lambda item=item: self.toggle_correct_option(item))
        row_widget.text_changed.connect(lambda value, item=item: self._on_option_row_text_changed(item, value))
        row_widget.delete_requested.connect(lambda item=item: self.remove_multiple_choice_option(item))
        row_widget.height_changed.connect(
            lambda item=item: self._on_row_height_changed(self.options_list, item, 4, 4)
        )
        self.options_list.setItemWidget(item, row_widget)
        item.setSizeHint(QSize(row_widget.sizeHint().width(), row_widget.height()))
        try:
            # Hang vua them cung phai dung font nguoi dung da chon.
            from PySide6.QtGui import QFont as _QFont

            row_widget.editor.setFont(
                _QFont(self._content_font_family(), self._content_font_size()))
        except Exception:
            pass

    def _on_row_height_changed(self, list_widget: QListWidget, item: QListWidgetItem, min_rows: int, max_rows: int):
        try:
            row_widget = list_widget.itemWidget(item)
        except RuntimeError:
            # Item already deleted; ignore.
            return
        if row_widget is None:
            return
        try:
            hint = row_widget.sizeHint()
            # The row height is driven by the (auto-growing) editor, so the list
            # item must use the real fixed height, not the stale layout hint.
            item.setSizeHint(QSize(hint.width(), int(row_widget.height())))
        except Exception:
            pass
        self._update_compact_list_height(list_widget, min_rows=min_rows, max_rows=max_rows)

    def _focus_option_item(self, item: QListWidgetItem):
        if not item:
            return
        try:
            self.options_list.setCurrentItem(item)
            self.options_list.scrollToItem(item)
        except Exception:
            pass

    def _on_option_row_text_changed(self, item: QListWidgetItem, value: str):
        if not item:
            return
        try:
            data = item.data(Qt.ItemDataRole.UserRole) or {}
        except Exception:
            data = {}
        self._apply_multiple_choice_item_state(item, value, bool(data.get("correct", False)))
        try:
            self.unsaved_changed.emit(True)
        except Exception:
            pass

    def remove_multiple_choice_option(self, item: QListWidgetItem):
        if not item:
            return
        row = self.options_list.row(item)
        if row < 0:
            return
        try:
            data = item.data(Qt.ItemDataRole.UserRole) or {}
            was_correct = bool(data.get("correct", False))
        except Exception:
            was_correct = False
        widget = self.options_list.itemWidget(item)
        removed = self.options_list.takeItem(row)
        try:
            if widget:
                widget.deleteLater()
        except Exception:
            pass
        del removed
        if was_correct and self.options_list.count() > 0:
            self.toggle_correct_option(self.options_list.item(min(row, self.options_list.count() - 1)))
        self._update_compact_list_height(self.options_list, min_rows=4, max_rows=4)
        try:
            self.unsaved_changed.emit(True)
        except Exception:
            pass

    def _extract_option_edit_text(self, item: QListWidgetItem) -> str:
        raw_text = str(item.data(Qt.ItemDataRole.EditRole) or item.text() or "").strip()
        if raw_text.startswith("✓ ") or raw_text.startswith("○ "):
            raw_text = raw_text[2:].strip()
        return raw_text

    def _on_option_item_changed(self, item: QListWidgetItem):
        if self._is_syncing_option_item:
            return
        try:
            data = item.data(Qt.ItemDataRole.UserRole) or {}
        except Exception:
            data = {}
        new_text = self._extract_option_edit_text(item) or str(data.get("text", "") or "").strip()
        self._apply_multiple_choice_item_state(item, new_text, bool(data.get("correct", False)))
        try:
            self.unsaved_changed.emit(True)
        except Exception:
            pass
    
    def toggle_correct_option(self, item: QListWidgetItem):
        try:
            self._focus_option_item(item)
            for i in range(self.options_list.count()):
                it = self.options_list.item(i)
                d = it.data(Qt.ItemDataRole.UserRole) or {}
                self._apply_multiple_choice_item_state(it, d.get("text", it.text()), it is item)
        except Exception:
            pass
        try:
            self.unsaved_changed.emit(True)
        except Exception:
            pass
    
    def add_matching_pair(self, left: str, right: str):
        """Add a matching pair"""
        item = QListWidgetItem()
        self._apply_matching_pair_state(item, left, right)
        self.matching_pairs_list.addItem(item)
        self._attach_matching_pair_row_widget(item)
        self._update_compact_list_height(self.matching_pairs_list, min_rows=3, max_rows=4)
        return item

    def _apply_matching_pair_state(self, item: QListWidgetItem, left: str, right: str):
        left_text = str(left or "")
        right_text = str(right or "")
        item.setData(Qt.ItemDataRole.UserRole, {"left": left_text, "right": right_text})
        item.setText("")
        row_widget = self.matching_pairs_list.itemWidget(item) if hasattr(self, "matching_pairs_list") else None
        if isinstance(row_widget, _MatchingPairRow):
            row_widget.update_values(left_text, right_text)

    def _attach_matching_pair_row_widget(self, item: QListWidgetItem):
        data = item.data(Qt.ItemDataRole.UserRole) or {}
        row_widget = _MatchingPairRow(
            left=data.get("left", ""),
            right=data.get("right", ""),
            parent=self.matching_pairs_list,
        )
        row_widget.activated.connect(lambda item=item: self._focus_matching_item(item))
        row_widget.values_changed.connect(
            lambda left, right, item=item: self._on_matching_pair_changed(item, left, right)
        )
        row_widget.delete_requested.connect(lambda item=item: self.remove_matching_pair(item))
        row_widget.height_changed.connect(
            lambda item=item: self._on_row_height_changed(self.matching_pairs_list, item, 3, 4)
        )
        self.matching_pairs_list.setItemWidget(item, row_widget)
        item.setSizeHint(QSize(row_widget.sizeHint().width(), row_widget.height()))
        try:
            # Hang ghep cap vua them cung dung font nguoi dung da chon.
            from PySide6.QtGui import QFont as _QFont

            _f = _QFont(self._content_font_family(), self._content_font_size())
            row_widget.left_editor.setFont(_f)
            row_widget.right_editor.setFont(_f)
        except Exception:
            pass

    def _focus_matching_item(self, item: QListWidgetItem):
        if not item:
            return
        try:
            self.matching_pairs_list.setCurrentItem(item)
            self.matching_pairs_list.scrollToItem(item)
        except Exception:
            pass

    def _on_matching_pair_changed(self, item: QListWidgetItem, left: str, right: str):
        if not item:
            return
        self._apply_matching_pair_state(item, left, right)
        try:
            self.unsaved_changed.emit(True)
        except Exception:
            pass

    def remove_matching_pair(self, item: QListWidgetItem):
        if not item:
            return
        row = self.matching_pairs_list.row(item)
        if row < 0:
            return
        widget = self.matching_pairs_list.itemWidget(item)
        removed = self.matching_pairs_list.takeItem(row)
        try:
            if widget:
                widget.deleteLater()
        except Exception:
            pass
        del removed
        self._update_compact_list_height(self.matching_pairs_list, min_rows=3, max_rows=4)
        try:
            self.unsaved_changed.emit(True)
        except Exception:
            pass

    def _update_compact_list_height(self, list_widget: QListWidget, min_rows: int = 1, max_rows: int = 4):
        try:
            count = max(int(list_widget.count()), 0)
            if count <= 0:
                return
            # ``setSpacing`` adds the gap around every item (top + bottom), so a
            # row slot is ``row height + 2 * spacing`` - counting it once is what
            # used to clip the last answer row.
            spacing = 2 * int(list_widget.spacing())
            frame = int(list_widget.frameWidth()) * 2
            heights = []
            for index in range(count):
                row_item = list_widget.item(index)
                row_widget = list_widget.itemWidget(row_item) if row_item else None
                row_h = int(row_widget.height()) if row_widget is not None else 0
                if row_h <= 0:
                    row_h = int(list_widget.sizeHintForRow(index))
                if row_h > 0:
                    heights.append(row_h)
            base = min(heights) if heights else 48
            base = min(max(int(base), 36), 90)
            visible_rows = min(max_rows, max(min_rows, count))
            row_slot = base + spacing
            height = frame + (visible_rows * row_slot) + 2
            if int(list_widget.minimumHeight()) != height or int(list_widget.maximumHeight()) != height:
                list_widget.setMinimumHeight(height)
                list_widget.setMaximumHeight(height)
            # The inner scrollbar is what lets users reach answers beyond the
            # visible limit; keep it available (and visible) instead of growing
            # the whole editor.
            list_widget.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
            list_widget.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
            try:
                list_widget.setVerticalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
            except Exception:
                pass
            page = list_widget.parentWidget()
            if page is not None:
                try:
                    page_need = int(page.minimumSizeHint().height())
                except Exception:
                    page_need = height + 12
                page_need = max(height + 12, page_need)
                if int(page.minimumHeight()) != page_need:
                    page.setMinimumHeight(page_need)
                stack = getattr(self, "options_stacked", None)
                if stack is not None and page.parentWidget() is stack:
                    # QStackedWidget does not propagate the page minimum, which
                    # used to squeeze (and clip) the answers box.
                    stack_need = max(230, page_need)
                    if int(stack.minimumHeight()) != stack_need:
                        stack.setMinimumHeight(stack_need)
        except Exception:
            pass
    
    def edit_option(self, item: QListWidgetItem):
        """Edit a multiple choice option"""
        try:
            if not item:
                return
            self._focus_option_item(item)
            row_widget = self.options_list.itemWidget(item)
            if isinstance(row_widget, _MultipleChoiceOptionRow):
                row_widget.focus_editor()
        except Exception:
            pass
    
    def edit_matching_pair(self, item: QListWidgetItem):
        """Edit a matching pair"""
        try:
            if not item:
                return
            self._focus_matching_item(item)
            row_widget = self.matching_pairs_list.itemWidget(item)
            if isinstance(row_widget, _MatchingPairRow):
                row_widget.focus_left()
        except Exception:
            pass
    
    def _normalize_image_input(self, src: str) -> str:
        """Normalize any image input (path, URL, raw base64, data URI with EMF/WMF) to displayable format."""
        if not src:
            return ""
        src = src.strip()
        import base64, io
        # 1. If data URI
        if src.startswith("data:image/") and ";base64," in src:
            mime = src.split(";base64,", 1)[0].replace("data:", "").lower()
            if "emf" in mime or "wmf" in mime or "msmetafile" in mime:
                try:
                    from PIL import Image
                    raw_b = base64.b64decode(src.split(";base64,", 1)[1])
                    im = Image.open(io.BytesIO(raw_b))
                    out_buf = io.BytesIO()
                    im.save(out_buf, format='PNG')
                    return f"data:image/png;base64,{base64.b64encode(out_buf.getvalue()).decode('ascii')}"
                except Exception:
                    pass
            return src

        # 2. If raw base64 without data:image prefix
        if len(src) > 50 and not os.path.exists(src) and not src.startswith("http"):
            try:
                raw_b = base64.b64decode(src)
                from PIL import Image
                im = Image.open(io.BytesIO(raw_b))
                out_buf = io.BytesIO()
                im.save(out_buf, format='PNG')
                return f"data:image/png;base64,{base64.b64encode(out_buf.getvalue()).decode('ascii')}"
            except Exception:
                pass

        # 3. Local file path
        if os.path.exists(src):
            ext = os.path.splitext(src)[1].lower()
            if ext in ('.emf', '.wmf'):
                try:
                    from PIL import Image
                    im = Image.open(src)
                    out_buf = io.BytesIO()
                    im.save(out_buf, format='PNG')
                    return f"data:image/png;base64,{base64.b64encode(out_buf.getvalue()).decode('ascii')}"
                except Exception:
                    pass
            return src

        return src

    def _render_images_gallery(self):
        """Render thumbnail preview cards for all attached images."""
        if not hasattr(self, 'images_gallery_layout') or not self.images_gallery_layout:
            return
        # Clear existing items
        while self.images_gallery_layout.count():
            item = self.images_gallery_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        
        if not getattr(self, 'current_images', None):
            lbl = QLabel(self._t("editor.center.no_images_hint", "Chưa có hình ảnh nào. Nhấn 'Chọn nhiều ảnh từ máy' hoặc nhập URL để thêm."))
            lbl.setStyleSheet("color: #94a3b8; font-size: 11px; font-style: italic;")
            self.images_gallery_layout.addWidget(lbl)
            return

        for idx, src in enumerate(self.current_images):
            card = QFrame()
            card.setFixedSize(70, 70)
            card.setStyleSheet("QFrame { background: #ffffff; border: 1px solid #cbd5e1; border-radius: 6px; } QFrame:hover { border-color: #3b82f6; }")
            c_layout = QVBoxLayout(card)
            c_layout.setContentsMargins(2, 2, 2, 2)
            c_layout.setSpacing(0)

            # Thumbnail label
            thumb = QLabel()
            thumb.setAlignment(Qt.AlignCenter)
            pm = None
            try:
                src_norm = self._normalize_image_input(src)
                if src_norm != src:
                    self.current_images[idx] = src_norm
                    src = src_norm

                if src.startswith("data:image/") and ";base64," in src:
                    import base64, io
                    b64 = src.split(";base64,", 1)[1]
                    raw_b = base64.b64decode(b64)
                    p = QPixmap()
                    p.loadFromData(raw_b)
                    if p.isNull():
                        # Try via Pillow fallback
                        try:
                            from PIL import Image
                            im = Image.open(io.BytesIO(raw_b))
                            out = io.BytesIO()
                            im.save(out, format='PNG')
                            p.loadFromData(out.getvalue())
                        except Exception:
                            pass
                    if not p.isNull():
                        pm = p.scaled(48, 48, Qt.KeepAspectRatio, Qt.SmoothTransformation)
                elif os.path.exists(src):
                    p = QPixmap(src)
                    if p.isNull() and src.lower().endswith(('.emf', '.wmf')):
                        try:
                            import io
                            from PIL import Image
                            im = Image.open(src)
                            out = io.BytesIO()
                            im.save(out, format='PNG')
                            p.loadFromData(out.getvalue())
                        except Exception:
                            pass
                    if not p.isNull():
                        pm = p.scaled(48, 48, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            except Exception:
                pass

            if pm:
                thumb.setPixmap(pm)
            else:
                thumb.setText("🖼")
                thumb.setStyleSheet("font-size: 20px; color: #64748b;")
            c_layout.addWidget(thumb)

            # Delete button
            del_btn = QPushButton("✕", card)
            del_btn.setFixedSize(16, 16)
            del_btn.move(52, 2)
            del_btn.setStyleSheet("QPushButton { background: rgba(239, 68, 68, 0.9); color: white; border-radius: 8px; font-size: 10px; font-weight: bold; border: none; } QPushButton:hover { background: #dc2626; }")
            del_btn.setCursor(Qt.PointingHandCursor)
            del_btn.clicked.connect(lambda _, i=idx: self.remove_image_at(i))

            card.setToolTip(f"Ảnh {idx+1}: {src[:120]}")
            self.images_gallery_layout.addWidget(card)

    def browse_image(self):
        """Browse for question images with multi-selection support."""
        try:
            from PySide6.QtWidgets import QFileDialog
            title = self._t("editor.center.image_dialog_title", "Select Image(s)")
            images_label = self._t("editor.center.image_filter_images", "Images")
            all_label = self._t("editor.center.image_filter_all_files", "All Files")
            filters = f"{images_label} (*.png *.jpg *.jpeg *.bmp *.gif);;{all_label} (*.*)"
            file_paths, _ = QFileDialog.getOpenFileNames(self, title, "", filters)
            if file_paths:
                if not hasattr(self, 'current_images') or self.current_images is None:
                    self.current_images = []
                for fp in file_paths:
                    if fp not in self.current_images:
                        self.current_images.append(fp)
                if self.current_images:
                    self.question_image_path.setText(self.current_images[0])
                self._render_images_gallery()
        except Exception:
            pass

    def _on_image_path_text_changed(self, text: str):
        """Auto-detect when user pastes base64 or valid image path into the input field."""
        val = str(text or "").strip()
        if not val:
            return
        # If user pasted a base64 image or data URI
        if val.startswith("data:image/") or (len(val) > 60 and not os.path.exists(val) and not val.startswith("http")):
            norm = self._normalize_image_input(val)
            if norm:
                if not hasattr(self, 'current_images') or self.current_images is None:
                    self.current_images = []
                if norm not in self.current_images:
                    self.current_images.append(norm)
                    self._render_images_gallery()

    def _add_image_from_input(self):
        """Add image from text field (URL, path, or Base64)."""
        val = self.question_image_path.text().strip()
        if val:
            norm = self._normalize_image_input(val)
            if not hasattr(self, 'current_images') or self.current_images is None:
                self.current_images = []
            if norm not in self.current_images:
                self.current_images.append(norm)
            self._render_images_gallery()
            self.question_image_path.clear()

    def remove_image_at(self, idx: int):
        """Remove an image by index."""
        if hasattr(self, 'current_images') and self.current_images and 0 <= idx < len(self.current_images):
            self.current_images.pop(idx)
            if self.current_images:
                self.question_image_path.setText(self.current_images[0])
            else:
                self.question_image_path.clear()
            self._render_images_gallery()

    def clear_images(self):
        """Clear all attached images."""
        self.current_images = []
        self.question_image_path.clear()
        self._render_images_gallery()
    
    def preview_question(self):
        """Preview the current question"""
        # Deprecated: per-question preview removed
        pass

    def _notice_if_project_too_big(self):
        """Nhac nhe neu bai qua 50 cau (chi 1 lan/phien, khong chan)."""
        try:
            if getattr(self, "_perf_hint_shown", False):
                return
            project = getattr(self, "current_project", None) or {}
            questions = project.get("questions") or []
            if not questions:
                return
            from eduplay.core.perf_hints import many_questions_warning

            lang = "vi"
            try:
                from eduplay.core.i18n import I18n

                lang = I18n.locale or "vi"
            except Exception:
                pass
            msg = many_questions_warning(len(questions), lang)
            if msg:
                self._perf_hint_shown = True
                self.notice.emit(str(msg))
        except Exception:
            pass
    
    def save_question(self):
        """Save the current question"""
        if not self.question_text.toPlainText().strip():
            # TODO: Show error message
            return
        try:
            if hasattr(self, "auto_points_check") and bool(self.auto_points_check.isChecked()):
                self._distribute_points_across_questions()
        except Exception:
            pass
        
        question_data = self.get_question_data()
        self.current_question = question_data
        self.question_updated.emit(question_data)
        try:
            self._notice_if_project_too_big()
        except Exception:
            pass
        try:
            self.game_config_updated.emit(self.get_game_config_data())
        except Exception:
            pass
        
        # TODO: Show success message
        return
    
    def get_question_data(self) -> dict:
        """Get current question data"""
        question_type = self.get_current_question_type()
        
        data = {
            "type": question_type,
            "question": self.question_text.toPlainText().strip(),
            "explanation": self.explanation_text.toPlainText().strip(),
            "images": list(getattr(self, 'current_images', []) or ([self.question_image_path.text().strip()] if self.question_image_path.text().strip() else [])),
            "image": (getattr(self, 'current_images', [])[0] if getattr(self, 'current_images', None) else self.question_image_path.text().strip()),
            "difficulty": self.difficulty_combo.currentText(),
            "time_limit": self.question_time_spin.value(),
            "points": self.question_points_spin.value(),
            "tags": [tag.strip() for tag in self.question_tags.text().split(",") if tag.strip()]
        }
        
        # Add type-specific data
        if question_type == "multiple_choice":
            options = []
            for i in range(self.options_list.count()):
                item = self.options_list.item(i)
                option_data = item.data(Qt.ItemDataRole.UserRole)
                options.append(option_data)
            data["options"] = options
        
        elif question_type == "true_false":
            stmts = self._collect_tf_statements() if getattr(self, "_tf_grouped", False) else []
            if stmts:
                data["statements"] = stmts
                data["correct_answer"] = stmts[0]["correct"]
            else:
                try:
                    data["correct_answer"] = int(self.true_false_group.checkedId()) == 1
                except Exception:
                    data["correct_answer"] = False
        
        elif question_type == "fill_blank":
            answers = self.fill_blank_answers.toPlainText().strip().split("\n")
            data["answers"] = [answer.strip() for answer in answers if answer.strip()]
            data["case_sensitive"] = self.case_sensitive_check.isChecked()
        
        elif question_type == "matching":
            pairs = []
            for i in range(self.matching_pairs_list.count()):
                item = self.matching_pairs_list.item(i)
                pair_data = item.data(Qt.ItemDataRole.UserRole)
                pairs.append(pair_data)
            data["pairs"] = pairs
        
        elif question_type == "short_answer":
            answers = self.short_answer_answers.toPlainText().strip().split("\n")
            data["answers"] = [answer.strip() for answer in answers if answer.strip()]
            data["max_length"] = self.answer_length_spin.value()
        
        return data
    
    def get_current_question_type(self) -> str:
        """Get current question type"""
        checked_button = self.question_type_group.checkedButton()
        if checked_button:
            type_index = self.question_type_group.id(checked_button)
            question_types = ["multiple_choice", "true_false", "fill_blank", "matching", "short_answer"]
            return question_types[type_index] if type_index < len(question_types) else "multiple_choice"
        return "multiple_choice"
    
    def on_game_type_changed(self, game_type: str):
        """Handle game type change"""
        gtl = (game_type or "").strip().lower()
        is_millionaire = False
        try:
            self._force_hide_question_type_if_millionaire()
            gt = str(self.game_type_combo.currentText() if hasattr(self, "game_type_combo") else "").lower().strip()
            is_millionaire = (
                ("triệu phú" in gtl) or ("trieu phu" in gtl) or ("millionaire" in gtl) or ("quiz_millionaire" in gtl) or ("altp" in gtl)
                or ("triệu phú" in gt) or ("trieu phu" in gt) or ("millionaire" in gt) or ("quiz_millionaire" in gt) or ("altp" in gt)
            )
        except Exception:
            is_millionaire = (
                ("triệu phú" in gtl) or ("trieu phu" in gtl) or ("millionaire" in gtl) or ("quiz_millionaire" in gtl) or ("altp" in gtl)
            )
        is_fishing = (
            ("câu cá" in gtl)
            or ("cau ca" in gtl)
            or ("bắt cá" in gtl)
            or ("bat ca" in gtl)
            or ("fishing" in gtl)
        )
        self.quiz_settings_group.setVisible(not is_fishing)
        self.fishing_settings_group.setVisible(is_fishing)

        if is_millionaire:
            try:
                self._restore_widget(self.preview_btn)
                self._restore_widget(self.preview_config_btn)
            except Exception:
                pass
            try:
                # Millionaire không dùng điểm
                self.auto_points_check.setChecked(False)
                self.auto_points_check.setEnabled(False)
                self.total_points_spin.setEnabled(False)
                self.points_spin.setEnabled(False)
            except Exception:
                pass
            # Chỉ cho phép 'Trắc nghiệm' trong Ai là triệu phú
            try:
                for key, btn in (self._question_type_buttons or {}).items():
                    if key == "multiple_choice":
                        btn.setVisible(True)
                        btn.setEnabled(True)
                        btn.setChecked(True)
                    else:
                        btn.setVisible(False)
                        btn.setEnabled(False)
                # Đưa stack về trang 'multiple_choice'
                if hasattr(self, 'options_stacked'):
                    self.options_stacked.setCurrentIndex(0)
                # Ẩn cả nhóm "Loại câu hỏi" để giao diện gọn hơn
                if hasattr(self, 'question_type_group_box') and self.question_type_group_box:
                    self.question_type_group_box.setVisible(False)
                # Buộc ẩn cả khi UI refresh lại
                try:
                    self.question_type_group_box.hide()
                except Exception:
                    pass
            except Exception:
                pass
        else:
            try:
                self._restore_widget(self.preview_btn)
                self._restore_widget(self.preview_config_btn)
            except Exception:
                pass
            try:
                # Khôi phục điều khiển điểm cho game thường & câu cá
                self.auto_points_check.setEnabled(True)
                self.total_points_spin.setEnabled(True)
                self.points_spin.setEnabled(True)
            except Exception:
                pass
            # Hiển thị lại tất cả loại câu hỏi
            try:
                for btn in (self._question_type_buttons or {}).values():
                    btn.setVisible(True)
                    btn.setEnabled(True)
                if hasattr(self, 'question_type_group_box') and self.question_type_group_box:
                    self.question_type_group_box.setVisible(True)
            except Exception:
                pass
    
    def preview_game_config(self):
        """Preview game configuration"""
        self.preview_requested.emit()
    
    def save_game_config(self):
        """Save game configuration"""
        config = {
            "game_type": self.game_type_combo.currentText(),
            "time_limit": self.time_limit_spin.value(),
            "question_time": self.time_limit_spin.value(),
            # Lưu cả chế độ tự chia điểm và tổng điểm (mặc định 100)
            "auto_points_enabled": self.auto_points_check.isChecked(),
            "total_points": self.total_points_spin.value(),
            "points_per_question": self.points_spin.value(),
            "show_correct_answer": self.show_correct_check.isChecked(),
            "randomize_questions": self.randomize_check.isChecked(),
            "quiz_settings": {
                "num_options": self.num_options_spin.value(),
                "allow_multiple_answers": self.multiple_answers_check.isChecked(),
                "show_progress_bar": self.show_progress_check.isChecked()
            },
            "fishing_settings": {
                "fish_speed": self.fish_speed_spin.value(),
                "fish_count": self.fish_count_spin.value(),
                "fish_size": self.fish_size_combo.currentText()
            },
            "cute_effects": self.cute_effects_check.isChecked()
        }
        # Emit updated config; screen will normalize and set top-level game_type
        
        self.game_config_updated.emit(config)
        print("Game configuration saved")

    def get_game_config_data(self) -> dict:
        try:
            return {
                "game_type": self.game_type_combo.currentText(),
                "time_limit": self.time_limit_spin.value(),
                "question_time": self.time_limit_spin.value(),
                "auto_points_enabled": self.auto_points_check.isChecked(),
                "total_points": self.total_points_spin.value(),
                "points_per_question": self.points_spin.value(),
                "show_correct_answer": self.show_correct_check.isChecked(),
                "randomize_questions": self.randomize_check.isChecked(),
                "quiz_settings": {
                    "num_options": self.num_options_spin.value(),
                    "allow_multiple_answers": self.multiple_answers_check.isChecked(),
                    "show_progress_bar": self.show_progress_check.isChecked(),
                },
                "fishing_settings": {
                    "fish_speed": self.fish_speed_spin.value(),
                    "fish_count": self.fish_count_spin.value(),
                    "fish_size": self.fish_size_combo.currentText(),
                },
                "cute_effects": self.cute_effects_check.isChecked(),
            }
        except Exception:
            return {}
    
    def load_project(self, project_data: dict):
        """Load project data"""
        self.current_project = project_data
        
        # Load game config if available
        game_config = project_data.get("game_config", {})
        if game_config:
            self.load_game_config(game_config)
        else:
            try:
                gt = str(project_data.get("game_type", "")).strip()
                if gt:
                    self.on_game_type_changed(gt)
            except Exception:
                pass
        try:
            self._force_hide_question_type_if_millionaire()
        except Exception:
            pass
        try:
            self.apply_project_permissions(project_data)
        except Exception:
            pass

    def apply_project_permissions(self, project_data: dict | None = None):
        proj = project_data if isinstance(project_data, dict) else (getattr(self, "current_project", None) or {})
        try:
            cfg = (proj or {}).get("game_config", {}) or {}
        except Exception:
            cfg = {}
        allow_delete = True
        try:
            allow_delete = bool(cfg.get("allow_delete_question", True))
        except Exception:
            allow_delete = True
        try:
            if hasattr(self, "delete_question_btn") and self.delete_question_btn:
                self.delete_question_btn.setVisible(allow_delete)
                self.delete_question_btn.setEnabled(allow_delete)
        except Exception:
            pass
    
    def set_question(self, question_data: dict | None, index: int = -1):
        """Compatibility method used by EditorScreen to set current question.
        When question_data is None, clear the editor UI; otherwise load the question."""
        try:
            self.current_index = index
        except Exception:
            pass
        try:
            if question_data:
                self.load_question(question_data)
            else:
                self.current_question = None
                self.current_mode = "question"
                try:
                    if self._empty_state_index >= 0:
                        self.stacked_widget.setCurrentIndex(self._empty_state_index)
                    else:
                        self.stacked_widget.setCurrentIndex(0)
                except Exception:
                    pass
                try:
                    self.question_text.setPlainText("")
                except Exception:
                    pass
                try:
                    self.explanation_text.setPlainText("")
                except Exception:
                    pass
                try:
                    self.question_image_path.setText("")
                except Exception:
                    pass
                try:
                    if hasattr(self, 'options_list') and self.options_list:
                        self.options_list.clear()
                        self._update_compact_list_height(self.options_list, min_rows=4, max_rows=4)
                except Exception:
                    pass
                try:
                    if hasattr(self, 'fill_blank_answers') and self.fill_blank_answers:
                        self.fill_blank_answers.setPlainText("")
                    if hasattr(self, 'case_sensitive_check') and self.case_sensitive_check:
                        self.case_sensitive_check.setChecked(False)
                except Exception:
                    pass
                try:
                    if hasattr(self, 'matching_pairs_list') and self.matching_pairs_list:
                        self.matching_pairs_list.clear()
                        self._update_compact_list_height(self.matching_pairs_list, min_rows=3, max_rows=4)
                except Exception:
                    pass
                try:
                    if hasattr(self, 'short_answer_answers') and self.short_answer_answers:
                        self.short_answer_answers.setPlainText("")
                except Exception:
                    pass
        except Exception:
            # Fail-safe: do not crash if UI elements are not yet ready
            pass
        try:
            self._force_hide_question_type_if_millionaire()
        except Exception:
            pass

    def _force_hide_question_type_if_millionaire(self):
        try:
            def _has_m_assets(obj) -> bool:
                try:
                    if obj is None:
                        return False
                    if isinstance(obj, str):
                        s = obj.lower()
                        return (
                            ("assets/millionaire/" in s)
                            or ("millionaire/sounds" in s)
                            or ("0_to_1000" in s)
                            or ("correct answer.mp3" in s)
                            or ("wrong answer.mp3" in s)
                            or ("altp_vn" in s)
                        )
                    if isinstance(obj, dict):
                        for k, v in obj.items():
                            if _has_m_assets(k) or _has_m_assets(v):
                                return True
                        return False
                    if isinstance(obj, (list, tuple, set)):
                        for it in obj:
                            if _has_m_assets(it):
                                return True
                        return False
                except Exception:
                    return False
                return False

            gt_text = str(self.game_type_combo.currentText() if hasattr(self, 'game_type_combo') else "")
            gt = gt_text.lower().strip()
            proj = getattr(self, "current_project", None) or {}
            cfg = {}
            try:
                if isinstance(proj.get("game_config"), dict):
                    cfg = proj.get("game_config") or {}
            except Exception:
                cfg = {}
            gt2 = str(proj.get("game_type") or cfg.get("game_type") or "").lower().strip()
            fv = str(proj.get("force_variant") or cfg.get("force_variant") or "").lower().strip()
            mk = str(proj.get("variant_marker") or cfg.get("variant_marker") or "").lower().strip()

            is_m = (
                ("triệu phú" in gt) or ("trieu phu" in gt) or ("millionaire" in gt) or ("quiz_millionaire" in gt) or ("altp" in gt)
                or ("triệu phú" in gt2) or ("trieu phu" in gt2) or ("millionaire" in gt2) or ("quiz_millionaire" in gt2) or ("altp" in gt2)
                or (fv in ("millionaire", "quiz_millionaire", "wwbm", "altp_vn"))
                or ("millionaire" in mk) or ("altp" in mk)
                or _has_m_assets(cfg)
            )
            if is_m and hasattr(self, 'question_type_group_box') and self.question_type_group_box:
                try:
                    self.question_type_group_box.hide()
                except Exception:
                    pass
                try:
                    self.question_type_group_box.setEnabled(False)
                    self.question_type_group_box.setMaximumHeight(0)
                except Exception:
                    pass
                for key, btn in (getattr(self, "_question_type_buttons", {}) or {}).items():
                    if key != "multiple_choice":
                        btn.setVisible(False)
                        btn.setEnabled(False)
        except Exception:
            pass
    
    def load_question(self, question_data: dict):
        """Load question for editing"""
        # Guard the whole load: the setPlainText calls below emit textChanged,
        # and the smart parser / autosave must not treat that as user input.
        self._loading_question = True
        try:
            self._load_question_impl(question_data)
        finally:
            self._loading_question = False

    def _load_question_impl(self, question_data: dict):
        self.current_question = question_data
        try:
            project_question = self._get_current_project_question()
            if isinstance(project_question, dict):
                question_data = project_question
                self.current_question = project_question
        except Exception:
            pass
        self.current_mode = "question"
        self.stacked_widget.setCurrentIndex(0)
        self._fade_stack_page()
        
        # Set question type
        question_type = question_data.get("type", "multiple_choice")
        type_mapping = {
            "multiple_choice": 0,
            "true_false": 1,
            "fill_blank": 2,
            "matching": 3,
            "short_answer": 4
        }
        type_index = type_mapping.get(question_type, 0)
        
        # Check the appropriate radio button
        buttons = self.question_type_group.buttons()
        if type_index < len(buttons):
            buttons[type_index].setChecked(True)
            self.on_question_type_changed(buttons[type_index])
        
        # Set question content
        self.question_text.setPlainText(question_data.get("question", ""))
        self.explanation_text.setPlainText(question_data.get("explanation", ""))
        raw_imgs = question_data.get("images")
        if not raw_imgs:
            single = question_data.get("image")
            raw_imgs = [single] if single else []
        self.current_images = [self._normalize_image_input(str(x)) for x in raw_imgs if str(x).strip()]
        self.question_image_path.setText(self.current_images[0] if self.current_images else "")
        self._render_images_gallery()
        
        # Set question settings
        difficulty = question_data.get("difficulty", "Trung bình")
        try:
            index = self.difficulty_combo.findText(difficulty)
        except Exception:
            index = -1
        if index >= 0:
            try:
                self.difficulty_combo.setCurrentIndex(index)
            except Exception:
                pass
        
        try:
            self._is_adjusting_points = True
            self.question_time_spin.setValue(question_data.get("time_limit", 30))
            self.question_points_spin.setValue(question_data.get("points", 10))
        finally:
            self._is_adjusting_points = False
        
        tags = ", ".join(question_data.get("tags", []))
        self.question_tags.setText(tags)
        
        # Set type-specific content
        if question_type == "multiple_choice":
            options = question_data.get("options", [])
            if isinstance(options, dict):
                try:
                    ordered = []
                    for k in ["A", "B", "C", "D", "E", "F"]:
                        if k in options:
                            ordered.append(options.get(k))
                    if not ordered:
                        ordered = list(options.values())
                    options = ordered
                except Exception:
                    options = []
            if isinstance(options, str):
                try:
                    options = [s.strip() for s in options.splitlines() if s.strip()]
                except Exception:
                    options = []
            if not isinstance(options, list):
                options = []
            self.options_list.clear()
            if options and isinstance(options[0], dict):
                for option in options:
                    self.add_multiple_choice_option(
                        option.get("text", ""),
                        option.get("correct", False)
                    )
            else:
                ca = question_data.get("correct_answer", 0)
                correct_idx = 0
                if isinstance(ca, int):
                    correct_idx = ca
                else:
                    s = str(ca).strip().upper()
                    if len(s) == 1 and s in "ABCDEF":
                        correct_idx = ord(s) - ord('A')
                    elif s.isdigit():
                        try:
                            correct_idx = int(s)
                        except Exception:
                            correct_idx = 0
                for i, opt in enumerate(options):
                    self.add_multiple_choice_option(str(opt), i == correct_idx)
            self._update_compact_list_height(self.options_list, min_rows=4, max_rows=4)
        
        elif question_type == "true_false":
            stmts = question_data.get("statements")
            if isinstance(stmts, list) and stmts:
                self._set_tf_statements(stmts)
            else:
                self._use_tf_simple()
                correct_answer = question_data.get("correct_answer", False)
                try:
                    self.true_false_group.button(1 if bool(correct_answer) else 0).setChecked(True)
                except Exception:
                    pass
        
        elif question_type == "fill_blank":
            answers = question_data.get("answers", []) or question_data.get("correct_answers", [])
            self.fill_blank_answers.setPlainText("\n".join(answers))
            self.case_sensitive_check.setChecked(question_data.get("case_sensitive", False))
        
        elif question_type == "matching":
            pairs = question_data.get("pairs", [])
            self.matching_pairs_list.clear()
            for pair in pairs:
                self.add_matching_pair(
                    pair.get("left", ""),
                    pair.get("right", "")
                )
            self._update_compact_list_height(self.matching_pairs_list, min_rows=3, max_rows=4)
        
        elif question_type == "short_answer":
            answers = question_data.get("answers", [])
            self.short_answer_answers.setPlainText("\n".join(answers))
            self.answer_length_spin.setValue(question_data.get("max_length", 100))
    
    def load_game_config(self, game_config: dict):
        """Load game configuration"""
        gt_raw = game_config.get("game_type", "")
        gt_lower = str(gt_raw or "").strip().lower()
        fishing_markers = ("fishing", "fish", "câu cá", "cau ca", "bắt cá", "bat ca", "pesca", "pêche", "peche", "fischen", "angeln")
        millionaire_markers = ("millionaire", "triệu phú", "trieu phu", "altp", "millionnaire", "millonario", "millionär", "millionar")
        if any(token in gt_lower for token in fishing_markers):
            target_type = self._t("editor.left.game_type_fishing", "Fishing Game")
        elif any(token in gt_lower for token in millionaire_markers):
            target_type = self._t("editor.left.game_type_millionaire", "Who Wants to Be a Millionaire")
        else:
            target_type = self._t("editor.left.game_type_quiz", "Quiz Classic")
        try:
            index = self.game_type_combo.findText(target_type)
        except Exception:
            index = -1
        if index >= 0:
            try:
                self.game_type_combo.setCurrentIndex(index)
            except Exception:
                pass
            self.on_game_type_changed(target_type)
        else:
            self.on_game_type_changed(target_type)
        try:
            self._force_hide_question_type_if_millionaire()
        except Exception:
            pass
        
        # Set general settings
        self.time_limit_spin.setValue(int(game_config.get("question_time", game_config.get("time_limit", 30)) or 30))
        try:
            ap = bool(game_config.get("auto_points_enabled", True))
        except Exception:
            ap = True
        self.auto_points_check.setChecked(ap)
        self.total_points_spin.setValue(int(game_config.get("total_points", 100)))
        self.points_spin.setValue(int(game_config.get("points_per_question", 10)))
        try:
            # Sync mirror toggle in question settings if present
            if hasattr(self, 'question_auto_points_check'):
                self.question_auto_points_check.setChecked(ap)
                # Apply enable/disable to question points spin
                self.on_auto_points_toggled(ap)
        except Exception:
            pass
        self.show_correct_check.setChecked(game_config.get("show_correct_answer", True))
        self.randomize_check.setChecked(game_config.get("randomize_questions", True))
        
        # Set quiz settings
        quiz_settings = game_config.get("quiz_settings", {})
        self.num_options_spin.setValue(quiz_settings.get("num_options", 4))
        self.multiple_answers_check.setChecked(quiz_settings.get("allow_multiple_answers", False))
        self.show_progress_check.setChecked(quiz_settings.get("show_progress_bar", True))
        
        # Set fishing settings
        fishing_settings = game_config.get("fishing_settings", {})
        self.fish_speed_spin.setValue(fishing_settings.get("fish_speed", 5))
        self.fish_count_spin.setValue(fishing_settings.get("fish_count", 10))
        
        fish_size = fishing_settings.get("fish_size", "Vừa")
        size_index = self.fish_size_combo.findText(fish_size)
        if size_index >= 0:
            self.fish_size_combo.setCurrentIndex(size_index)
        
        self.cute_effects_check.setChecked(fishing_settings.get("cute_effects", False))
        
        # Luôn hiển thị nút xem trước bình thường
        try:
            if hasattr(self, "preview_btn"):
                self._restore_widget(self.preview_btn)
            if hasattr(self, "preview_config_btn"):
                self._restore_widget(self.preview_config_btn)
        except Exception:
            pass
    
    def show_game_config(self):
        """Show game configuration editor"""
        self.current_mode = "game_config"
        self.stacked_widget.setCurrentIndex(1)
        self._fade_stack_page()

    @Slot()
    def _do_hide_preview_buttons(self):
        # Giữ lại để tương thích, nhưng không thay đổi trạng thái nút nữa
        pass
 
    def hide_preview_buttons(self):
        """Hide preview buttons for millionaire game"""
        try:
            from PySide6.QtCore import Qt, QMetaObject, Slot
            # Ensure we have a dedicated slot method name for queued invoke
            # Invoke on UI thread by name (requires @Slot above)
            try:
                QMetaObject.invokeMethod(self, "_do_hide_preview_buttons", Qt.QueuedConnection)
            except Exception:
                try:
                    # Fallback direct call (already on UI thread)
                    self._do_hide_preview_buttons()
                except Exception:
                    pass
        except Exception:
            # Fallback direct minimize
            if hasattr(self, 'preview_btn'):
                self._minimize_widget(self.preview_btn)
            if hasattr(self, 'preview_config_btn'):
                self._minimize_widget(self.preview_config_btn)

"""
Nguyen-Thanh-Tan ¬_¬
"""
