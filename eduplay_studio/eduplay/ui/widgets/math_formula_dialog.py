"""Word-like formula dialog: a drawn template gallery plus a real equation.

The left pane is a gallery of *drawn* templates (fraction, radical, power, ...)
like Word's equation gallery.  Picking one inserts the structure into the
equation on the right, where the formula is rendered for real (MathLive): a
fraction has an actual bar with two empty boxes, a radical has an actual sign,
powers are raised, and empty slots show the familiar placeholder boxes.

The user types straight into the rendered formula, tabs between slots, and the
dialog returns portable LaTeX.  If the embedded renderer is unavailable the
dialog falls back to the pure-Qt structure editor, so formula entry always
works.
"""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from eduplay.ui.widgets.math_structure import StructureButton, StructureEditor


_TEXT = {
    "vi": {
        "title": "Chèn công thức",
        "subtitle": "Bấm một mẫu ở bên trái rồi gõ trực tiếp vào công thức — giống Equation Editor của Word.",
        "tab_math": "Toán học",
        "tab_chem": "Hóa học",
        "canvas": "Công thức",
        "latex": "LaTeX (tự sinh)",
        "hint": "Gõ 1/2 ra phân số • x^2 ra số mũ • sqrt ra căn • Tab sang ô kế tiếp",
        "insert": "Chèn",
        "cancel": "Hủy",
        "clear": "Xóa hết",
        "symbols": "Ký hiệu",
        "chem_symbols": "Ký hiệu phản ứng",
        "presets": "Công thức nhanh",
        "structure": "Mẫu công thức",
        "struct_frac_root": "Phân số & căn",
        "struct_powers": "Lũy thừa & chỉ số",
        "struct_ops": "Tổng & tích phân",
        "struct_brackets": "Dấu ngoặc",
        "struct_decorations": "Trang trí",
        "struct_chem_index": "Chỉ số",
        "tip_frac": "Phân số  a/b",
        "tip_sqrt": "Căn bậc hai  √x",
        "tip_root": "Căn bậc n  ⁿ√x",
        "tip_sup": "Số mũ  xⁿ",
        "tip_sub": "Chỉ số dưới  xₙ",
        "tip_supsub": "Vừa mũ vừa chỉ số",
        "tip_sum": "Tổng  ∑",
        "tip_prod": "Tích  ∏",
        "tip_int": "Tích phân  ∫",
        "tip_paren": "( )",
        "tip_bracket": "[ ]",
        "tip_abs": "| |",
        "tip_overline": "Gạch trên  x̄",
        "tip_widehat": "Góc  ABĈ",
        "tip_vec": "Vector  AB→",
        "tip_chem_sub": "Chỉ số dưới  H₂O",
        "tip_chem_sup": "Điện tích  H⁺",
        "tip_chem_supsub": "SO₄²⁻",
    },
    "en": {
        "title": "Insert formula",
        "subtitle": "Pick a template on the left, then type straight into the formula — like Word's equation editor.",
        "tab_math": "Math",
        "tab_chem": "Chemistry",
        "canvas": "Formula",
        "latex": "LaTeX (generated)",
        "hint": "Type 1/2 for a fraction • x^2 for a power • sqrt for a root • Tab to the next box",
        "insert": "Insert",
        "cancel": "Cancel",
        "clear": "Clear",
        "symbols": "Symbols",
        "chem_symbols": "Reaction symbols",
        "presets": "Quick formulas",
        "structure": "Templates",
        "struct_frac_root": "Fractions & roots",
        "struct_powers": "Powers & indices",
        "struct_ops": "Sums & integrals",
        "struct_brackets": "Brackets",
        "struct_decorations": "Decorations",
        "struct_chem_index": "Indices",
        "tip_frac": "Fraction  a/b",
        "tip_sqrt": "Square root  √x",
        "tip_root": "nth root  ⁿ√x",
        "tip_sup": "Superscript  xⁿ",
        "tip_sub": "Subscript  xₙ",
        "tip_supsub": "Superscript and subscript",
        "tip_sum": "Sum  ∑",
        "tip_prod": "Product  ∏",
        "tip_int": "Integral  ∫",
        "tip_paren": "( )",
        "tip_bracket": "[ ]",
        "tip_abs": "| |",
        "tip_overline": "Overline  x̄",
        "tip_widehat": "Angle  ABĈ",
        "tip_vec": "Vector  AB→",
        "tip_chem_sub": "Subscript  H₂O",
        "tip_chem_sup": "Charge  H⁺",
        "tip_chem_supsub": "SO₄²⁻",
    },
    "fr": {
        "title": "Insérer une formule",
        "subtitle": "Choisissez un modèle à gauche, puis saisissez directement la formule — comme l'éditeur d'équations de Word.",
        "tab_math": "Maths",
        "tab_chem": "Chimie",
        "canvas": "Formule",
        "latex": "LaTeX (généré)",
        "hint": "Tapez 1/2 pour une fraction • x^2 pour une puissance • sqrt pour une racine • Tab pour le champ suivant",
        "insert": "Insérer",
        "cancel": "Annuler",
        "clear": "Tout effacer",
        "symbols": "Symboles",
        "chem_symbols": "Symboles de réaction",
        "presets": "Formules rapides",
        "structure": "Modèles",
        "struct_frac_root": "Fractions et racines",
        "struct_powers": "Puissances et indices",
        "struct_ops": "Sommes et intégrales",
        "struct_brackets": "Parenthèses",
        "struct_decorations": "Décorations",
        "struct_chem_index": "Indices",
        "tip_frac": "Fraction  a/b",
        "tip_sqrt": "Racine carrée  √x",
        "tip_root": "Racine n-ième  ⁿ√x",
        "tip_sup": "Exposant  xⁿ",
        "tip_sub": "Indice  xₙ",
        "tip_supsub": "Exposant et indice",
        "tip_sum": "Somme  ∑",
        "tip_prod": "Produit  ∏",
        "tip_int": "Intégrale  ∫",
        "tip_paren": "( )",
        "tip_bracket": "[ ]",
        "tip_abs": "| |",
        "tip_overline": "Barre au-dessus  x̄",
        "tip_widehat": "Angle  ABĈ",
        "tip_vec": "Vecteur  AB→",
        "tip_chem_sub": "Indice  H₂O",
        "tip_chem_sup": "Charge  H⁺",
        "tip_chem_supsub": "SO₄²⁻",
    },
    "es": {
        "title": "Insertar fórmula",
        "subtitle": "Elige una plantilla a la izquierda y escribe directamente en la fórmula, como el editor de ecuaciones de Word.",
        "tab_math": "Matemáticas",
        "tab_chem": "Química",
        "canvas": "Fórmula",
        "latex": "LaTeX (generado)",
        "hint": "Escribe 1/2 para una fracción • x^2 para una potencia • sqrt para una raíz • Tab al siguiente cuadro",
        "insert": "Insertar",
        "cancel": "Cancelar",
        "clear": "Borrar todo",
        "symbols": "Símbolos",
        "chem_symbols": "Símbolos de reacción",
        "presets": "Fórmulas rápidas",
        "structure": "Plantillas",
        "struct_frac_root": "Fracciones y raíces",
        "struct_powers": "Potencias e índices",
        "struct_ops": "Sumas e integrales",
        "struct_brackets": "Paréntesis",
        "struct_decorations": "Decoraciones",
        "struct_chem_index": "Índices",
        "tip_frac": "Fracción  a/b",
        "tip_sqrt": "Raíz cuadrada  √x",
        "tip_root": "Raíz n-ésima  ⁿ√x",
        "tip_sup": "Superíndice  xⁿ",
        "tip_sub": "Subíndice  xₙ",
        "tip_supsub": "Superíndice y subíndice",
        "tip_sum": "Suma  ∑",
        "tip_prod": "Producto  ∏",
        "tip_int": "Integral  ∫",
        "tip_paren": "( )",
        "tip_bracket": "[ ]",
        "tip_abs": "| |",
        "tip_overline": "Barra superior  x̄",
        "tip_widehat": "Ángulo  ABĈ",
        "tip_vec": "Vector  AB→",
        "tip_chem_sub": "Subíndice  H₂O",
        "tip_chem_sup": "Carga  H⁺",
        "tip_chem_supsub": "SO₄²⁻",
    },
    "de": {
        "title": "Formel einfügen",
        "subtitle": "Wählen Sie links eine Vorlage und tippen Sie direkt in die Formel – wie im Formel-Editor von Word.",
        "tab_math": "Mathematik",
        "tab_chem": "Chemie",
        "canvas": "Formel",
        "latex": "LaTeX (erzeugt)",
        "hint": "1/2 für einen Bruch • x^2 für eine Potenz • sqrt für eine Wurzel • Tab zum nächsten Feld",
        "insert": "Einfügen",
        "cancel": "Abbrechen",
        "clear": "Alles löschen",
        "symbols": "Symbole",
        "chem_symbols": "Reaktionssymbole",
        "presets": "Schnellformeln",
        "structure": "Vorlagen",
        "struct_frac_root": "Brüche & Wurzeln",
        "struct_powers": "Potenzen & Indizes",
        "struct_ops": "Summen & Integrale",
        "struct_brackets": "Klammern",
        "struct_decorations": "Auszeichnungen",
        "struct_chem_index": "Indizes",
        "tip_frac": "Bruch  a/b",
        "tip_sqrt": "Quadratwurzel  √x",
        "tip_root": "n-te Wurzel  ⁿ√x",
        "tip_sup": "Hochgestellt  xⁿ",
        "tip_sub": "Tiefgestellt  xₙ",
        "tip_supsub": "Hoch- und tiefgestellt",
        "tip_sum": "Summe  ∑",
        "tip_prod": "Produkt  ∏",
        "tip_int": "Integral  ∫",
        "tip_paren": "( )",
        "tip_bracket": "[ ]",
        "tip_abs": "| |",
        "tip_overline": "Überstrich  x̄",
        "tip_widehat": "Winkel  ABĈ",
        "tip_vec": "Vektor  AB→",
        "tip_chem_sub": "Tiefgestellt  H₂O",
        "tip_chem_sup": "Ladung  H⁺",
        "tip_chem_supsub": "SO₄²⁻",
    },
}

# (group title key, [(kind, tooltip key), ...]) - kinds are drawn by
# StructureButton; the keys are resolved against _TEXT for the active language.
MATH_STRUCTURES = [
    (
        "struct_frac_root",
        [("frac", "tip_frac"), ("sqrt", "tip_sqrt"), ("root", "tip_root")],
    ),
    (
        "struct_powers",
        [("sup", "tip_sup"), ("sub", "tip_sub"), ("supsub", "tip_supsub")],
    ),
    (
        "struct_ops",
        [("sum", "tip_sum"), ("prod", "tip_prod"), ("int", "tip_int")],
    ),
    (
        "struct_brackets",
        [("paren", "tip_paren"), ("bracket", "tip_bracket"), ("abs", "tip_abs")],
    ),
    (
        "struct_decorations",
        [("overline", "tip_overline"), ("widehat", "tip_widehat"), ("vec", "tip_vec")],
    ),
]

CHEM_STRUCTURES = [
    (
        "struct_chem_index",
        [("sub", "tip_chem_sub"), ("sup", "tip_chem_sup"), ("supsub", "tip_chem_supsub")],
    ),
]

# (label, LaTeX snippet) - inserted as a ready-made structure
CHEM_PRESETS = [
    ("H₂O", r"\text{H}_2\text{O}"),
    ("CO₂", r"\text{CO}_2"),
    ("O₂", r"\text{O}_2"),
    ("H₂", r"\text{H}_2"),
    ("NaCl", r"\text{NaCl}"),
    ("H₂SO₄", r"\text{H}_2\text{SO}_4"),
    ("KMnO₄", r"\text{KMnO}_4"),
    ("Ca(OH)₂", r"\text{Ca(OH)}_2"),
    ("C₂H₅OH", r"\text{C}_2\text{H}_5\text{OH}"),
    ("CH₃COOH", r"\text{CH}_3\text{COOH}"),
    ("NaOH", r"\text{NaOH}"),
    ("Fe₂O₃", r"\text{Fe}_2\text{O}_3"),
]

MATH_SYMBOLS = ["±", "×", "÷", "≤", "≥", "≠", "≈", "≡", "π", "α", "β", "γ", "θ", "λ", "μ", "σ", "φ", "ω", "∞", "∈", "∪", "∩", "→", "⇒", "⇔", "∠", "△", "⊥", "°"]

CHEM_SYMBOLS = ["→", "⇌", "↑", "↓", " + ", "°", "(r)", "(l)", "(k)", "(dd)"]


def _detect_language() -> str:
    try:
        from eduplay.core.settings_manager import SettingsManager

        lang = str(SettingsManager().get_language() or "vi").lower()
    except Exception:
        lang = "vi"
    for code in ("vi", "en", "fr", "es", "de"):
        if lang.startswith(code):
            return code
    return "en"


def _is_dark_theme() -> bool:
    try:
        from eduplay.core.settings_manager import SettingsManager

        return str(SettingsManager().get_theme() or "").lower() == "dark"
    except Exception:
        return False


class MathFormulaDialog(QDialog):
    """Visual formula builder shared by every text input in the editor."""

    #: Set to ``False`` (tests/headless) to use the pure-Qt structure editor.
    use_web_editor = True
    #: Backwards compatible alias used by older tests.
    preview_enabled = True

    def __init__(self, parent=None, initial: str = ""):
        super().__init__(parent)
        self._lang = _detect_language()
        self._text = _TEXT.get(self._lang, _TEXT["en"])
        self._dark = _is_dark_theme()
        self._web = self._web_editor_enabled()

        self.setWindowTitle(self._text["title"])
        self.setModal(True)
        self.resize(980, 660)
        self.setMinimumSize(820, 560)
        self._build_ui(initial)
        self._apply_style()

    # ------------------------------------------------------------------ UI
    def _web_editor_enabled(self) -> bool:
        if not (self.use_web_editor and self.preview_enabled):
            return False
        try:
            from eduplay.ui.widgets.math_live import web_math_available

            return web_math_available()
        except Exception:
            return False

    def _make_editor(self) -> QWidget:
        if self._web:
            try:
                from eduplay.ui.widgets.math_live import MathLiveEditor

                editor = MathLiveEditor(dark=self._dark)
                if not editor.failed:
                    return editor
            except Exception:
                pass
        self._web = False
        # Khung soạn trong hộp thoại cũng theo font/cỡ người dùng đã chọn.
        try:
            from eduplay.core.settings_manager import SettingsManager
            _es = SettingsManager().get_editor_settings() or {}
            _pt = max(8.0, float(_es.get("font_size") or 12))
        except Exception:
            _pt = 14.0
        return StructureEditor(dark=self._dark, font_pt=_pt)

    def _build_ui(self, initial: str):
        root = QVBoxLayout(self)
        root.setContentsMargins(18, 16, 18, 14)
        root.setSpacing(10)

        title = QLabel(self._text["title"])
        title.setObjectName("formulaTitle")
        root.addWidget(title)
        subtitle = QLabel(self._text["subtitle"])
        subtitle.setObjectName("formulaSubtitle")
        subtitle.setWordWrap(True)
        root.addWidget(subtitle)

        body = QHBoxLayout()
        body.setSpacing(14)

        self.tabs = QTabWidget()
        self.tabs.setObjectName("formulaTabs")
        self.tabs.addTab(self._make_math_palette(), self._text["tab_math"])
        self.tabs.addTab(self._make_chem_palette(), self._text["tab_chem"])
        self.tabs.setMinimumWidth(330)
        body.addWidget(self.tabs, 5)

        side = QVBoxLayout()
        side.setSpacing(6)

        canvas_header = QHBoxLayout()
        canvas_label = QLabel(self._text["canvas"])
        canvas_label.setObjectName("formulaSection")
        canvas_header.addWidget(canvas_label)
        canvas_header.addStretch(1)
        self.clear_btn = QPushButton(self._text["clear"])
        self.clear_btn.setObjectName("formulaClear")
        self.clear_btn.setCursor(Qt.PointingHandCursor)
        self.clear_btn.clicked.connect(self._clear_canvas)
        canvas_header.addWidget(self.clear_btn)
        side.addLayout(canvas_header)

        self.page = QFrame()
        self.page.setObjectName("formulaPage")
        page_layout = QVBoxLayout(self.page)
        page_layout.setContentsMargins(10, 10, 10, 10)
        self.editor = self._make_editor()
        self.editor.setObjectName("formulaEditor")
        self.editor.setMinimumHeight(150)
        if hasattr(self.editor, "changed"):
            try:
                self.editor.changed.connect(self._on_editor_changed)
            except Exception:
                pass
        elif hasattr(self.editor, "changed_signal"):
            self.editor.changed_signal = self._on_editor_changed
        page_layout.addWidget(self.editor)
        side.addWidget(self.page, 1)

        hint = QLabel(self._text["hint"])
        hint.setObjectName("formulaHint")
        hint.setWordWrap(True)
        side.addWidget(hint)

        latex_row = QHBoxLayout()
        latex_row.setSpacing(8)
        latex_label = QLabel(self._text["latex"])
        latex_label.setObjectName("formulaGroup")
        latex_row.addWidget(latex_label)
        self.latex_view = QLineEdit()
        self.latex_view.setObjectName("formulaLatexView")
        self.latex_view.setReadOnly(True)
        self.latex_view.setPlaceholderText("\\frac{1}{2}")
        latex_row.addWidget(self.latex_view, 1)
        side.addLayout(latex_row)

        body.addLayout(side, 7)
        root.addLayout(body, 1)

        footer = QHBoxLayout()
        footer.setSpacing(8)
        footer.addStretch(1)
        self.cancel_btn = QPushButton(self._text["cancel"])
        self.cancel_btn.setObjectName("formulaCancel")
        self.cancel_btn.clicked.connect(self.reject)
        footer.addWidget(self.cancel_btn)
        self.insert_btn = QPushButton(self._text["insert"])
        self.insert_btn.setObjectName("formulaInsert")
        self.insert_btn.setDefault(True)
        self.insert_btn.clicked.connect(self.accept)
        footer.addWidget(self.insert_btn)
        root.addLayout(footer)

        if initial:
            self.set_formula(initial)
        self._refresh_latex_view()

    # ------------------------------------------------------------- palettes
    def _make_math_palette(self) -> QWidget:
        return self._make_palette(
            structures=MATH_STRUCTURES,
            symbol_title=self._text["symbols"],
            symbols=MATH_SYMBOLS,
            presets=None,
        )

    def _make_chem_palette(self) -> QWidget:
        return self._make_palette(
            structures=CHEM_STRUCTURES,
            symbol_title=self._text["chem_symbols"],
            symbols=CHEM_SYMBOLS,
            presets=CHEM_PRESETS,
        )

    def _make_palette(self, structures, symbol_title, symbols, presets=None) -> QWidget:
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        content = QWidget()
        content.setObjectName("formulaPalette")
        layout = QVBoxLayout(content)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(8)

        for group_title, items in structures:
            layout.addWidget(self._group_label(self._text.get(group_title, group_title)))
            grid = QGridLayout()
            grid.setContentsMargins(0, 0, 0, 0)
            grid.setHorizontalSpacing(6)
            grid.setVerticalSpacing(6)
            for index, (kind, tooltip) in enumerate(items):
                btn = StructureButton(kind, tooltip=self._text.get(tooltip, tooltip), dark=self._dark)
                btn.setObjectName("formulaStructure")
                btn.clicked.connect(lambda _checked=False, k=kind: self._apply_structure(k))
                grid.addWidget(btn, index // 3, index % 3)
            for column in range(3):
                grid.setColumnStretch(column, 1)
            wrapper = QWidget()
            wrapper.setLayout(grid)
            layout.addWidget(wrapper)

        if presets:
            layout.addWidget(self._group_label(self._text["presets"]))
            layout.addWidget(self._chip_grid([(label, ("preset", latex)) for label, latex in presets]))

        layout.addWidget(self._group_label(symbol_title))
        layout.addWidget(self._chip_grid([(label, ("symbol", label)) for label in symbols]))

        layout.addStretch(1)
        scroll.setWidget(content)
        return scroll

    def _group_label(self, text: str) -> QLabel:
        label = QLabel(text)
        label.setObjectName("formulaGroup")
        label.setWordWrap(True)
        return label

    def _chip_grid(self, entries) -> QWidget:
        grid = QGridLayout()
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setHorizontalSpacing(5)
        grid.setVerticalSpacing(5)
        columns = 4
        for index, (label, action) in enumerate(entries):
            chip = QPushButton(label)
            chip.setObjectName("formulaChip")
            chip.setCursor(Qt.PointingHandCursor)
            chip.setMinimumHeight(28)
            chip.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
            chip.clicked.connect(lambda _checked=False, a=action: self._on_chip(a))
            grid.addWidget(chip, index // columns, index % columns)
        for column in range(columns):
            grid.setColumnStretch(column, 1)
        wrapper = QWidget()
        wrapper.setLayout(grid)
        return wrapper

    # -------------------------------------------------------------- actions
    def _apply_structure(self, kind: str):
        self.editor.apply_kind(kind)
        self._on_editor_changed()

    def _on_chip(self, action):
        kind, value = action
        if kind == "symbol":
            self.editor.insert_symbol(value)
        else:
            self.editor.insert_snippet(value)
        self._on_editor_changed()

    def _clear_canvas(self):
        self.editor.clear()
        self.editor.focus_first()
        self._on_editor_changed()

    def _on_editor_changed(self, *_args):
        self._refresh_latex_view()

    def _refresh_latex_view(self):
        try:
            self.latex_view.setText(self.formula())
        except Exception:
            pass

    # ---------------------------------------------------------------- style
    def _apply_style(self):
        if self._dark:
            text = "#E5E7EB"
            muted = "#94A3B8"
            panel = "#141A28"
            card = "#1C2436"
            border = "#2B3346"
            chip = "#22304A"
            chip_hover = "#2C3D5C"
            page = "#1C2436"
        else:
            text = "#111827"
            muted = "#64748B"
            panel = "#FFFFFF"
            card = "#F8FAFC"
            border = "#E2E8F0"
            chip = "#F1F5F9"
            chip_hover = "#E0E7FF"
            page = "#FFFFFF"
        self.setStyleSheet(
            f"""
            QDialog {{ background-color: {panel}; }}
            QLabel#formulaTitle {{ color: {text}; font-size: 17px; font-weight: 800; }}
            QLabel#formulaSubtitle {{ color: {muted}; font-size: 12px; }}
            QLabel#formulaSection {{ color: {text}; font-size: 12px; font-weight: 700; }}
            QLabel#formulaGroup {{ color: {muted}; font-size: 11px; font-weight: 700; }}
            QLabel#formulaHint {{ color: {muted}; font-size: 11px; }}
            QFrame#formulaPage {{
                background-color: {page};
                border: 1px solid {border};
                border-radius: 10px;
            }}
            QTabWidget::pane {{
                border: 1px solid {border};
                border-radius: 10px;
                background-color: {card};
            }}
            QTabBar::tab {{
                background: transparent;
                color: {muted};
                padding: 7px 16px;
                font-weight: 700;
                font-size: 12px;
            }}
            QTabBar::tab:selected {{ color: {text}; border-bottom: 2px solid #10B981; }}
            QWidget#formulaPalette {{ background-color: {card}; }}
            QPushButton#formulaChip {{
                background-color: {chip};
                color: {text};
                border: 1px solid {border};
                border-radius: 7px;
                padding: 3px 6px;
                font-size: 13px;
                font-weight: 600;
            }}
            QPushButton#formulaChip:hover {{ background-color: {chip_hover}; border-color: #A5B4FC; }}
            QPushButton#formulaClear {{
                background-color: transparent;
                color: {muted};
                border: 1px solid {border};
                border-radius: 7px;
                padding: 3px 10px;
                font-size: 11px;
            }}
            QPushButton#formulaClear:hover {{ background-color: {chip_hover}; color: {text}; }}
            QLineEdit#formulaLatexView {{
                background-color: {card};
                color: {muted};
                border: 1px solid {border};
                border-radius: 7px;
                padding: 5px 8px;
                font-family: Consolas, monospace;
                font-size: 11px;
            }}
            QPushButton#formulaInsert {{
                background-color: #10B981;
                color: #FFFFFF;
                border: none;
                border-radius: 8px;
                padding: 9px 22px;
                font-weight: 700;
            }}
            QPushButton#formulaInsert:hover {{ background-color: #0EA371; }}
            QPushButton#formulaCancel {{
                background-color: transparent;
                color: {text};
                border: 1px solid {border};
                border-radius: 8px;
                padding: 9px 18px;
            }}
            QPushButton#formulaCancel:hover {{ background-color: {chip_hover}; }}
            """
        )

    def showEvent(self, event):
        super().showEvent(event)
        try:
            self.editor.focus_first()
        except Exception:
            pass
        self._refresh_latex_view()

    # ------------------------------------------------------------- public
    def formula(self) -> str:
        try:
            return self.editor.latex().strip()
        except Exception:
            return ""

    def set_formula(self, text: str):
        try:
            self.editor.set_latex(str(text or ""))
            self._refresh_latex_view()
        except Exception:
            pass

    @classmethod
    def get_formula(cls, parent=None, initial: str = "") -> str:
        """Show the dialog and return the formula, or ``""`` when cancelled."""
        try:
            dlg = cls(parent=parent, initial=initial)
        except Exception:
            return ""
        try:
            if dlg.exec() == QDialog.Accepted:
                return dlg.formula()
        finally:
            try:
                dlg.deleteLater()
            except Exception:
                pass
        return ""


__all__ = ["MathFormulaDialog", "MATH_STRUCTURES", "CHEM_STRUCTURES", "CHEM_PRESETS"]
