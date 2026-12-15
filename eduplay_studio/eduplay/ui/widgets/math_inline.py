"""Inline (in-place) formula entry inside the normal text boxes.

Word-like behaviour: click âˆ‘ and an equation appears *right where the caret is*;
type into its boxes (Tab moves to the next box), click elsewhere and it collapses
into a compact rendered formula.  Double-click a formula to edit it again.

Everything stays inside the same text box â€” no dialog, no popover.  The stored
value is still plain LaTeX (``\\frac{3}{2}``), so imports, exports, game
templates and the offline KaTeX renderer keep working unchanged.
"""

from __future__ import annotations

import re

from PySide6.QtCore import QEvent, QPoint, QSize, QSizeF, Qt, QTimer, QUrl, Signal, QRect
from PySide6.QtGui import (
    QColor,
    QPainter,
    QPen,
    QPixmap,
    QTextCharFormat,
    QTextCursor,
    QTextDocument,
    QTextImageFormat,
    QTextOption,
)
from PySide6.QtWidgets import (
    QApplication,
    QFrame,
    QSizePolicy,
    QTextEdit,
)


#: Prefix for the in-document image resource names that hold formulas.
FORMULA_URL_PREFIX = "eduplay-formula:"
OBJECT_CHAR = "\uFFFC"

#: Inline formula font size (points).
INLINE_FONT_PT = 14.0

#: Viền hở hai bên khung soạn để khung không chạm chữ kế bên (px).
_INLINE_EDIT_GAP_PX = 6.0

#: Render formulas at this multiple of the target resolution and let Qt scale
#: them down.  Without it the two strokes of "=" merged into a single dash in
#: the rendered (view-mode) image on some displays.
FORMULA_SUPERSAMPLE = 3.0

#: Minimum rendered size so an empty formula is still clickable.
MIN_W = 26
MIN_H = 26


# --------------------------------------------------------------------------
# LaTeX run scanner (Python port of the JavaScript one used by the games)
# --------------------------------------------------------------------------
_LATEX_COMMANDS = {
    "frac", "dfrac", "tfrac", "cfrac", "sqrt", "sum", "prod", "coprod", "int",
    "iint", "iiint", "oint", "lim", "log", "ln", "lg", "exp", "sin", "cos",
    "tan", "cot", "sec", "csc", "arcsin", "arccos", "arctan", "sinh", "cosh",
    "tanh", "det", "gcd", "mod", "bmod", "alpha", "beta", "gamma", "delta",
    "epsilon", "varepsilon", "zeta", "eta", "theta", "vartheta", "iota",
    "kappa", "lambda", "mu", "nu", "xi", "omicron", "pi", "varpi", "rho",
    "varrho", "sigma", "varsigma", "tau", "upsilon", "phi", "varphi", "chi",
    "psi", "omega", "Gamma", "Delta", "Theta", "Lambda", "Xi", "Pi", "Sigma",
    "Upsilon", "Phi", "Psi", "Omega", "infty", "pm", "mp", "times", "div",
    "cdot", "ast", "star", "circ", "bullet", "oplus", "otimes", "odot", "leq",
    "le", "geq", "ge", "neq", "ne", "approx", "equiv", "sim", "simeq", "cong",
    "propto", "ll", "gg", "subset", "supset", "subseteq", "supseteq",
    "subsetneq", "supsetneq", "in", "notin", "ni", "cup", "cap", "setminus",
    "emptyset", "varnothing", "forall", "exists", "nexists", "partial", "nabla",
    "perp", "parallel", "angle", "triangle", "degree", "measuredangle",
    "because", "therefore", "to", "gets", "mapsto", "rightarrow", "leftarrow",
    "leftrightarrow", "Rightarrow", "Leftarrow", "Leftrightarrow",
    "longrightarrow", "longleftarrow", "implies", "iff", "uparrow", "downarrow",
    "updownarrow", "rightleftharpoons", "leftrightharpoons", "xrightarrow",
    "xleftarrow", "overrightarrow", "overleftarrow", "vec", "hat", "bar",
    "overline", "underline", "widehat", "widetilde", "overbrace", "underbrace",
    "text", "textrm", "textbf", "textit", "textup", "mathrm", "mathbf", "mathit",
    "mathbb", "mathcal", "mathfrak", "operatorname", "left", "right", "quad",
    "qquad", "hspace", "space", "begin", "end", "boxed", "overset", "underset",
    "stackrel", "binom", "choose", "ldots", "cdots", "dots", "vdots", "ddots",
    "prime", "percent", "dollar", "amp", "lbrace", "rbrace", "langle", "rangle",
    "lfloor", "rfloor", "lceil", "rceil", "mid", "nmid", "leqslant", "geqslant",
    "lt", "gt",
}

_COMMAND_RE = re.compile(r"\\[A-Za-z]{2,}")
# Nhận diện cả mũ/chỉ số trần (x^2, a_1 - dạng AI hay viết) và có ngoặc (x^{2}).
_SCRIPT_RE = re.compile(r"[\^_]")
_MATH_CHAR_RE = re.compile(
    r"[\x20-\x7E\u00B0\u00B1\u00D7\u00F7\u0370-\u03FF\u2070-\u209F"
    r"\u2190-\u21FF\u2200-\u22FF]"
)
_LETTER_RE = re.compile(r"[A-Za-z\u00C0-\u024F\u1E00-\u1EFF]")
_SPACE_RE = re.compile(r"\s")
_LETTER_RUN_START_RE = re.compile(r"[A-Za-z0-9)\]]")

# Các ký tự có dấu tiếng Việt: không bao giờ là công thức toán.
_VIET_RUN_RE = re.compile(r"[\u00C0-\u024F\u1E00-\u1EFF]")
#: Nhóm \text{...} cho phép chứa chữ có dấu (đơn vị, chú thích trong công thức).
_TEXT_GROUP_RE = re.compile(
    r"\\(?:text|textrm|textbf|textit|textup|mathrm|mathbf|mathit)\{[^{}]*}"
)
#: snake_case / tên biến dài (>3 chữ ở cả hai bên dấu gạch dưới) là văn bản,
#: không phải chỉ số toán (a_i, x_n vẫn là công thức).
_SNAKE_WORD_RE = re.compile(r"[A-Za-z]{3,}_[A-Za-z]{3,}")


def _run_is_mathlike(segment: str) -> bool:
    """Loại bỏ đoạn bị nhầm là công thức (chữ Việt, snake_case...)."""
    segment = str(segment or "").strip()
    if not segment:
        return False
    stripped = _TEXT_GROUP_RE.sub("", segment)
    if _VIET_RUN_RE.search(stripped):
        return False
    if _SNAKE_WORD_RE.search(stripped):
        return False
    return True


def _trim_unbalanced_bracket(text: str, start: int, end: int) -> int:
    """Cắt dấu mở ngoặc thừa ở cuối run (vd 'x^2 + 2 = a (' -> bỏ '(')."""
    while end > start:
        ch = text[end - 1]
        if ch in "([":
            opens = text[start:end].count(ch)
            closes = text[start:end].count(")" if ch == "(" else "]")
            if opens > closes:
                end -= 1
                continue
        break
    return end


def _strip_math_delimiters(text: str, start: int, end: int) -> tuple[int, int]:
    """Bỏ bọc $...$ hay \\(...\\) quanh run (AI hay viết thế này)."""
    changed = True
    while changed and end - start > 2:
        changed = False
        seg = text[start:end]
        if seg.startswith("$") and seg.endswith("$") and "$" not in seg[1:-1]:
            start += 1
            end -= 1
            changed = True
            continue
        if seg.startswith("\\(") and seg.endswith("\\"):
            start += 2
            end -= 2
            changed = True
            continue
    return start, end


def sanitize_render_latex(latex: str) -> str:
    """Làm sạch LaTeX CHỈ cho khâu render (không đổi text lưu).

    Nhóm mũ/chỉ số rỗng (``x^{}``, ``1_{}``) - thường đến từ mẫu soạn chưa
    điền đủ - bị render thành ô vuông trống rất xấu. Khi render ta bỏ hẳn
    dấu ^/_ rỗng đi; bản lưu vẫn giữ nguyên để sửa tiếp được.
    """
    text = str(latex or "")
    text = re.sub(r"[\^_]\{\s*}", "", text)
    text = re.sub(r"[\^_](?=\s|$)", "", text)
    return text


#: Bảng chuẩn hoá ký tự Unicode sang LaTeX cho nội dung do AI tạo.
_UNICODE_MATH_MAP = {
    "²": "^{2}", "³": "^{3}", "¹": "^{1}", "⁰": "^{0}", "⁴": "^{4}",
    "⁵": "^{5}", "⁶": "^{6}", "⁷": "^{7}", "⁸": "^{8}", "⁹": "^{9}",
    "₀": "_{0}", "₁": "_{1}", "₂": "_{2}", "₃": "_{3}", "₄": "_{4}",
    "₅": "_{5}", "₆": "_{6}", "₇": "_{7}", "₈": "_{8}", "₉": "_{9}",
    "½": r"\frac{1}{2}", "⅓": r"\frac{1}{3}", "⅔": r"\frac{2}{3}",
    "¼": r"\frac{1}{4}", "¾": r"\frac{3}{4}", "⅕": r"\frac{1}{5}",
    "⅖": r"\frac{2}{5}", "⅗": r"\frac{3}{5}", "⅘": r"\frac{4}{5}",
    "⅙": r"\frac{1}{6}", "⅚": r"\frac{5}{6}", "⅛": r"\frac{1}{8}",
    "⅜": r"\frac{3}{8}", "⅝": r"\frac{5}{8}", "⅞": r"\frac{7}{8}",
    "√": r"\sqrt", "∞": r"\infty", "π": r"\pi", "α": r"\alpha",
    "β": r"\beta", "γ": r"\gamma", "Δ": r"\Delta", "θ": r"\theta",
    "λ": r"\lambda", "μ": r"\mu", "∑": r"\sum", "∏": r"\prod",
    "°": r"^{\circ}", "±": r"\pm", "×": r"\times", "÷": r"\div",
    "≤": r"\le", "≥": r"\ge", "≠": r"\ne", "≈": r"\approx",
    "∈": r"\in", "∉": r"\notin", "∪": r"\cup", "∩": r"\cap",
    "⊂": r"\subset", "⊃": r"\supset", "∅": r"\varnothing",
    "→": r"\rightarrow", "←": r"\leftarrow", "⇒": r"\Rightarrow",
    "⇔": r"\Leftrightarrow", "∙": r"\cdot", "·": r"\cdot",
    "−": "-", "Γ": r"\Gamma", "Θ": r"\Theta", "Λ": r"\Lambda",
    "Ξ": r"\Xi", "Π": r"\Pi", "Σ": r"\Sigma", "Φ": r"\Phi",
    "Ψ": r"\Psi", "Ω": r"\Omega", "ε": r"\varepsilon", "δ": r"\delta",
    "σ": r"\sigma", "τ": r"\tau", "φ": r"\varphi", "ω": r"\omega",
    "ρ": r"\rho", "η": r"\eta", "ζ": r"\zeta", "ν": r"\nu", "ξ": r"\xi",
    "∫": r"\int",
}


def normalize_math_text(text: str) -> str:
    """Chuẩn hoá ký hiệu Unicode sang LaTeX để mọi công thức render được.

    AI hay viết ``x²``, ``√2``, ``½``, ``≥`` - chuỗi này giữ nguyên không
    render được. Chuyển về LaTeX thuần (``x^{2}``, ``\\sqrt{2}``...) để vào
    editor là thành công thức như Word.
    """
    text = str(text or "")
    if not text:
        return text
    # Fix 2026-12-15: chỉ bỏ qua phần MAP KÝ TỰ, KHÔNG return sớm — các bước
    # sửa cú pháp (mũ ngoặc tròn, \frac(a)(b), mũ rỗng…) phải chạy cho MỌI
    # text, kể cả ASCII thuần như "x^(-2) + 5".
    if any(ch in _UNICODE_MATH_MAP for ch in text):
        out = []
        for ch in text:
            rep = _UNICODE_MATH_MAP.get(ch)
            out.append(rep if rep is not None else ch)
        text = "".join(out)
    # √2 / √(x+1) -> \sqrt{2} / \sqrt{x+1}
    text = re.sub(r"\\sqrt\s*\(([^()]+)\)", r"\\sqrt{\1}", text)
    text = re.sub(r"\\sqrt\s*([^\s()\\]+)", r"\\sqrt{\1}", text)
    # Fix 2026-12-15: AI hay viết mũ/chỉ số bằng NGOẶC TRÒN (x^(-2), a_(n+1),
    # \frac(3)(2)) → parser chỉ nhận {} nên render vỡ: x thành ô mũ rỗng,
    # phần "(-2) + 5" chưng hưng thành chữ. Đổi hết về ngoặc nhọn.
    text = re.sub(r"\^\s*\(([^()]*)\)", r"^{\1}", text)
    text = re.sub(r"_\s*\(([^()]*)\)", r"_{\1}", text)
    text = re.sub(r"\\frac\s*\(([^()]*)\)\s*\(([^()]*)\)", r"\\frac{\1}{\2}", text)
    # mũ/chỉ số 1 ký tự không có ngoặc (x^2, x^n) → bọc lại cho ổn định
    text = re.sub(r"\^\s*([0-9A-Za-z])(?![0-9A-Za-z{])", r"^{\1}", text)
    text = re.sub(r"_\s*([0-9A-Za-z])(?![0-9A-Za-z{])", r"_{\1}", text)
    # bỏ nhóm mũ/chỉ số rỗng
    text = re.sub(r"[\^_]\{\s*}", "", text)
    return text


#: Các trường câu hỏi cần chuẩn hoá công thức (do AI tạo/import).
_QUESTION_TEXT_FIELDS = ("question", "explanation", "prompt", "content", "text",
                         "title", "cau_hoi", "question_text")
_QUESTION_LIST_FIELDS = ("options", "answers", "choices", "items", "pairs")


def apply_math_normalization(question: dict) -> dict:
    """Chuẩn hoá ký hiệu Unicode (x², √2, ½...) thành LaTeX trong 1 câu hỏi.

    Áp cho mọi trường văn bản của câu hỏi do AI trả về để công thức luôn
    render được trong editor. Không đụng vào các trường khác.
    """
    if not isinstance(question, dict):
        return question
    q2 = dict(question)
    for key in _QUESTION_TEXT_FIELDS:
        if key in q2 and isinstance(q2[key], str):
            q2[key] = normalize_math_text(q2[key])
    for key in _QUESTION_LIST_FIELDS:
        val = q2.get(key)
        if isinstance(val, list):
            fixed = []
            for entry in val:
                if isinstance(entry, str):
                    fixed.append(normalize_math_text(entry))
                elif isinstance(entry, dict):
                    fixed.append(apply_math_normalization(entry))
                else:
                    fixed.append(entry)
            q2[key] = fixed
    return q2


def find_latex_runs(text: str) -> list[tuple[int, int]]:
    """Return ``(start, end)`` spans of LaTeX inside running text."""
    text = str(text or "")
    if not text or ("\\" not in text and not _SCRIPT_RE.search(text)):
        return []

    candidates: list[int] = []
    for match in _COMMAND_RE.finditer(text):
        if match.group(0)[1:] in _LATEX_COMMANDS:
            candidates.append(match.start())
    for match in _SCRIPT_RE.finditer(text):
        start = match.start()
        if start > 0 and _LETTER_RUN_START_RE.match(text[start - 1]):
            start -= 1
        candidates.append(start)
    candidates.sort()

    runs: list[tuple[int, int]] = []
    for start in candidates:
        # Pull in a leading coefficient / operator glued to the formula so
        # "3x^{2}" is one image instead of "3" + "x^{2}".
        prev_end = runs[-1][1] if runs else 0
        while (
            start > prev_end
            and not _SPACE_RE.match(text[start - 1])
            and _MATH_CHAR_RE.match(text[start - 1])
        ):
            start -= 1
        if runs and start < runs[-1][1]:
            continue
        end = start
        depth = 0
        i = start
        length = len(text)
        while i < length:
            ch = text[i]
            if ch in "\r\n":
                # Formulas never continue across lines (answer fields are
                # multi-line: one formula per line).
                break
            if depth > 0:
                if ch == "{":
                    depth += 1
                elif ch == "}":
                    depth -= 1
                i += 1
                end = i
                continue
            if ch == "{":
                depth = 1
                i += 1
                end = i
                continue
            if _SPACE_RE.match(ch):
                j = i
                crossed_line = False
                while j < length and _SPACE_RE.match(text[j]):
                    if text[j] in "\r\n":
                        crossed_line = True
                        break
                    j += 1
                if crossed_line or j >= length:
                    break
                nxt = text[j]
                if nxt == "\\":
                    i = j
                    end = i
                    continue
                if not _MATH_CHAR_RE.match(nxt):
                    break
                if _LETTER_RE.match(nxt):
                    k = j
                    while k < length and _LETTER_RE.match(text[k]):
                        k += 1
                    if (k - j) > 1 and text[j - 1] != "\\":
                        break
                i = j
                end = i
                continue
            if not _MATH_CHAR_RE.match(ch):
                break
            if _LETTER_RE.match(ch):
                # Consume the whole letter run: variables are often glued to
                # each other inside one formula ("x^{2}yz^{3}").
                w = i
                while w < length and _LETTER_RE.match(text[w]):
                    w += 1
                i = w
                end = i
                continue
            i += 1
            end = i
        while end > start and _SPACE_RE.match(text[end - 1]):
            end -= 1
        end = _trim_unbalanced_bracket(text, start, end)
        if end > start:
            runs.append((start, end))
    # Bóc bọc $...$ / \(...\) và loại run không phải công thức (chữ Việt...).
    cleaned: list[tuple[int, int]] = []
    for start, end in runs:
        s2, e2 = _strip_math_delimiters(text, start, end)
        if e2 <= s2 or not _run_is_mathlike(text[s2:e2]):
            continue
        cleaned.append((s2, e2))
    return cleaned


def _balanced(latex: str) -> bool:
    depth = 0
    for ch in str(latex or ""):
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth < 0:
                return False
    return depth == 0


def latex_span_at(text: str, index: int) -> tuple[int, int] | None:
    """Return the LaTeX span that contains *index* (or None)."""
    for start, end in find_latex_runs(text):
        if start <= index < end:
            return start, end
    return None


# --------------------------------------------------------------------------
# Rendering a formula to a transparent pixmap
# --------------------------------------------------------------------------
_PIXMAP_CACHE: dict[tuple[str, bool], QPixmap] = {}
_CACHE_LIMIT = 240


def _app():
    return QApplication.instance()


def _render_pixmap(latex: str, dark: bool, scale: float = 1.0, pt: float = 0.0) -> QPixmap:
    """Typeset ``latex`` like Word: direct tree drawing with real glyph metrics.

    (Rendering the editable widget tree instead dropped glyphs whose box was
    being edited and spaced every token out, so the display image is now drawn
    straight from the parse tree - same source the editor edits.)
    """
    try:
        from eduplay.ui.widgets.math_structure import render_tree_pixmap

        scale = max(1.0, float(scale or 1.0))
        pixmap = render_tree_pixmap(
            sanitize_render_latex(latex), dark=bool(dark), pt=(pt or INLINE_FONT_PT), dpr=scale
        )
        if not pixmap.isNull():
            return pixmap
    except Exception:
        pass
    return QPixmap()


def formula_pixmap(latex: str, dark: bool = False, scale: float | None = None, pt: float | None = None) -> QPixmap:
    """Cached transparent pixmap for *latex* (rendered with the Qt engine).

    ``scale`` = số lần lấy mẫu so với *kích cỡ pixel thật* của màn hình nơi
    pixmap sẽ được vẽ.  Truyền ``None`` để dùng FORMULA_SUPERSAMPLE (mặc định
    cho nơi vẽ 1:1).  Key cache gồm cả scale vì cùng một công thức có thể được
    render ở mật độ khác nhau trên màn hình scaling khác nhau.
    """
    try:
        scale = max(1.0, float(FORMULA_SUPERSAMPLE if scale is None else float(scale or 1.0)))
    except Exception:
        scale = FORMULA_SUPERSAMPLE
    pt = max(8.0, float(pt)) if pt else float(INLINE_FONT_PT)
    key = (str(latex or ""), bool(dark), round(scale, 2), round(pt, 1))
    cached = _PIXMAP_CACHE.get(key)
    if cached is not None:
        return cached
    pixmap = _render_pixmap(key[0], key[1], key[2], key[3])
    if not pixmap.isNull():
        pixmap = _pad_pixmap(pixmap, 3, 1)
    if len(_PIXMAP_CACHE) >= _CACHE_LIMIT:
        _PIXMAP_CACHE.clear()
    _PIXMAP_CACHE[key] = pixmap
    return pixmap


def _pad_pixmap(pixmap: QPixmap, pad_x: int, pad_y: int) -> QPixmap:
    """Add transparent padding (logical px) so formulas do not touch the
    neighbouring text.  The pixmap's device pixel ratio is preserved."""
    try:
        from PySide6.QtGui import QPainter

        dpr = float(pixmap.devicePixelRatio() or 1.0)
        px = max(1, int(round(pad_x * dpr)))
        py = max(1, int(round(pad_y * dpr)))
        padded = QPixmap(
            pixmap.width() + 2 * px, pixmap.height() + 2 * py
        )
        padded.setDevicePixelRatio(dpr)
        padded.fill(Qt.GlobalColor.transparent)
        painter = QPainter(padded)
        painter.drawPixmap(pad_x, pad_y, pixmap)
        painter.end()
        return padded
    except Exception:
        return pixmap


def clear_formula_cache() -> None:
    _PIXMAP_CACHE.clear()


# --------------------------------------------------------------------------
# The text editor with inline formulas
# --------------------------------------------------------------------------

class MathTextEdit(QTextEdit):
    """``QTextEdit`` that renders LaTeX inline and edits it in place."""

    height_changed = Signal()

    MIN_H = 34
    MAX_H = 140
    VERT_PADDING = 10

    def __init__(
        self,
        parent=None,
        min_height=None,
        max_height=None,
        dark=False,
        auto_height=True,
        flat=False,
    ):
        super().__init__(parent)
        self._dark = bool(dark)
        self._min_h = int(min_height if min_height is not None else self.MIN_H)
        self._max_h = int(max_height if max_height is not None else self.MAX_H)
        self._auto_height = bool(auto_height)

        self._formulas: dict[str, str] = {}
        self._next_id = 0
        self._edit_widget = None
        self._edit_pos = -1
        self._edit_original = ""
        self._edit_name = ""
        self._edit_format = None
        self._edit_rect = QRect()
        self._edit_widget_pos = None
        self._edit_original_height = None
        self._edit_original_width = None
        self._edit_anchor_y = None
        self._edit_anchor_mode = "bottom"
        self._busy = False
        self._setting_text = False
        self._setting_text_value = ""
        self._pending_text = None

        self.setAcceptRichText(False)
        if flat:
            # The surrounding row paints the frame/border (like the old
            # QPlainTextEdit option editors did).
            self.setFrameShape(QFrame.NoFrame)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.setLineWrapMode(QTextEdit.LineWrapMode.WidgetWidth)
        self.setWordWrapMode(QTextOption.WrapAtWordBoundaryOrAnywhere)
        try:
            self.setTabChangesFocus(False)
        except Exception:
            pass
        try:
            self.document().documentLayout().documentSizeChanged.connect(
                self._auto_fit_height
            )
        except Exception:
            pass
        self.textChanged.connect(self._on_text_changed)
        try:
            # Keep the in-place editor glued to its formula while scrolling.
            self.verticalScrollBar().valueChanged.connect(self._position_edit_widget)
        except Exception:
            pass
        if self._auto_height:
            self.setFixedHeight(self._min_h)
        else:
            self.setMinimumHeight(self._min_h)

    # ------------------------------------------------------------- appearance
    def set_dark(self, dark: bool) -> None:
        dark = bool(dark)
        if dark == self._dark:
            return
        self._dark = dark
        for name, latex in list(self._formulas.items()):
            self._assign_resource(name, latex)  # None khi render lỗi: giữ nguyên ảnh cũ
        self._refresh_images()
        self.viewport().update()

    def _refresh_images(self):
        try:
            self.document().markContentsDirty(0, self.document().characterCount())
        except Exception:
            pass
        self.viewport().update()

    # ------------------------------------------------------------- Qt helpers
    def toPlainText(self):  # noqa: N802 (Qt API)
        return self.latex_text()

    def setPlainText(self, text):  # noqa: N802 (Qt API)
        self.set_text(text)

    def setText(self, text):  # noqa: N802 (Qt API)
        self.set_text(text)

    def text(self):
        return self.latex_text()

    # ------------------------------------------------------------- height
    def refresh_height(self):
        self._auto_fit_height()

    def _measure_width(self):
        cm = self.contentsMargins()
        width = int(self.viewport().width()) - int(cm.left() + cm.right())
        if width <= 0:
            width = max(int(self.width()) - int(cm.left() + cm.right()), 40)
        return max(width, 40)

    def _desired_height(self):
        try:
            doc = self.document()
            margins = self.contentsMargins()
            # Prefer the *live* document height because it contains the real
            # formula images; a plain-text estimate only sees the stored LaTeX
            # (one short line) and would clip a tall fraction once the inline
            # editor closed (fraction bar / "=" disappearing in view mode).
            live = int(doc.size().height())
            tmp = QTextDocument()
            tmp.setDefaultFont(doc.defaultFont())
            tmp.setDocumentMargin(doc.documentMargin())
            tmp.setPlainText(self.latex_text())
            tmp.setTextWidth(self._measure_width())
            estimate = int(tmp.size().height())
            height = (
                max(live, estimate)
                + int(margins.top() + margins.bottom())
                + self.VERT_PADDING
            )
        except Exception:
            height = self._min_h
        return max(self._min_h, min(int(height), self._max_h))

    def _auto_fit_height(self, *_args):
        if not self._auto_height or self.width() < 40:
            return
        try:
            new_h = self._desired_height()
            if int(self.height()) != int(new_h):
                self.setFixedHeight(new_h)
                self.height_changed.emit()
        except Exception:
            pass

    def resizeEvent(self, event):  # noqa: N802
        super().resizeEvent(event)
        QTimer.singleShot(0, self._auto_fit_height)
        QTimer.singleShot(0, self._position_edit_widget)

    # ------------------------------------------------------------- serialise
    def latex_text(self) -> str:
        """The document as stored text (LaTeX kept for every formula)."""
        doc = self.document()
        parts: list[str] = []
        block = doc.firstBlock()
        first = True
        while block.isValid():
            if not first:
                parts.append("\n")
            first = False
            iterator = block.begin()
            while not iterator.atEnd():
                fragment = iterator.fragment()
                if fragment.isValid():
                    fmt = fragment.charFormat()
                    if fmt.isImageFormat():
                        name = QTextImageFormat(fmt).name()
                        parts.append(self._formulas.get(name, ""))
                    else:
                        parts.append(fragment.text())
                iterator += 1
            block = block.next()
        return "".join(parts)

    # ------------------------------------------------------------- filling
    def set_text(self, text) -> None:
        text = str(text or "")
        if self._setting_text:
            # ``textChanged`` handlers (smart-parse, autosave, preview) can ask
            # for a reload while the document is still being built.  Letting
            # that nested call clear/reinsert the document duplicated the
            # formula images, so only remember the newest request and apply it
            # once the current load is finished.
            if text != self._setting_text_value:
                self._pending_text = text
            return
        if text == self.latex_text() and self._edit_widget is None:
            # Already showing exactly this content.  Rebuilding it would
            # recreate every formula image for nothing.
            return
        self._cancel_inline_edit()
        self._busy = True
        self._setting_text = True
        self._setting_text_value = text
        try:
            self.document().clear()
            self._formulas.clear()
            self._next_id = 0
            self._insert_mixed(text)
            cursor = self.textCursor()
            cursor.movePosition(QTextCursor.MoveOperation.Start)
            self.setTextCursor(cursor)
        finally:
            self._setting_text = False
            self._setting_text_value = ""
            self._busy = False
        QTimer.singleShot(0, self._auto_fit_height)
        pending = self._pending_text
        self._pending_text = None
        if pending is not None and pending != text:
            QTimer.singleShot(0, lambda value=pending: self.set_text(value))

    def _insert_mixed(self, text: str) -> None:
        cursor = self.textCursor()
        cursor.movePosition(QTextCursor.MoveOperation.End)
        pos = 0
        for start, end in find_latex_runs(text):
            if start > pos:
                cursor.insertText(text[pos:start])
            # normalize_math_text: bắt thêm x^(-2) → x^{-2}, \frac(a)(b) →
            # \frac{a}{b}… do AI thỉnh thoảng viết sai cú pháp — nội dung cũ
            # lưu sai cũng tự lành khi mở lại editor.
            self._insert_image(cursor, normalize_math_text(text[start:end]), allow_empty=False)
            pos = end
        if pos < len(text):
            cursor.insertText(text[pos:])

    def _assign_resource(self, name: str, latex: str) -> "QSizeF":
        # Render theo mật độ pixel THỰC của màn hình: dpr màn hình x hệ số
        # supersample.  Nhờ đó pixmap luôn được Qt vẽ xuống đúng 3:1 (một
        # tỉ lệ nguyên), kể cả trên máy Windows scaling 125% / 150% - trước
        # đây pixmap cố định 3x bị vẽ lại ở tỉ lệ 2.4x / 2.0x lẻ làm công
        # thức nhìn mờ.
        try:
            screen_scale = float(self.devicePixelRatioF() or 1.0)
        except Exception:
            try:
                screen_scale = float(self.screen().devicePixelRatio() or 1.0)
            except Exception:
                screen_scale = 1.0
        if not str(latex or "").strip():
            # Fix 2026-12-15: công thức rỗng (mẫu Σ vừa chèn, chờ điền) PHẢI có
            # resource thật - trước đây chỉ return kích thước mà không addResource
            # nên Qt vẽ icon "ảnh vỡ" thay vì ô giữ chỗ. Vẽ sẵn ô nét đứt giống
            # Word để người dùng thấy rõ chỗ đang chờ nhập công thức.
            pm = QPixmap(int(MIN_W * 4), int(MIN_H * 4))
            pm.fill(Qt.transparent)
            p = QPainter(pm)
            p.setRenderHint(QPainter.Antialiasing, True)
            pen = QPen(QColor(120, 120, 140, 200))
            pen.setStyle(Qt.DashLine)
            pen.setWidthF(2.0)
            p.setPen(pen)
            p.drawRoundedRect(3, 3, pm.width() - 6, pm.height() - 6, 4, 4)
            p.end()
            pm.setDevicePixelRatio(4.0)
            self.document().addResource(
                QTextDocument.ResourceType.ImageResource, QUrl(name), pm
            )
            return QSizeF(MIN_W, MIN_H)
        pixmap = formula_pixmap(
            latex, self._dark, FORMULA_SUPERSAMPLE * screen_scale, self._font_pt_px()
        )
        if pixmap.isNull():
            return None
        # Use the pixmap's real pixel density: forcing it to a fixed factor
        # made every formula the wrong logical size on scaled screens.
        effective = float(pixmap.devicePixelRatio() or 1.0)
        try:
            self.document().addResource(
                QTextDocument.ResourceType.ImageResource, QUrl(name), pixmap
            )
        except Exception:
            pass
        # Keep the exact fractional logical size: truncating it (e.g. 73/1.25
        # = 58.4 -> 58) made Qt resample the image at a non-integer scale,
        # which blurred the two strokes of "=" into a single dash.
        # KHÔNG chốt lên MIN_W/MIN_H với nội dung thật: công thức nhỏ (x²,
        # 2³…) nhỏ hơn 26px sẽ bị Qt KÉO GIÃN lên 26×26 — méo và trống như
        # "ô công thức vỡ" người dùng gặp. Kích thước tự nhiên luôn đúng;
        # MIN chỉ dành cho ô giữ chỗ rỗng (mẫu Σ chờ điền) phía trên.
        width = max(2.0, pixmap.width() / effective)
        height = max(2.0, pixmap.height() / effective)
        return QSizeF(width, height)

    def _insert_image(self, cursor: QTextCursor, latex: str, allow_empty: bool = False) -> str:
        # Mẫu chưa điền (chỉ ^{} / _{} / ^) render thành rỗng: trong luồng
        # tự-render (gõ tay / nội dung AI) đừng chèn gì cả — chèn chữ "^{}"
        # trông rất xấu, chèn ô rỗng thì vô nghĩa. Luồng insert_formula
        # (mẫu Σ) vẫn chèn ô giữ chỗ rỗng để mở khung soạn (allow_empty).
        if not allow_empty:
            try:
                if not str(sanitize_render_latex(latex) or "").strip():
                    return ""
            except Exception:
                pass
        name = f"{FORMULA_URL_PREFIX}{self._next_id}"
        self._next_id += 1
        self._formulas[name] = str(latex or "")
        size = self._assign_resource(name, latex)
        if size is None:
            # Render thất bại hoàn toàn: giữ nguyên chữ thay vì chèn ô ảnh
            # rỗng (nguyên nhân "ô công thức vỡ" người dùng từng gặp).
            self._formulas.pop(name, None)
            self._next_id -= 1
            cursor.insertText(str(latex or ""))
            return ""
        image = QTextImageFormat()
        image.setName(name)
        image.setWidth(size.width())
        image.setHeight(size.height())
        try:
            # Anchor the image bottom to the line bottom: combined with the
            # fixed below-baseline reserve baked into the pixmap, the
            # formula's own baseline lands exactly on the text baseline
            # (like Word), instead of centering each image and making the
            # formulas jump up/down from line to line.
            image.setVerticalAlignment(QTextCharFormat.VerticalAlignment.AlignBottom)
        except Exception:
            pass
        cursor.insertImage(image)
        return name

    # ------------------------------------------------------------- insert API
    @staticmethod
    def _looks_mathlike(text: str) -> bool:
        """Nhận diện cụm chữ người dùng gõ có vẻ là công thức (4/(x-1), x^2…)."""
        t = str(text or "").strip()
        if not t or len(t) > 60 or "\n" in t:
            return False
        if not re.search(r"[\^_\\()/=]", t):
            return False
        # Phải có ít nhất một ký tự 'toán học' thật (chữ/số)
        return bool(re.search(r"[0-9A-Za-zÀ-ự\u2070-\u209f\u00b2\u00b3\u00b9]", t))

    def _grab_adjacent_mathlike(self, cursor: "QTextCursor") -> str:
        """Xoá cụm math-like ngay trước con trỏ và trả về làm latex khởi đầu.

        Con trỏ phải đang đứng CUỐI cụm (sau ``)``/``2``/``1``...) như khi
        người dùng gõ xong ``4/(x-1)`` rồi bấm Σ. Trả về "" nếu không có cụm
        phù hợp (document giữ nguyên).
        """
        doc = self.document()
        plain = doc.toPlainText()  # ảnh = \ufffc, vị trí khớp cursor
        p = cursor.position()
        limit = max(0, p - 60)
        i = p
        while i > limit:
            ch = plain[i - 1]
            if ch in " \t\n" or ch == "\ufffc":
                break
            i -= 1
        cand = plain[i:p]
        if not self._looks_mathlike(cand):
            return ""
        cursor.setPosition(i)
        cursor.setPosition(p, QTextCursor.MoveMode.KeepAnchor)
        cursor.removeSelectedText()
        return cand

    def insert_formula(self, latex: str = "", edit: bool = True, kind: str = "") -> int:
        """Insert a rendered formula at the caret and start editing it.

        ``kind`` applies a structure (``frac``, ``sqrt``, ``sup``, ...) to the
        freshly opened in-place editor, exactly like Word's template gallery.

        Fix 2026-12-15: bấm Σ khi đang BÔI ĐEN text hoặc ngay sau một cụm
        giống công thức (vd ``4/(x-1)``, ``x^2 + 1``) sẽ BỌC cụm đó thành
        công thức để điền tiếp - thay vì chèn thêm mẫu rỗng bên cạnh như
        trước (dẫn tới ô giữ chỗ rỗng lơ lửng trong đáp án).
        """
        self._commit_inline_edit()
        cursor = self.textCursor()
        if cursor.hasSelection():
            if not str(latex or "").strip():
                latex = cursor.selectedText().replace("\u2029", " ").strip()
            cursor.removeSelectedText()
        elif not str(latex or "").strip():
            # Không có selection: thử bọc cụm math-like NGAY TRƯỚC con trỏ.
            try:
                converted = self._grab_adjacent_mathlike(cursor)
                if converted:
                    latex = converted
            except Exception:
                pass
        self._insert_image(cursor, str(latex or ""), allow_empty=True)
        pos = cursor.position() - 1
        self.setTextCursor(cursor)
        self._refresh_images()
        if edit:
            QTimer.singleShot(0, lambda p=pos, k=kind: self._begin_inline_edit(p, k))
        return pos

    def insert_math(self, text: str, kind: str = "") -> None:
        """Insert toolbar output: LaTeX becomes a formula, other text stays text."""
        text = str(text or "")
        if kind:
            self.insert_formula(text, kind=kind)
            return
        if not text:
            return
        if "\\" in text or "^" in text or "_" in text:
            self.insert_formula(text, edit=False)
        else:
            self.insertPlainText(text)

    # ------------------------------------------------------------- auto render
    def _on_text_changed(self):
        if self._busy:
            return
        # Fix 2026-12-15: dọn công thức ma — tên ảnh còn trong _formulas mà ký
        # tự ảnh đã bị xóa khỏi tài liệu (xóa khi đang treo khung soạn, undo…)
        # tránh quay lại hàng dư khi set_text dựng lại.
        # LƯU Ý: phải quét FRAGMENT lấy tên ảnh thật (image format name) —
        # trước đây check `_n not in toPlainText()` là SAI vì tên URL ảnh
        # không bao giờ nằm trong plain text → registry bị xóa sạch sau mỗi
        # lần gõ → khung soạn Σ không mở (icon vỡ) trong trình soạn câu hỏi.
        try:
            if self._edit_widget is None and self._formulas:
                _present = set()
                _blk = self.document().begin()
                while _blk.isValid():
                    _it = _blk.begin()
                    while not _it.atEnd():
                        _fr = _it.fragment()
                        if _fr.isValid():
                            _cf = _fr.charFormat()
                            if _cf.isImageFormat():
                                _present.add(QTextImageFormat(_cf).name())
                        _it += 1
                    _blk = _blk.next()
                for _n in list(self._formulas.keys()):
                    if _n not in _present:
                        self._formulas.pop(_n, None)
        except Exception:
            pass
        self._render_typed_runs()
        self._auto_fit_height()

    def _render_typed_runs(self):
        if self._busy or self._edit_widget is not None:
            return
        text = self.document().toPlainText()
        if "\\" not in text and not _SCRIPT_RE.search(text):
            return
        runs = [run for run in find_latex_runs(text) if _balanced(text[run[0] : run[1]])]
        if not runs:
            return
        self._busy = True
        try:
            for start, end in reversed(runs):
                self._replace_range_with_formula(start, end, text[start:end])
        finally:
            self._busy = False
        self._refresh_images()

    def _replace_range_with_formula(self, start: int, end: int, latex: str) -> None:
        cursor = QTextCursor(self.document())
        cursor.setPosition(start)
        cursor.setPosition(end, QTextCursor.MoveMode.KeepAnchor)
        cursor.removeSelectedText()
        self._insert_image(cursor, normalize_math_text(latex), allow_empty=False)

    # ------------------------------------------------------------- inline edit
    def _clamp_doc_pos(self, pos: int) -> int:
        try:
            last = max(0, int(self.document().characterCount()) - 1)
            return max(0, min(int(pos), last))
        except Exception:
            return max(0, int(pos))

    def _char_format_at(self, pos: int):
        cursor = QTextCursor(self.document())
        cursor.setPosition(self._clamp_doc_pos(pos))
        cursor.movePosition(
            QTextCursor.MoveOperation.Right, QTextCursor.MoveMode.KeepAnchor
        )
        return cursor.charFormat()

    def _char_at(self, pos: int) -> str:
        """The real character stored at document position *pos*.

        Returns ``""`` for positions at/after the end of a block, so callers
        can tell an inline object (``\\ufffc``) apart from the paragraph
        separator (which inherits the previous fragment's char format).
        """
        pos = self._clamp_doc_pos(pos)
        try:
            block = self.document().findBlock(pos)
            if not block.isValid():
                return ""
            offset = int(pos) - int(block.position())
            text = block.text()
            if 0 <= offset < len(text):
                return text[offset]
        except Exception:
            pass
        return ""

    def _formula_name_at(self, pos: int) -> str:
        # Only a real inline object may be treated as a formula.  A paragraph
        # separator inherits the last fragment's char format (including the
        # image format), so format-only matching opened the wrong image when
        # the user double-clicked just right of a formula and left the real
        # image on screen (the duplicated-formula bug).
        if self._char_at(pos) != "\ufffc":
            return ""
        fmt = self._char_format_at(pos)
        if fmt.isImageFormat():
            name = QTextImageFormat(fmt).name()
            if name in self._formulas:
                return name
        return ""

    def _is_formula_at(self, pos: int) -> bool:
        return bool(self._formula_name_at(pos))

    def _formula_pos_at(self, point) -> int:
        cursor = self.cursorForPosition(point)
        pos = cursor.position()
        for candidate in (pos, pos - 1):
            if candidate >= 0 and self._is_formula_at(candidate):
                return candidate
        return -1

    def _formula_rect_at(self, pos: int) -> QRect:
        """Viewport rectangle occupied by the formula image at *pos*.

        ``cursorRect`` only reports a 1-pixel caret, so using it for centring
        pushed the editor to the left edge of the text box and produced the
        doubled/overlapping formulas users saw.  The image format stores the
        real width/height, so combine both.
        """
        try:
            if self._char_at(pos) != "\ufffc":
                return QRect()
            fmt = self._char_format_at(pos)
            if not fmt.isImageFormat():
                return QRect()
            image = QTextImageFormat(fmt)
            cursor = QTextCursor(self.document())
            pos = self._clamp_doc_pos(pos)
            cursor.setPosition(pos)
            rect = self.cursorRect(cursor)
            width = int(round(image.width())) or MIN_W
            height = int(round(image.height())) or MIN_H
            if height > rect.height():
                # Tall equations get their own line box; trust the image size.
                top = rect.top()
                line_height = height
            else:
                top = rect.top() + max(0, (rect.height() - height) // 2)
                line_height = rect.height()
            return QRect(int(rect.left()), int(top), int(width), int(max(height, line_height)))
        except Exception:
            return QRect()

    def _show_formula_image(self, pos: int, visible: bool) -> None:
        """Blank out (or restore) the rendered image while it is being edited.

        Without this the opaque in-place editor sits on top of the already
        rendered formula; any rounding/offset shows the old image peeking out
        around the editor (the "loạn" rendering).  Hiding it makes the edit
        completely replace the formula.
        """
        if self._edit_format is None:
            return
        try:
            cursor = QTextCursor(self.document())
            cursor.setPosition(self._clamp_doc_pos(pos))
            cursor.movePosition(
                QTextCursor.MoveOperation.Right, QTextCursor.MoveMode.KeepAnchor
            )
            if not cursor.hasSelection():
                return
            if visible:
                cursor.setCharFormat(self._edit_format)
                return
            image = QTextImageFormat(self._edit_format)
            width = max(1, int(round(image.width())) or MIN_W)
            height = max(1, int(round(image.height())) or MIN_H)
            pixmap = QPixmap(width, height)
            pixmap.fill(Qt.GlobalColor.transparent)
            hidden_name = "%shidden:%s" % (FORMULA_URL_PREFIX, image.name())
            self.document().addResource(
                QTextDocument.ResourceType.ImageResource, QUrl(hidden_name), pixmap
            )
            hidden = QTextImageFormat()
            hidden.setName(hidden_name)
            hidden.setWidth(image.width())
            hidden.setHeight(image.height())
            try:
                hidden.setVerticalAlignment(image.verticalAlignment())
            except Exception:
                pass
            cursor.setCharFormat(hidden)
        except Exception:
            pass

    def _begin_inline_edit(self, pos: int, kind: str = "") -> None:
        self._commit_inline_edit()
        name = self._formula_name_at(pos)
        if not name:
            return
        latex = self._formulas.get(name, "")
        rect = self._formula_rect_at(pos)
        try:
            self._edit_format = QTextImageFormat(self._char_format_at(pos))
        except Exception:
            self._edit_format = None
        self._edit_name = name
        self._edit_pos = int(pos)
        self._edit_original = latex
        self._edit_rect = rect
        # Đặt lại mốc: lần _position_edit_widget đầu tiên sẽ canh giữa theo
        # rect; các lần sau chỉ đi theo delta (hết tình trạng nhảy khi gõ).
        self._edit_widget_pos = None
        widget = _make_inline_editor(
            self.viewport(), dark=self._dark, font_pt=self._font_pt_px()
        )
        widget.set_latex(latex)
        if kind:
            try:
                widget.apply_kind(kind)
            except Exception:
                pass
        widget.resize_to_content()
        widget.show()
        widget.raise_()
        self._edit_widget = widget
        try:
            widget.changed_signal = self._on_inline_widget_changed
        except Exception:
            pass
        widget.installEventFilter(self)
        # Nâng chiều cao của ảnh ẩn theo khung soạn TRƯỚC khi ẩn: dòng chữ
        # sẽ tự giãn ra để khung soạn nằm NGANG HÀNG với dòng chữ thay vì
        # lơ lửng trên/xuống dưới nó.  Tính SAU khi widget đã show vì mới
        # lúc đó geometry của các ô (slot) mới chính xác.
        try:
            self._edit_original_height = float(self._edit_format.height())
            self._edit_original_width = float(self._edit_format.width())
            # Giãn cả chiều cao lẫn chiều rộng của chỗ công thức: khung soạn
            # có thêm viền hở quanh mép để KHÔNG đè lên chữ trước/sau nó.
            gap = float(_INLINE_EDIT_GAP_PX)
            need_w = float(widget.width()) + gap * 2.0
            mode, anchor_y = widget.edit_anchor()
            if mode == "baseline":
                # Qt canh ảnh AlignBottom tại 0.5*H + descent chữ từ đỉnh
                # dòng -> chọn H sao cho mốc baseline trùng đáy ô "số to".
                text_desc = float(self._text_descent_px())
                need_h = max(
                    float(widget.height()),
                    self._edit_original_height,
                    2.0 * max(0.0, float(anchor_y) - text_desc),
                    2.0 * (float(widget.height()) + text_desc - float(anchor_y)),
                )
            else:
                need_h = max(float(widget.height()), self._edit_original_height)
            self._edit_format.setHeight(need_h)
            if need_w > self._edit_original_width:
                self._edit_format.setWidth(need_w)
            self._edit_anchor_mode = mode
            self._edit_anchor_y = float(anchor_y)
        except Exception:
            self._edit_original_height = None
            self._edit_original_width = None
            self._edit_anchor_y = None
        # Hide the old drawing before positioning so no duplicate is visible.
        self._show_formula_image(self._edit_pos, False)
        self._position_edit_widget()
        widget.focus_first()
        app = _app()
        if app is not None:
            try:
                app.focusChanged.connect(self._on_focus_changed)
            except Exception:
                pass

    def _on_inline_widget_changed(self):
        widget = self._edit_widget
        if widget is None:
            return
        try:
            widget.resize_to_content()
        except Exception:
            pass
        try:
            # Khung soạn to hơn khoảng đã giãn (công thức phức khi gõ):
            # giãn thêm chiều cao/rộng để khung vẫn ngang hàng dòng chữ.
            if self._edit_format is not None:
                gap = float(_INLINE_EDIT_GAP_PX)
                mode, anchor_y = widget.edit_anchor()
                text_desc = float(self._text_descent_px())
                if mode == "baseline":
                    need_h = max(
                        float(widget.height()),
                        float(self._edit_format.height()),
                        2.0 * max(0.0, float(anchor_y) - text_desc),
                        2.0 * (float(widget.height()) + text_desc - float(anchor_y)),
                    )
                else:
                    need_h = max(float(widget.height()), float(self._edit_format.height()))
                grew = need_h > float(self._edit_format.height())
                if grew:
                    self._edit_format.setHeight(need_h)
                if float(widget.width()) + gap * 2.0 > float(self._edit_format.width()):
                    self._edit_format.setWidth(float(widget.width()) + gap * 2.0)
                    grew = True
                self._edit_anchor_mode = mode
                self._edit_anchor_y = float(anchor_y)
                if grew:
                    self._show_formula_image(self._edit_pos, False)
        except Exception:
            pass
        self._position_edit_widget()

    def _font_pt_px(self) -> float:
        """Cỡ chữ (pt) của ô theo font người dùng — công thức render cùng cỡ
        với chữ nên luôn hòa vào dòng, đúng trên mọi máy/mọi DPI.

        Khi theme QSS quyết định font theo px (pointSize trả -1) thì quy đổi
        px -> pt qua DPI logic; cuối cùng hỏi QFontInfo lấy cỡ đã resolve."""
        f = self.font()
        pt = 0.0
        try:
            pt = float(f.pointSizeF() or 0.0)
        except Exception:
            pt = 0.0
        if pt <= 0:
            try:
                pt = float(f.pointSize() or 0.0)
            except Exception:
                pt = 0.0
        if pt <= 0:
            px = 0
            try:
                px = int(f.pixelSize() or 0)
            except Exception:
                px = 0
            if px <= 0:
                try:
                    from PySide6.QtGui import QFontInfo
                    px = int(QFontInfo(f).pixelSize() or 0)
                except Exception:
                    px = 0
            if px > 0:
                try:
                    dpi = float(self.logicalDpiY() or 96) or 96.0
                except Exception:
                    dpi = 96.0
                pt = px * 72.0 / dpi
        return max(8.0, float(pt or INLINE_FONT_PT))

    def _line_baseline_vp(self, pos: int) -> float | None:
        """Baseline THẬT của dòng chứa công thức (tọa độ viewport).

        Đo trực tiếp từ layout thay vì suy diễn theo chiều cao ảnh — nhờ vậy
        khung soạn luôn ngang hàng chữ trên mọi máy, mọi DPI, mọi font."""
        try:
            doc = self.document()
            p = self._clamp_doc_pos(pos)
            block = doc.findBlock(p)
            if not block.isValid():
                return None
            cursor = QTextCursor(doc)
            cursor.setPosition(p)
            caret = self.cursorRect(cursor)  # đồng thời ép layout cập nhật
            layout = block.layout()
            if layout.lineCount() == 0:
                return None
            line = layout.lineForTextPosition(p - block.position())
            if line is None or not line.isValid():
                line = layout.lineAt(0)
            return float(caret.top()) + float(line.ascent())
        except Exception:
            return None

    def _text_descent_px(self) -> float:
        """Descent của chữ trong ô (cùng font người dùng) — dùng trong quy
        tắc canh baseline của Qt: baseline = 0.5*H + descent từ đỉnh dòng."""
        try:
            from PySide6.QtGui import QFontMetricsF
            d = float(QFontMetricsF(self.font()).descent())
            if d > 0:
                return d
        except Exception:
            pass
        return 4.0

    def _position_edit_widget(self):
        widget = self._edit_widget
        if widget is None:
            return
        try:
            # Recompute the target rect (the document may have scrolled or the
            # editor may have been resized since the edit started).
            rect = self._formula_rect_at(self._edit_pos)
            if not rect.isValid() or rect.width() <= 0:
                rect = self._edit_rect
            if not rect.isValid():
                return
            # Y: với mũ/chỉ số/ô đơn — baseline của dòng (0.5*H + descent từ
            # đỉnh dòng theo quy tắc AlignBottom của Qt) phải trùng đáy ô
            # "số to" của khung -> số to NGANG HÀNG chữ.  Với phân số/căn —
            # giữ canh giữa như cũ (đáy khung bám đáy rect).
            if (
                getattr(self, "_edit_anchor_mode", "bottom") == "baseline"
                and self._edit_anchor_y is not None
            ):
                # Ưu tiên đo baseline THẬT từ layout; heuristic 0.5*H chỉ là
                # phương án dự phòng khi layout chưa sẵn sàng.
                baseline_vp = self._line_baseline_vp(self._edit_pos)
                if baseline_vp is None:
                    baseline_vp = rect.top() + 0.5 * float(rect.height()) + self._text_descent_px()
                y = int(round(baseline_vp - self._edit_anchor_y))
            else:
                y = int(rect.bottom() - widget.height())
            # X: luôn canh giữa khung trong rect hiện tại.  Khi gõ, mép trái
            # rect bám vị trí công thức (không đổi) và rect rộng lên vừa đủ
            # theo khung -> x đứng yên; khi cuộn, rect dịch theo và khung đi
            # theo công thức.
            x = int(rect.center().x() - widget.width() / 2)
            viewport = self.viewport()
            max_x = viewport.width() - widget.width() - 2
            max_y = viewport.height() - widget.height() - 2
            x = max(0, min(x, max_x)) if max_x > 0 else 0
            y = max(0, min(y, max_y)) if max_y > 0 else 0
            widget.move(x, y)
            self._edit_rect = QRect(rect)
            self._edit_widget_pos = widget.pos()
        except Exception:
            pass

    def resizeEvent(self, event):  # noqa: N802
        super().resizeEvent(event)
        if self._edit_widget is not None:
            QTimer.singleShot(0, self._position_edit_widget)

    def _on_focus_changed(self, _old, new):
        widget = self._edit_widget
        if widget is None:
            return
        if new is not None and (new is widget or widget.isAncestorOf(new)):
            return
        if new is self:
            return
        self._commit_inline_edit()

    def _commit_inline_edit(self, apply: bool = True) -> None:
        widget = self._edit_widget
        if widget is None:
            return
        pos = self._edit_pos
        original = self._edit_original
        name = self._edit_name
        latex = original
        if apply:
            try:
                latex = str(widget.latex() or "")
            except Exception:
                latex = original
        self._edit_widget = None
        self._edit_pos = -1
        self._edit_original = ""
        self._edit_name = ""
        app = _app()
        if app is not None:
            try:
                app.focusChanged.disconnect(self._on_focus_changed)
            except Exception:
                pass
        try:
            widget.hide()
            widget.deleteLater()
        except Exception:
            pass
        if pos < 0 or not name:
            return
        if not apply:
            if str(original or "").strip():
                # Cancelled: put the original formula image back.
                # Trả lại chiều cao gốc trước khi trả ảnh (phần giãn để chứa
                # khung soạn phải bỏ đi, không ảnh giữ chiều cao khung).
                try:
                    if self._edit_format is not None:
                        if self._edit_original_height is not None:
                            self._edit_format.setHeight(
                                float(self._edit_original_height)
                            )
                        if self._edit_original_width is not None:
                            self._edit_format.setWidth(
                                float(self._edit_original_width)
                            )
                except Exception:
                    pass
                self._show_formula_image(pos, True)
            else:
                # The cancelled equation was only an empty placeholder.
                self._formulas.pop(name, None)
                try:
                    cursor = QTextCursor(self.document())
                    cursor.setPosition(self._clamp_doc_pos(pos))
                    cursor.movePosition(
                        QTextCursor.MoveOperation.Right, QTextCursor.MoveMode.KeepAnchor
                    )
                    if cursor.hasSelection():
                        cursor.removeSelectedText()
                except Exception:
                    pass
            self._edit_format = None
            self._edit_rect = QRect()
            self._edit_widget_pos = None
            self._refresh_images()
            return
        self._busy = True
        try:
            cursor = QTextCursor(self.document())
            # Chỉ giữ công thức khi sau làm sạch VẪN còn nội dung (mẫu
            # "^{}"/"_{}" chưa điền → bỏ hẳn, không để lại ô/ chữ rác).
            if str(sanitize_render_latex(latex)).strip():
                self._formulas[name] = latex
                size = self._assign_resource(name, latex)
                if size is None:
                    # Render lỗi: chèn chữ thay vì ô ảnh rỗng
                    self._formulas.pop(name, None)
                    self._next_id -= 1
                    cursor.setPosition(self._clamp_doc_pos(pos))
                    cursor.insertText(str(latex or ""))
                    return pos
                cursor.setPosition(self._clamp_doc_pos(pos))
                cursor.movePosition(
                    QTextCursor.MoveOperation.Right, QTextCursor.MoveMode.KeepAnchor
                )
                image = QTextImageFormat()
                image.setName(name)
                image.setWidth(size.width())
                image.setHeight(size.height())
                try:
                    image.setVerticalAlignment(
                        QTextCharFormat.VerticalAlignment.AlignBottom
                    )
                except Exception:
                    pass
                cursor.setCharFormat(image)
            else:
                # Empty equation (or cancelled one) leaves no placeholder.
                self._formulas.pop(name, None)
                cursor.setPosition(pos)
                cursor.movePosition(
                    QTextCursor.MoveOperation.Right, QTextCursor.MoveMode.KeepAnchor
                )
                if cursor.hasSelection():
                    cursor.removeSelectedText()
        finally:
            self._busy = False
            self._edit_format = None
            self._edit_rect = QRect()
            self._edit_widget_pos = None
            self._edit_original_width = None
            self._edit_anchor_y = None
            self._edit_anchor_mode = "bottom"
        self._refresh_images()


    def _cancel_inline_edit(self):
        self._commit_inline_edit(apply=False)

    # ------------------------------------------------------------- events
    def eventFilter(self, obj, event):  # noqa: N802
        if obj is self._edit_widget and event.type() == QEvent.Type.KeyPress:
            if event.key() == Qt.Key.Key_Escape:
                self._commit_inline_edit(apply=False)
                self.setFocus()
                return True
        return super().eventFilter(obj, event)

    def mouseDoubleClickEvent(self, event):  # noqa: N802
        pos = self._formula_pos_at(event.position().toPoint())
        if pos >= 0:
            self._begin_inline_edit(pos)
            return
        super().mouseDoubleClickEvent(event)

    def focusOutEvent(self, event):  # noqa: N802
        if self._edit_widget is not None:
            QTimer.singleShot(0, self._maybe_commit_on_blur)
        super().focusOutEvent(event)

    def _maybe_commit_on_blur(self):
        widget = self._edit_widget
        if widget is None:
            return
        app = _app()
        focus = app.focusWidget() if app is not None else None
        if focus is not None and (focus is widget or widget.isAncestorOf(focus)):
            return
        self._commit_inline_edit()


def _make_inline_editor(parent=None, dark: bool = False, font_pt: float = 0.0):
    """Compact, borderless structure editor used for in-place editing."""
    from eduplay.ui.widgets.math_structure import StructureEditor

    class InlineEditor(StructureEditor):
        def __init__(self, parent=None, dark: bool = False, font_pt: float = 0.0):
            super().__init__(parent, dark=dark)
            try:
                self._font_pt = max(8.0, float(font_pt or INLINE_FONT_PT))
            except Exception:
                self._font_pt = INLINE_FONT_PT
            self.setMinimumHeight(0)
            self.setMaximumHeight(16777215)
            self.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
            layout = self.layout()
            if layout is not None:
                layout.setContentsMargins(0, 0, 0, 0)
                layout.setSpacing(0)
            scroll = self._scroll
            scroll.setFrameShape(QFrame.NoFrame)
            scroll.setStyleSheet("QScrollArea { background: transparent; border: none; }")
            scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
            scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
            if dark:
                canvas_style = (
                    "QWidget#structureCanvas { background: #1C2436;"
                    " border: 1px solid #3B82F6; border-radius: 6px; }"
                )
            else:
                canvas_style = (
                    "QWidget#structureCanvas { background: #FFFFFF;"
                    " border: 1px solid #93C5FD; border-radius: 6px; }"
                )
            self.setStyleSheet(canvas_style)
            self._apply_slot_fonts()
            self.resize_to_content()

        def edit_anchor(self) -> tuple[str, int]:
            """(chế độ, mốc baseline tính từ đỉnh widget).

            - "baseline": đáy ô "số to" (ô cơ sở của mũ/chỉ số hoặc ô
              đơn) phải nằm ĐÚNG baseline dòng chữ — mũ nổi phía trên,
              chỉ số dưới nằm dưới.
            - "bottom": phân số / căn — phần dưới tự có độ sâu, giữ
              hành vi canh giữa như cũ.
            """
            try:
                from eduplay.ui.widgets.math_structure import _Slot
                items = list(getattr(self._row, "_items", None) or [])
                first = items[0] if items else None
                name = type(first).__name__ if first is not None else ""
                if name in ("_Frac", "_Sqrt"):
                    return "bottom", int(self.height())
                target = None
                if isinstance(first, _Slot):
                    target = first
                elif name == "_Script":
                    base_row = getattr(first, "_base", None)
                    base_slots = base_row.slots() if base_row is not None else []
                    if base_slots:
                        target = base_slots[0]
                else:
                    # _Delim (ngoặc () [] {}), _Over (gạch trên), _BigOp
                    # (Σ ∫ ∏): neo vào ô body — nơi chữ gõ vào nằm đúng
                    # baseline (các node này đều định nghĩa primary_slot
                    # trả ô bearing-baseline). Trước đây các node này rơi
                    # vào chế độ canh giữa cũ nên khung soạn bị treo lên.
                    try:
                        target = first.primary_slot()
                    except Exception:
                        target = None
                if target is not None and self._row.isAncestorOf(target):
                    # Neo vào BASELINE NỘI BỘ của chữ trong ô (QLineEdit căn
                    # giữa chữ theo font của ô): chữ gõ vào nằm ĐÚNG trên
                    # baseline dòng chữ, trùng cả vị trí công thức sau khi
                    # chốt — giống Word (đáy ô sẽ chìm nhẹ dưới baseline,
                    # đúng bằng lượng descent của chữ). Đo mỗi lần gọi nên
                    # tự đúng trên mọi máy/DPI/font.
                    top_left = target.mapTo(self, target.rect().topLeft())
                    try:
                        from PySide6.QtGui import QFontMetricsF
                        fm = QFontMetricsF(target.font())
                        slot_h = float(target.height())
                        ascent = float(fm.ascent())
                        fm_h = float(fm.height())
                    except Exception:
                        slot_h = float(target.height())
                        ascent = slot_h * 0.8
                        fm_h = slot_h
                    y = int(round(float(top_left.y()) + (slot_h - fm_h) / 2.0 + ascent))
                    return "baseline", min(max(0, y), int(self.height()))
            except Exception:
                pass
            return "bottom", int(self.height())

        def resize_to_content(self):
            try:
                layout = self._row.layout()
                if layout is not None:
                    layout.activate()
                self._row.adjustSize()
                if layout is not None:
                    layout.activate()
                hint = self._row.sizeHint()
                width = max(MIN_W, int(hint.width()) + 14)
                height = max(MIN_H, int(hint.height()) + 8)
                self.setFixedSize(width, height)
            except Exception:
                pass

    return InlineEditor(parent, dark=dark, font_pt=font_pt)
