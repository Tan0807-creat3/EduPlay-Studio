"""Word-like WYSIWYG equation editor (visual structure slots, not LaTeX).

Instead of typing LaTeX, the user picks a template from a visual palette (a
gallery that draws the actual shape, exactly like Word's fraction gallery) and
gets real boxes: numerator above a bar, denominator below, a box inside a
radical, raised/lowered boxes for powers and indices, ...

Every box is a small text field, so typing/shortcuts feel native. The widget
tree *is* the model: :meth:`StructureEditor.latex` walks it and produces the
LaTeX that gets stored with the question, and :meth:`StructureEditor.set_latex`
parses existing LaTeX back into editable boxes.

The module is dependency free (Qt only) and fully offline.
"""

from __future__ import annotations

import re

from PySide6.QtCore import QSize, Qt, QTimer
from PySide6.QtGui import QColor, QFont, QFontMetrics, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import (
    QApplication,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QScrollArea,
    QSizePolicy,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

MATH_FONT_FAMILY = "Cambria Math"

_MATH_FAMILY_CACHE = None


def math_font_family() -> str:
    """Best available math-ish font (falls back gracefully on minimal systems)."""
    global _MATH_FAMILY_CACHE
    if _MATH_FAMILY_CACHE:
        return _MATH_FAMILY_CACHE
    try:
        from PySide6.QtGui import QFontDatabase

        families = set(QFontDatabase.families())
    except Exception:
        families = set()
    # Cambria Math first: it carries the real math glyphs (∩ ∈ Δ √ ∏ ∑ ³ …)
    # and the proportions Word uses, so formulas look right instead of
    # falling back to plain Cambria / Segoe UI glyphs.
    for name in ("Cambria Math", "STIX Two Math", "TeX Gyre Termes Math",
                 "Noto Sans Math", "DejaVu Serif Math", "Cambria",
                 "Times New Roman", "Segoe UI", "DejaVu Serif"):
        if name in families:
            _MATH_FAMILY_CACHE = name
            return name
    _MATH_FAMILY_CACHE = "serif"
    return _MATH_FAMILY_CACHE


# ---------------------------------------------------------------------------
# Unicode <-> LaTeX
# ---------------------------------------------------------------------------
UNICODE_TO_LATEX = {
    "π": r"\pi",
    "α": r"\alpha",
    "β": r"\beta",
    "γ": r"\gamma",
    "δ": r"\delta",
    "ε": r"\varepsilon",
    "θ": r"\theta",
    "λ": r"\lambda",
    "μ": r"\mu",
    "σ": r"\sigma",
    "φ": r"\varphi",
    "ω": r"\omega",
    "Δ": r"\Delta",
    "Σ": r"\Sigma",
    "Ω": r"\Omega",
    "±": r"\pm",
    "×": r"\times",
    "÷": r"\div",
    "·": r"\cdot",
    "≤": r"\leq",
    "≥": r"\geq",
    "≠": r"\neq",
    "≈": r"\approx",
    "≡": r"\equiv",
    "∞": r"\infty",
    "∈": r"\in",
    "∉": r"\notin",
    "⊂": r"\subset",
    "⊃": r"\supset",
    "∪": r"\cup",
    "∩": r"\cap",
    "→": r"\rightarrow",
    "←": r"\leftarrow",
    "↔": r"\leftrightarrow",
    "⇒": r"\Rightarrow",
    "⇔": r"\Leftrightarrow",
    "⇌": r"\rightleftharpoons",
    "↑": r"\uparrow",
    "↓": r"\downarrow",
    "∠": r"\angle",
    "△": r"\triangle",
    "⊥": r"\perp",
    "∥": r"\parallel",
    "∘": r"\circ",
    "•": r"\bullet",
    "∗": r"\ast",
    "′": r"\prime",
    "°": r"\text{°}",
    "√": r"\surd",
    "∑": r"\sum",
    "∫": r"\int",
}

LATEX_TO_UNICODE = {
    r"\pi": "π",
    r"\alpha": "α",
    r"\beta": "β",
    r"\gamma": "γ",
    r"\delta": "δ",
    r"\varepsilon": "ε",
    r"\epsilon": "ε",
    r"\theta": "θ",
    r"\lambda": "λ",
    r"\mu": "μ",
    r"\sigma": "σ",
    r"\varphi": "φ",
    r"\phi": "φ",
    r"\omega": "ω",
    r"\Delta": "Δ",
    r"\Sigma": "Σ",
    r"\Omega": "Ω",
    r"\pm": "±",
    r"\mp": "∓",
    r"\times": "×",
    r"\div": "÷",
    r"\cdot": "·",
    r"\leq": "≤",
    r"\le": "≤",
    r"\geq": "≥",
    r"\ge": "≥",
    r"\neq": "≠",
    r"\ne": "≠",
    r"\approx": "≈",
    r"\equiv": "≡",
    r"\infty": "∞",
    r"\in": "∈",
    r"\notin": "∉",
    r"\subset": "⊂",
    r"\supset": "⊃",
    r"\cup": "∪",
    r"\cap": "∩",
    r"\rightarrow": "→",
    r"\to": "→",
    r"\leftarrow": "←",
    r"\leftrightarrow": "↔",
    r"\Rightarrow": "⇒",
    r"\Leftrightarrow": "⇔",
    r"\rightleftharpoons": "⇌",
    r"\uparrow": "↑",
    r"\downarrow": "↓",
    r"\angle": "∠",
    r"\triangle": "△",
    r"\perp": "⊥",
    r"\parallel": "∥",
    r"\surd": "√",
    r"\circ": "∘",
    r"\degree": "°",
    r"\bullet": "•",
    r"\ast": "∗",
    r"\prime": "′",
    r"\sum": "∑",
    r"\int": "∫",
    r"\prod": "∏",
}

_ESCAPES = {
    "\\": r"\backslash ",
    "{": r"\{",
    "}": r"\}",
    "_": r"\_",
    "^": r"\^{}",
    "%": r"\%",
    "$": r"\$",
    "#": r"\#",
    "&": r"\&",
}


def _needs_text_mode(text: str) -> bool:
    for ch in text:
        if ord(ch) > 127 and ch not in UNICODE_TO_LATEX:
            return True
    return False


def latex_from_text(text: str) -> str:
    """Turn the characters typed in a box into LaTeX."""
    text = str(text or "")
    if not text.strip():
        return ""
    if _needs_text_mode(text):
        # Vietnamese text is safest inside \text{...}; keep it readable.
        body = text.replace("\\", r"\textbackslash ")
        body = body.replace("{", r"\{").replace("}", r"\}")
        return r"\text{" + body + "}"
    out = []
    for ch in text:
        if ch in UNICODE_TO_LATEX:
            out.append(UNICODE_TO_LATEX[ch])
        elif ch == " ":
            out.append(r"\ ")
        elif ch in _ESCAPES:
            out.append(_ESCAPES[ch])
        else:
            out.append(ch)
    return "".join(out)


def _trim_leading_space(latex: str) -> str:
    """Drop padding spaces a parsed big operator picked up from its source."""
    text = str(latex or "").strip()
    while text.startswith("\\ "):
        text = text[2:].lstrip()
    return text


# Unicode superscripts/subscripts for list previews (the full LaTeX is kept
# in the question data; this is only so the question list reads like Word).
_SUPERSCRIPT_MAP = str.maketrans({
    "0": "⁰", "1": "¹", "2": "²", "3": "³", "4": "⁴",
    "5": "⁵", "6": "⁶", "7": "⁷", "8": "⁸", "9": "⁹",
    "+": "⁺", "-": "⁻", "(": "⁽", ")": "⁾", "n": "ⁿ",
})
_SUBSCRIPT_MAP = str.maketrans({
    "0": "₀", "1": "₁", "2": "₂", "3": "₃", "4": "₄",
    "5": "₅", "6": "₆", "7": "₇", "8": "₈", "9": "₉",
    "+": "₊", "-": "₋", "(": "₍", ")": "₎",
    "a": "ₐ", "e": "ₑ", "h": "ₕ", "k": "ₖ", "l": "ₗ", "m": "ₘ",
    "n": "ₙ", "o": "ₒ", "p": "ₚ", "r": "ᵣ", "s": "ₛ", "t": "ₜ", "x": "ₓ",
})
_ACCENT_COMBINING = {
    r"\hat": "\u0302", r"\widehat": "\u0302",
    r"\tilde": "\u0303", r"\widetilde": "\u0303",
    r"\bar": "\u0304", r"\overline": "\u0304",
    r"\vec": None, r"\overrightarrow": None,
}


def latex_display_text(latex: str) -> str:
    """Render LaTeX as compact readable Unicode text (for lists/overview).

    ``3x^{2}yz^{3}`` -> ``3x²yz³``, ``\\frac{1}{3}`` -> ``(1)/(3)``,
    ``\\widehat{ABC}`` -> ``ABC\u0302``.  Used only for previews; the stored
    question keeps the original LaTeX.
    """
    s = str(latex or "")
    if "\\" not in s and "^" not in s and "_" not in s:
        return s.strip()

    def _script(body: str, table, marker: str) -> str:
        try:
            return body.translate(table)
        except Exception:
            return body

    def _repl_frac(m):
        return "(%s)/(%s)" % (m.group(1), m.group(2))

    def _repl_sqrt(m):
        index, body = m.group(1), m.group(2)
        if index:
            return _script(index, _SUPERSCRIPT_MAP, "^{") + "√" + body
        return "√" + body

    def _repl_accent(m):
        mark = m.group(1)
        body = m.group(2) or ""
        combining = _ACCENT_COMBINING.get(mark)
        if combining:
            return body + combining
        if mark in (r"\vec", r"\overrightarrow"):
            return body + "→"
        return body

    for _ in range(5):
        changed = False
        new = re.sub(r"\\(?:d|t|c)?frac\{([^{}]*)\}\{([^{}]*)\}", _repl_frac, s)
        if new != s:
            s, changed = new, True
        new = re.sub(r"\\sqrt(?:\[([^{}]*)\])?\{([^{}]*)\}", _repl_sqrt, s)
        if new != s:
            s, changed = new, True
        new = re.sub(
            r"(\\vec|\\overrightarrow|\\bar|\\overline|\\hat|\\widehat|\\tilde|\\widetilde)\{([^{}]*)\}",
            _repl_accent, s)
        if new != s:
            s, changed = new, True
        new = re.sub(r"\\left\s*(.)\s*", r"\1", s)
        new = re.sub(r"\\right\s*(.)", r"\1", new)
        if new != s:
            s, changed = new, True
        if not changed:
            break
    s = re.sub(r"\\(?:text|mathrm|mathbf|mathit|operatorname)\{([^{}]*)\}", r"\1", s)
    s = re.sub(r"\\([A-Za-z]+)", lambda m: LATEX_TO_UNICODE.get("\\" + m.group(1), m.group(1)), s)
    s = re.sub(r"\^\{([^{}]*)\}", lambda m: _script(m.group(1), _SUPERSCRIPT_MAP, "^{"), s)
    s = re.sub(r"_\{([^{}]*)\}", lambda m: _script(m.group(1), _SUBSCRIPT_MAP, "_{"), s)
    s = re.sub(r"\^([A-Za-z0-9])", lambda m: _script(m.group(1), _SUPERSCRIPT_MAP, "^"), s)
    s = re.sub(r"_([A-Za-z0-9])", lambda m: _script(m.group(1), _SUBSCRIPT_MAP, "_"), s)
    s = s.replace("{", "").replace("}", "").replace("\\", "")
    return re.sub(r"\s+", " ", s).strip()


# ---------------------------------------------------------------------------
# Widget tree
# ---------------------------------------------------------------------------
class _Slot(QLineEdit):
    """One editable box (a numerator, an exponent, ...)."""

    def __init__(self, editor: "StructureEditor", text: str = "", small: bool = False, parent=None):
        super().__init__(str(text or ""), parent)
        self._editor = editor
        self._small = bool(small)
        self.setFrame(False)
        self.setStyleSheet("QLineEdit { background: transparent; border: none; padding: 0px; }")
        self.setAttribute(Qt.WA_MacShowFocusRect, False)
        self.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
        self.setMinimumWidth(2 if getattr(editor, "_compact_metrics", False) else 16)
        self.textChanged.connect(self._on_text_changed)
        self._owner_row = None

    # ------------------------------------------------------------- geometry
    def _metrics(self) -> QFontMetrics:
        return QFontMetrics(self.font())

    def sizeHint(self) -> QSize:
        fm = self._metrics()
        if getattr(self._editor, "_compact_metrics", False):
            text = self.text() or " "
            return QSize(max(3, fm.horizontalAdvance(text) + 1), fm.height())
        text = self.text() or "  "
        width = fm.horizontalAdvance(text) + 12
        return QSize(max(18, width), fm.height() + 8)

    def minimumSizeHint(self) -> QSize:
        if getattr(self._editor, "_compact_metrics", False):
            return QSize(3, self._metrics().height())
        return QSize(18, self._metrics().height() + 8)

    def _on_text_changed(self):
        self.updateGeometry()
        self._editor._notify_changed()

    def latex(self) -> str:
        text = self.text()
        if getattr(self, "_text_mode", False) and text:
            body = text.replace("\\", r"\textbackslash ")
            body = body.replace("{", r"\{").replace("}", r"\}")
            return r"\text{" + body + "}"
        return latex_from_text(text)

    # ---------------------------------------------------------------- paint
    def paintEvent(self, event):
        super().paintEvent(event)
        if self.text():
            return
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        color = QColor("#22C55E") if self.hasFocus() else QColor("#9AA6B8")
        pen = QPen(color)
        pen.setStyle(Qt.PenStyle.DotLine)
        pen.setWidth(1)
        painter.setPen(pen)
        if not self.hasFocus():
            painter.setBrush(QColor(154, 166, 184, 28))
        painter.drawRoundedRect(self.rect().adjusted(1, 1, -2, -2), 4, 4)

    # ------------------------------------------------------------ keyboard
    def event(self, event):
        # Qt eats Tab/Backtab for focus navigation before keyPressEvent, so we
        # need to intercept them here to move between equation boxes.
        if event.type() == event.Type.KeyPress and event.key() in (Qt.Key_Tab, Qt.Key_Backtab):
            if event.key() == Qt.Key_Tab:
                step = -1 if event.modifiers() & Qt.ShiftModifier else 1
            else:
                step = -1
            self._editor.focus_relative(self, step)
            return True
        return super().event(event)

    def focusInEvent(self, event):
        try:
            self._editor._last_slot = self
        except Exception:
            pass
        super().focusInEvent(event)

    def keyPressEvent(self, event):
        key = event.key()
        selected = self.hasSelectedText()
        if key in (Qt.Key_Return, Qt.Key_Enter):
            self._editor.focus_relative(self, +1)
            return
        if key == Qt.Key_Tab:
            self._editor.focus_relative(self, -1 if event.modifiers() & Qt.ShiftModifier else +1)
            return
        if key == Qt.Key_Backtab:
            self._editor.focus_relative(self, -1)
            return
        if key == Qt.Key_Backspace and not selected and self.cursorPosition() == 0:
            if self._editor.delete_structure_for(self):
                return
        if key == Qt.Key_Left and not selected and self.cursorPosition() == 0:
            self._editor.focus_relative(self, -1)
            return
        if key == Qt.Key_Right and not selected and self.cursorPosition() >= len(self.text()):
            self._editor.focus_relative(self, +1)
            return
        super().keyPressEvent(event)


class _Node(QWidget):
    """Base class for every structure (row, fraction, root, ...)."""

    def __init__(self, parent=None):
        super().__init__(parent)
        # Structures keep their natural size; only the boxes grow while typing.
        self.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)

    def latex(self) -> str:  # pragma: no cover - overridden
        return ""

    def slots(self):
        return []

    def primary_slot(self):
        found = self.slots()
        return found[0] if found else None

    # called when the structure is removed so the editor can focus a neighbour
    def owns(self, widget) -> bool:
        return widget is self


class _Row(_Node):
    """Horizontal sequence of boxes and structures."""

    def __init__(self, editor: "StructureEditor", center: bool = False, parent=None):
        super().__init__(parent)
        self._editor = editor
        self._owner = None  # composite structure containing this row
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(1 if getattr(editor, "_compact_metrics", False) else 3)
        if center:
            layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        else:
            layout.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        self._layout = layout
        self._items: list[QWidget] = []

    # ------------------------------------------------------------- content
    def add(self, widget):
        self._layout.addWidget(widget)
        self._items.append(widget)
        if isinstance(widget, _Row):
            widget._owner = self._owner
        else:
            widget._owner_row = self
        return widget

    def insert_after(self, anchor, widget):
        try:
            index = self._items.index(anchor) + 1
        except ValueError:
            index = len(self._items)
        self._layout.insertWidget(index, widget)
        self._items.insert(index, widget)
        if isinstance(widget, _Row):
            widget._owner = self._owner
        else:
            widget._owner_row = self
        return widget

    def remove_widget(self, widget):
        try:
            self._items.remove(widget)
        except ValueError:
            pass
        self._layout.removeWidget(widget)
        widget.setParent(None)
        widget.deleteLater()

    def ensure_slot(self, small: bool = False) -> _Slot:
        if not self._items:
            return self.add(self._editor._make_slot(small=small))
        return None

    def drop_empty_slots(self):
        """Remove untouched placeholder boxes before adding a structure.

        Composite templates create their own boxes; leaving the empty
        placeholder next to a nested fraction/root produced the stray dotted
        boxes users saw ("hiển thị tùm lùm").
        """
        for item in list(self._items):
            if isinstance(item, _Slot) and not item.text():
                self.remove_widget(item)

    def last_slot(self):
        if self._items and isinstance(self._items[-1], _Slot):
            return self._items[-1]
        return None

    # -------------------------------------------------------------- output
    def latex(self) -> str:
        return "".join(item.latex() for item in self._items)

    def slots(self):
        found = []
        for item in self._items:
            if isinstance(item, _Slot):
                found.append(item)
            else:
                found.extend(item.slots())
        return found


class _HLine(QFrame):
    """Thin horizontal rule that never adds its own width."""

    def __init__(self, parent=None, thickness: int = 1, color: str = "#334155"):
        super().__init__(parent)
        self.setFixedHeight(int(thickness))
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.setStyleSheet(f"QFrame {{ background-color: {color}; border: none; }}")

    def sizeHint(self) -> QSize:
        return QSize(1, self.height())

    def minimumSizeHint(self) -> QSize:
        return QSize(1, self.height())


class _WideAccent(QWidget):
    r"""Wide accent drawn above a formula: ``\widehat`` hat, tilde or bar.

    Word shows an angle as a wide hat (``\widehat{ABC}``); the editor used to
    paint a plain right arrow for every decoration that was not ``\overline``,
    so imported angle notation looked wrong.  The widget expands to the width
    of the formula below it and paints the matching accent.
    """

    _STYLES = ("hat", "tilde", "bar")

    def __init__(self, parent=None, style: str = "hat", color: str = "#334155"):
        super().__init__(parent)
        self._style = style if style in self._STYLES else "hat"
        self._color = QColor(color)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.setFixedHeight(8)

    def sizeHint(self) -> QSize:
        return QSize(26, self.height())

    def minimumSizeHint(self) -> QSize:
        return QSize(10, self.height())

    def paintEvent(self, event):
        painter = QPainter(self)
        try:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
            pen = QPen(self._color)
            pen.setWidthF(1.5)
            pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
            painter.setPen(pen)
            painter.setBrush(Qt.BrushStyle.NoBrush)
            width = float(self.width())
            height = float(self.height())
            if width <= 0:
                return
            if self._style == "bar":
                painter.drawLine(0, self.height() - 1, self.width(), self.height() - 1)
                return
            if self._style == "tilde":
                path = QPainterPath()
                path.moveTo(1.0, height * 0.72)
                path.cubicTo(width * 0.24, height * 0.05,
                             width * 0.34, height * 0.05,
                             width * 0.5, height * 0.55)
                path.cubicTo(width * 0.66, height,
                             width * 0.76, height,
                             width - 1.0, height * 0.3)
                painter.drawPath(path)
                return
            # Shallow wide hat, like Word's \widehat.
            path = QPainterPath()
            path.moveTo(width * 0.04, height - 0.5)
            path.lineTo(width * 0.5, height * 0.12)
            path.lineTo(width * 0.96, height - 0.5)
            painter.drawPath(path)
        finally:
            painter.end()


class _Frac(_Node):
    def __init__(self, editor: "StructureEditor", parent=None):
        super().__init__(parent)
        self._editor = editor
        self._owner_row = None
        self._num = _Row(editor, center=True, parent=self)
        self._den = _Row(editor, center=True, parent=self)
        self._num._owner = self
        self._den._owner = self

        self._bar = _HLine(self)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(2, 1, 2, 1)
        layout.setSpacing(2)
        layout.addWidget(self._num, 0, Qt.AlignmentFlag.AlignHCenter)
        layout.addWidget(self._bar)
        layout.addWidget(self._den, 0, Qt.AlignmentFlag.AlignHCenter)
        self._num.ensure_slot()
        self._den.ensure_slot()

    def latex(self) -> str:
        return r"\frac{%s}{%s}" % (self._num.latex(), self._den.latex())

    def slots(self):
        return self._num.slots() + self._den.slots()

    def primary_slot(self):
        return self._num.slots()[0] if self._num.slots() else None


class _Sqrt(_Node):
    def __init__(self, editor: "StructureEditor", with_index: bool = False, parent=None):
        super().__init__(parent)
        self._editor = editor
        self._owner_row = None
        self._with_index = bool(with_index)

        self._sign = QLabel("√", self)
        font = QFont(math_font_family())
        font.setPointSizeF(16)
        self._sign.setFont(font)
        self._sign.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignBottom)
        self._sign.setStyleSheet("QLabel { color: #334155; }")

        self._body = _Row(editor, parent=self)
        self._body._owner = self
        self._body.ensure_slot()

        body_wrap = QWidget(self)
        body_wrap.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
        body_layout = QVBoxLayout(body_wrap)
        body_layout.setContentsMargins(0, 0, 0, 0)
        body_layout.setSpacing(1)
        self._link = _HLine(body_wrap)
        body_layout.addWidget(self._link)
        body_layout.addWidget(self._body, 0, Qt.AlignmentFlag.AlignLeft)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        if self._with_index:
            self._index = _Row(editor, parent=self)
            self._index._owner = self
            idx_slot = editor._make_slot(small=True)
            self._index.add(idx_slot)
            layout.addWidget(self._index, 0, Qt.AlignmentFlag.AlignTop)
        else:
            self._index = None
        layout.addWidget(self._sign, 0, Qt.AlignmentFlag.AlignBottom)
        layout.addWidget(body_wrap, 0, Qt.AlignmentFlag.AlignVCenter)

    def latex(self) -> str:
        if self._with_index and self._index is not None and self._index.latex():
            return r"\sqrt[%s]{%s}" % (self._index.latex(), self._body.latex())
        return r"\sqrt{%s}" % self._body.latex()

    def slots(self):
        found = self._index.slots() if self._index is not None else []
        return found + self._body.slots()

    def primary_slot(self):
        return self._body.slots()[0] if self._body.slots() else None


class _Script(_Node):
    """Base with raised (power) and/or lowered (index) boxes."""

    def __init__(self, editor: "StructureEditor", sup: bool = False, sub: bool = False, parent=None):
        super().__init__(parent)
        self._editor = editor
        self._owner_row = None
        self._sup_row = None
        self._sub_row = None

        self._base = _Row(editor, parent=self)
        self._base._owner = self
        self._base.ensure_slot()

        if sup:
            self._sup_row = _Row(editor, parent=self)
            self._sup_row._owner = self
            self._sup_row.ensure_slot(small=True)
        if sub:
            self._sub_row = _Row(editor, parent=self)
            self._sub_row._owner = self
            self._sub_row.ensure_slot(small=True)

        # Word-like script layout: ô mũ/chỉ số nằm bên PHẢI ô cơ sở và chỉ
        # nhô lên/xuống một phần (chồng lấn theo chiều dọc) — thay vì xếp
        # thành 3 hàng chồng khít làm khung soạn bị "xòe" quá cao.
        self._ov_top = 0
        self._ov_bot = 0
        self._relayout()

    # ------------------------------------------------------------- geometry
    def _row_hint(self, row):
        if row is None:
            return QSize(0, 0)
        lay = row.layout()
        if lay is not None:
            lay.activate()
        row.adjustSize()
        return QSize(max(1, row.width()), max(1, row.height()))

    def sizeHint(self) -> QSize:
        b = self._row_hint(self._base)
        sup = self._row_hint(self._sup_row)
        sub = self._row_hint(self._sub_row)
        share = int(round(b.height() * 0.3))
        self._ov_top = max(int(round(sup.height() * 0.6)), sup.height() - share) if sup.height() else 0
        self._ov_bot = max(int(round(sub.height() * 0.6)), sub.height() - share) if sub.height() else 0
        return QSize(b.width() + max(sup.width(), sub.width()),
                     b.height() + self._ov_top + self._ov_bot)

    def minimumSizeHint(self) -> QSize:
        return self.sizeHint()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._place_children()

    def _place_children(self):
        b = self._base
        bw = max(1, b.width())
        bh = max(1, b.height())
        b.move(0, self._ov_top)
        if self._sup_row is not None:
            sup = self._row_hint(self._sup_row)
            y = self._ov_top + int(round(bh * 0.3)) - sup.height()
            self._sup_row.move(bw, max(0, y))
        if self._sub_row is not None:
            y = self._ov_top + bh - int(round(bh * 0.3))
            self._sub_row.move(bw, y)

    def _relayout(self):
        """Đặt kích thước & vị trí các hàng con (gọi khi kích thước đổi)."""
        hint = self.sizeHint()
        self.resize(hint)
        self._place_children()

    def latex(self) -> str:
        out = self._base.latex()
        if self._sup_row is not None and self._sup_row.latex():
            out += "^{%s}" % self._sup_row.latex()
        if self._sub_row is not None and self._sub_row.latex():
            out += "_{%s}" % self._sub_row.latex()
        return out

    def slots(self):
        found = self._base.slots()
        if self._sup_row is not None:
            found += self._sup_row.slots()
        if self._sub_row is not None:
            found += self._sub_row.slots()
        return found

    def primary_slot(self):
        for row in (self._sup_row, self._sub_row):
            if row is not None:
                slots = row.slots()
                if slots:
                    return slots[0]
        return super().primary_slot()


class _BigOp(_Node):
    """Sum / product / integral: limits above-below plus a body on the right."""

    def __init__(self, editor: "StructureEditor", command: str, symbol: str, parent=None):
        super().__init__(parent)
        self._editor = editor
        self._owner_row = None
        self._command = command
        self._upper = _Row(editor, parent=self)
        self._lower = _Row(editor, parent=self)
        self._body = _Row(editor, parent=self)
        for row in (self._upper, self._lower, self._body):
            row._owner = self
        self._body.ensure_slot()

        label = QLabel(symbol, self)
        font = QFont(math_font_family())
        font.setPointSizeF(20)
        label.setFont(font)
        label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        label.setStyleSheet("QLabel { color: #334155; }")

        column = QWidget(self)
        column.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
        column_layout = QVBoxLayout(column)
        column_layout.setContentsMargins(0, 0, 0, 0)
        column_layout.setSpacing(0)
        column_layout.addWidget(self._upper, 0, Qt.AlignmentFlag.AlignHCenter)
        column_layout.addWidget(label, 0, Qt.AlignmentFlag.AlignHCenter)
        column_layout.addWidget(self._lower, 0, Qt.AlignmentFlag.AlignHCenter)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(2)
        layout.addWidget(column, 0, Qt.AlignmentFlag.AlignVCenter)
        layout.addWidget(self._body, 0, Qt.AlignmentFlag.AlignVCenter)

    def latex(self) -> str:
        out = self._command
        if self._lower.latex():
            out += "_{%s}" % self._lower.latex()
        if self._upper.latex():
            out += "^{%s}" % self._upper.latex()
        body = _trim_leading_space(self._body.latex())
        return (out + " " + body).strip() if body else out

    def slots(self):
        return self._upper.slots() + self._lower.slots() + self._body.slots()

    def primary_slot(self):
        slots = self._body.slots()
        return slots[0] if slots else None


class _Delim(_Node):
    r"""\left( ... \right) and friends."""

    def __init__(self, editor: "StructureEditor", left: str, right: str, parent=None):
        super().__init__(parent)
        self._editor = editor
        self._owner_row = None
        self._left_char = left
        self._right_char = right
        left_label = QLabel(left, self)
        right_label = QLabel(right, self)
        font = QFont(math_font_family())
        font.setPointSizeF(17)
        for label in (left_label, right_label):
            label.setFont(font)
            label.setStyleSheet("QLabel { color: #334155; }")
        left_label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        right_label.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)

        self._body = _Row(editor, parent=self)
        self._body._owner = self
        self._body.ensure_slot()

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(1)
        layout.addWidget(left_label, 0, Qt.AlignmentFlag.AlignVCenter)
        layout.addWidget(self._body, 0, Qt.AlignmentFlag.AlignVCenter)
        layout.addWidget(right_label, 0, Qt.AlignmentFlag.AlignVCenter)

    def latex(self) -> str:
        return r"\left%s%s\right%s" % (self._left_char, self._body.latex(), self._right_char)

    def slots(self):
        return self._body.slots()


class _Over(_Node):
    r"""``\overline`` / ``\vec`` / ``\widehat`` style decoration."""

    def __init__(self, editor: "StructureEditor", command: str, parent=None):
        super().__init__(parent)
        self._editor = editor
        self._owner_row = None
        self._command = command
        self._body = _Row(editor, parent=self)
        self._body._owner = self
        self._body.ensure_slot()

        if command in (r"\overline", r"\bar"):
            mark = _HLine(self, thickness=2)
        elif command in (r"\widehat", r"\hat"):
            mark = _WideAccent(self, "hat")
        elif command in (r"\widetilde", r"\tilde"):
            mark = _WideAccent(self, "tilde")
        else:
            mark = QLabel("→", self)
            font = QFont(math_font_family())
            font.setPointSizeF(12)
            mark.setFont(font)
            mark.setAlignment(Qt.AlignmentFlag.AlignCenter)
            mark.setStyleSheet("QLabel { color: #334155; }")
        self._mark = mark

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(self._mark)
        layout.addWidget(self._body, 0, Qt.AlignmentFlag.AlignLeft)

    def latex(self) -> str:
        return "%s{%s}" % (self._command, self._body.latex())

    def slots(self):
        return self._body.slots()


# ---------------------------------------------------------------------------
# LaTeX -> widget tree
# ---------------------------------------------------------------------------
_TOKEN_RE = re.compile(r"\\[A-Za-z]+|\\.|[{}^_\[\]]|.", re.S)

_BIG_OPS = {
    r"\sum": "∑",
    r"\prod": "∏",
    r"\int": "∫",
    r"\iint": "∬",
    r"\oint": "∮",
}

_DELIMS = {"(": "(", ")": ")", "[": "[", "]": "]", r"\|": "|", r"\{": "{", r"\}": "}"}


class _Parser:
    def __init__(self, text: str):
        self.tokens = _TOKEN_RE.findall(str(text or ""))
        self.pos = 0

    def peek(self):
        return self.tokens[self.pos] if self.pos < len(self.tokens) else None

    def take(self):
        token = self.peek()
        if token is not None:
            self.pos += 1
        return token

    # ------------------------------------------------------------------
    def parse_sequence(self, stop=()):
        nodes = []
        while True:
            token = self.peek()
            if token is None or token in stop:
                break
            if token == "{":
                self.take()
                nodes.extend(self.parse_sequence(("}",)))
                if self.peek() == "}":
                    self.take()
                continue
            if token in ("^", "_"):
                self.take()
                group = self.parse_group()
                self._attach_script(nodes, "^" if token == "^" else "_", group)
                continue
            if token == "}":
                break
            nodes.append(self.parse_atom())
        return nodes

    def _attach_script(self, nodes, mark, group):
        sup = group if mark == "^" else None
        sub = group if mark == "_" else None
        if nodes and nodes[-1][0] == "script":
            old = nodes[-1]
            nodes[-1] = (
                "script",
                old[1],
                sup if sup is not None else old[2],
                sub if sub is not None else old[3],
            )
            return
        base = [nodes.pop()] if nodes else []
        nodes.append(("script", base, sup, sub))

    def parse_group(self):
        if self.peek() != "{":
            atom = self.peek()
            return [self.parse_atom()] if atom is not None else []
        self.take()  # "{"
        nodes = self.parse_sequence(("}",))
        if self.peek() == "}":
            self.take()
        return nodes

    def parse_bracket(self):
        self.take()  # "["
        nodes = self.parse_sequence(("]",))
        if self.peek() == "]":
            self.take()
        return nodes

    def parse_atom(self):
        token = str(self.take())
        if token in (r"\frac", r"\dfrac", r"\tfrac", r"\cfrac"):
            return ("frac", self.parse_group(), self.parse_group())
        if token == r"\sqrt":
            index = None
            if self.peek() == "[":
                index = self.parse_bracket()
            return ("sqrt", index, self.parse_group())
        if token in _BIG_OPS:
            lower = upper = None
            while self.peek() in ("^", "_"):
                mark = self.take()
                group = self.parse_group()
                if mark == "_":
                    lower = group
                else:
                    upper = group
            body = self.parse_sequence()
            return ("bigop", token, lower, upper, body)
        if token == r"\left":
            left = str(self.take() or "(")
            body = self.parse_sequence((r"\right",))
            if self.peek() == r"\right":
                self.take()
            right = str(self.take() or ")")
            return (
                "delim",
                _DELIMS.get(left, left.replace("\\", "")),
                _DELIMS.get(right, right.replace("\\", "")),
                body,
            )
        if token in (r"\overline", r"\vec", r"\overrightarrow", r"\widehat", r"\widetilde",
                     r"\bar", r"\hat", r"\tilde"):
            return ("over", token, self.parse_group())
        if token in (r"\text", r"\mathrm", r"\mathit", r"\mathbf", r"\textup", r"\operatorname"):
            return ("mtext", self._group_text())
        if token.startswith("\\"):
            mapped = LATEX_TO_UNICODE.get(token)
            if mapped is not None:
                return ("text", mapped)
            return ("text", token[1:])
        return ("text", token)

    def _group_text(self):
        self.take()  # "{"
        out = []
        depth = 1
        while True:
            token = self.take()
            if token is None:
                break
            if token == "{":
                depth += 1
                continue
            if token == "}":
                depth -= 1
                if depth == 0:
                    break
                continue
            if token.startswith("\\") and len(token) > 1 and token[1:].isalpha():
                out.append(LATEX_TO_UNICODE.get(token, ""))
            elif token.startswith("\\"):
                out.append(token[1:])
            else:
                out.append(token)
        return "".join(out)


# ---------------------------------------------------------------------------
# Public editor
# ---------------------------------------------------------------------------
class StructureEditor(QWidget):
    """Visual equation field: pick a template, then type inside the boxes."""

    def __init__(self, parent=None, dark: bool = False, font_pt: float = 0.0):
        super().__init__(parent)
        self._dark = bool(dark)
        # Cỡ chữ của các ô theo font người dùng (mặc định 15pt nếu không truyền).
        try:
            self._font_pt = max(8.0, float(font_pt or 15.0))
        except Exception:
            self._font_pt = 15.0
        self.setObjectName("structureCanvas")
        self._base_color = "#E5E7EB" if self._dark else "#0F172A"

        self._row = _Row(self)
        self._row.setStyleSheet("background: transparent;")
        self._last_slot = None

        self._scroll = QScrollArea(self)
        self._scroll.setWidgetResizable(True)
        self._scroll.setFrameShape(QFrame.NoFrame)
        self._scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self._scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._scroll.setWidget(self._row)
        self._scroll.setStyleSheet("QScrollArea { background: transparent; }")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 10, 12, 10)
        layout.addWidget(self._scroll)
        self.setMinimumHeight(96)

        self._row.ensure_slot()
        self._apply_slot_fonts()
        self._apply_placeholder_style()

    # ------------------------------------------------------------- appearance
    def _apply_placeholder_style(self):
        bg = "#1C2436" if self._dark else "#FFFFFF"
        border = "#2B3346" if self._dark else "#E2E8F0"
        self.setStyleSheet(
            f"QWidget#structureCanvas {{ background-color: {bg}; border: 1px solid {border};"
            " border-radius: 10px; }"
        )

    def _make_slot(self, text: str = "", small: bool = False) -> _Slot:
        slot = _Slot(self, text=text, small=small)
        self._style_slot(slot)
        return slot

    def _style_slot(self, slot: _Slot):
        font = QFont(math_font_family())
        compact = bool(getattr(self, "_compact_metrics", False))
        factor = 0.52 if compact else 0.72
        size = self._font_pt * (factor if slot._small else 1.0)
        font.setPointSizeF(max(6.0, size))
        slot.setFont(font)
        color = "#E5E7EB" if self._dark else "#0F172A"
        slot.setStyleSheet(
            f"QLineEdit {{ background: transparent; border: none; padding: 0px; color: {color}; }}"
        )

    def _apply_slot_fonts(self):
        for slot in self._row.slots():
            self._style_slot(slot)

    # ---------------------------------------------------------------- helpers
    def _notify_changed(self):
        try:
            self.changed_signal()
        except Exception:
            pass

    def changed_signal(self):
        """Hook kept for callers that want live updates (dialog overrides)."""

    def slots(self):
        return self._row.slots()

    def _current_slot(self):
        from PySide6.QtWidgets import QApplication

        slot = QApplication.focusWidget()
        while slot is not None and not isinstance(slot, _Slot):
            slot = slot.parentWidget()
        if isinstance(slot, _Slot) and self._row.isAncestorOf(slot):
            return slot
        last = getattr(self, "_last_slot", None)
        if isinstance(last, _Slot) and self._row.isAncestorOf(last):
            return last
        found = self.slots()
        return found[-1] if found else None

    def focus_relative(self, slot, step: int):
        found = self.slots()
        if not found:
            return
        try:
            index = found.index(slot)
        except ValueError:
            index = len(found) - 1
        if step > 0 and index >= len(found) - 1:
            # Like Word: leaving the last box continues the equation after the
            # whole structure instead of trapping the caret inside it.
            last_item = self._row._items[-1] if self._row._items else None
            if isinstance(last_item, _Slot):
                if not last_item.text():
                    self.focus_slot(last_item)
                    return
            new_slot = self._make_slot()
            self._row.add(new_slot)
            self._apply_slot_fonts()
            # A freshly added widget is not visible yet, and Qt ignores focus
            # requests for invisible widgets.
            self._reveal(new_slot)
            self.focus_slot(new_slot)
            self._notify_changed()
            return
        target = max(0, min(len(found) - 1, index + step))
        self.focus_slot(found[target], at_end=step > 0)

    def focus_slot(self, slot, at_end: bool = True):
        if slot is None:
            return
        window = self.window()
        if window is not None and window is not QApplication.activeWindow():
            window.activateWindow()
        slot.setFocus(Qt.FocusReason.OtherFocusReason)
        slot.setCursorPosition(len(slot.text()) if at_end else 0)

    def focus_first(self):
        found = self.slots()
        if found:
            self.focus_slot(found[0])

    def _reveal(self, widget):
        """Make a just-inserted widget visible so it can take focus."""
        if widget is None:
            return
        widget.show()
        layout = self._row.layout()
        if layout is not None:
            layout.activate()

    def focusInEvent(self, event):
        super().focusInEvent(event)
        # Clicking the empty area of the canvas should land in the equation.
        slot = getattr(self, "_last_slot", None)
        if not isinstance(slot, _Slot) or not self._row.isAncestorOf(slot):
            found = self.slots()
            slot = found[0] if found else None
        if slot is not None:
            QTimer.singleShot(0, lambda s=slot: self.focus_slot(s))

    # ------------------------------------------------------------- structure
    def delete_structure_for(self, slot) -> bool:
        row = getattr(slot, "_owner_row", None)
        if row is None:
            return False
        owner = getattr(row, "_owner", None)
        if owner is None or owner is self._row:
            # root row: deleting the text box itself is pointless
            return False
        owner_row = getattr(owner, "_owner_row", None)
        if owner_row is None:
            return False
        before = self.slots()
        index = before.index(slot) if slot in before else 0
        owner_row.remove_widget(owner)
        if not owner_row._items:
            owner_row.ensure_slot()
        after = self.slots()
        if after:
            self.focus_slot(after[max(0, min(len(after) - 1, index - 1))])
        return True

    def clear(self):
        for item in list(self._row._items):
            self._row.remove_widget(item)
        self._row.ensure_slot()

    def insert_symbol(self, text: str):
        slot = self._current_slot()
        if slot is None:
            self.clear()
            slot = self._current_slot()
        slot.insert(str(text or ""))
        slot.setFocus()

    def insert_snippet(self, latex: str):
        """Insert a ready-made structure (e.g. ``\\text{H}_2\\text{O}``) at the caret."""
        slot = self._current_slot()
        if slot is None:
            self.clear()
            slot = self._current_slot()
        if slot is None:
            return
        temp = _Row(self)
        self._build_nodes(temp, _Parser(latex).parse_sequence())
        if not temp._items:
            return
        row = slot._owner_row or self._row
        anchor = slot
        first_new = None
        for item in list(temp._items):
            temp._layout.removeWidget(item)
            item.setParent(row)
            anchor = row.insert_after(anchor, item)
            if first_new is None:
                found = item.slots()
                if found:
                    first_new = found[0]
        self._apply_slot_fonts()
        if first_new is not None:
            self._reveal(first_new)
            self.focus_slot(first_new)

    def apply_kind(self, kind: str):
        slot = self._current_slot()
        if slot is None:
            self.clear()
            slot = self._current_slot()
        if slot is None:
            return

        text = slot.text()
        if slot.hasSelectedText():
            start = slot.selectionStart()
            selected = slot.selectedText()
            head = text[:start]
            tail = text[start + len(selected):]
            primary = selected
        else:
            # Word behaviour: a template applied right after typing takes the
            # whole box content (e.g. "6" + fraction -> 6 over an empty
            # denominator).  In the middle of a longer expression the text is
            # split around the caret instead.
            caret = slot.cursorPosition()
            if caret >= len(text):
                primary = text
                head, tail = "", ""
            elif caret <= 0:
                primary = ""
                head, tail = "", text
            else:
                primary = ""
                head, tail = text[:caret], text[caret:]
            selected = primary

        slot.setText(head)
        slot.setCursorPosition(len(head))

        widget, primary_text = self._build_kind(kind, primary)
        if widget is None:
            return
        row = slot._owner_row or self._row
        row.insert_after(slot, widget)
        if not head.strip():
            # The template replaces the empty placeholder instead of sitting
            # next to it.
            row.remove_widget(slot)
        self._reveal(widget)
        target = widget.primary_slot()
        if target is not None:
            if primary_text:
                target.setText(primary_text)
            self._reveal(target)
            self.focus_slot(target, at_end=True)
        if tail:
            # Word keeps the text after the caret outside the new structure.
            tail_slot = self._make_slot(text=tail)
            row.insert_after(widget, tail_slot)
            self._reveal(tail_slot)
        self._apply_slot_fonts()

    def _build_kind(self, kind: str, primary: str):
        if kind == "frac":
            widget = _Frac(self)
            return widget, primary
        if kind == "sqrt":
            return _Sqrt(self), primary
        if kind == "root":
            return _Sqrt(self, with_index=True), primary
        if kind == "sup":
            widget = _Script(self, sup=True)
            widget._base.ensure_slot()
            if primary:
                base = widget._base.slots()[0]
                base.setText(primary)
            return widget, ""
        if kind == "sub":
            widget = _Script(self, sub=True)
            if primary:
                widget._base.slots()[0].setText(primary)
            return widget, ""
        if kind == "supsub":
            widget = _Script(self, sup=True, sub=True)
            if primary:
                widget._base.slots()[0].setText(primary)
            return widget, ""
        if kind == "sum":
            return _BigOp(self, r"\sum", "∑"), primary
        if kind == "prod":
            return _BigOp(self, r"\prod", "∏"), primary
        if kind == "int":
            return _BigOp(self, r"\int", "∫"), primary
        if kind == "iint":
            return _BigOp(self, r"\iint", "∬"), primary
        if kind == "oint":
            return _BigOp(self, r"\oint", "∮"), primary
        if kind == "paren":
            return _Delim(self, "(", ")"), primary
        if kind == "abs":
            return _Delim(self, "|", "|"), primary
        if kind == "bracket":
            return _Delim(self, "[", "]"), primary
        if kind == "overline":
            return _Over(self, r"\overline"), primary
        if kind == "widehat":
            return _Over(self, r"\widehat"), primary
        if kind == "tilde":
            return _Over(self, r"\widetilde"), primary
        if kind == "vec":
            return _Over(self, r"\overrightarrow"), primary
        return None, ""

    # ---------------------------------------------------------------- latex
    def latex(self) -> str:
        return self._row.latex().strip()

    def set_latex(self, text: str):
        self.clear()
        self._row._items.clear()
        while self._row._layout.count():
            item = self._row._layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.setParent(None)
                widget.deleteLater()

        nodes = _Parser(text).parse_sequence()
        self._build_nodes(self._row, nodes)
        self._row.ensure_slot()
        self._apply_slot_fonts()

    # -------------------------------------------------------------- builder
    def _build_nodes(self, row: _Row, nodes):
        for node in nodes or []:
            kind = node[0]
            if kind == "text":
                value = str(node[1])
                last = row.last_slot()
                # Never merge math text into an upright \text{...} box.
                if last is not None and not getattr(last, "_text_mode", False):
                    last.setText(last.text() + value)
                elif value.strip():
                    row.add(self._make_slot(text=value))
                continue
            if kind == "mtext":
                value = str(node[1])
                last = row.last_slot()
                if last is not None and getattr(last, "_text_mode", False):
                    last.setText(last.text() + value)
                elif value.strip():
                    slot = self._make_slot(text=value)
                    # Keep \text{...} leaves upright (chemistry, units, ...).
                    slot._text_mode = any(ch.isalpha() for ch in value)
                    row.add(slot)
                continue
            if kind == "frac":
                widget = _Frac(self)
                self._build_nodes(widget._num, node[1])
                self._build_nodes(widget._den, node[2])
                widget._num.ensure_slot()
                widget._den.ensure_slot()
                row.drop_empty_slots()
                row.add(widget)
                continue
            if kind == "sqrt":
                widget = _Sqrt(self, with_index=node[1] is not None)
                if node[1] is not None and widget._index is not None:
                    self._build_nodes(widget._index, node[1])
                self._build_nodes(widget._body, node[2])
                row.drop_empty_slots()
                row.add(widget)
                continue
            if kind == "script":
                widget = _Script(self, sup=node[2] is not None, sub=node[3] is not None)
                self._build_nodes(widget._base, node[1])
                if node[2] is not None and widget._sup_row is not None:
                    self._build_nodes(widget._sup_row, node[2])
                if node[3] is not None and widget._sub_row is not None:
                    self._build_nodes(widget._sub_row, node[3])
                row.drop_empty_slots()
                row.add(widget)
                continue
            if kind == "bigop":
                command = node[1]
                widget = _BigOp(self, command, _BIG_OPS.get(command, "∑"))
                if node[2] is not None:
                    self._build_nodes(widget._lower, node[2])
                if node[3] is not None:
                    self._build_nodes(widget._upper, node[3])
                self._build_nodes(widget._body, node[4])
                row.drop_empty_slots()
                row.add(widget)
                continue
            if kind == "delim":
                widget = _Delim(self, node[1], node[2])
                self._build_nodes(widget._body, node[3])
                row.drop_empty_slots()
                row.add(widget)
                continue
            if kind == "over":
                widget = _Over(self, node[1])
                self._build_nodes(widget._body, node[2])
                row.drop_empty_slots()
                row.add(widget)
                continue


# ---------------------------------------------------------------------------
# Visual palette button (draws the structure itself, like Word's gallery)
# ---------------------------------------------------------------------------
class StructureButton(QToolButton):
    """A palette tile that *draws* the template shape."""

    def __init__(self, kind: str, tooltip: str = "", dark: bool = False, parent=None):
        super().__init__(parent)
        self.kind = kind
        self._dark = bool(dark)
        self.setToolTip(tooltip)
        self.setCursor(Qt.PointingHandCursor)
        self.setFixedSize(78, 58)
        self.setAutoRaise(True)
        self.setStyleSheet("QToolButton { border: 1px solid transparent; border-radius: 8px; }")

    # ------------------------------------------------------------------
    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        hovered = self.underMouse()
        bg = QColor("#26324B") if self._dark else QColor("#F1F5F9")
        if hovered:
            bg = QColor("#2C3D5C") if self._dark else QColor("#E0E7FF")
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(bg)
        painter.drawRoundedRect(self.rect().adjusted(0, 0, -1, -1), 8, 8)

        box_color = "#CBD5E1" if self._dark else "#64748B"
        fill = QColor(203, 213, 225, 40) if self._dark else QColor(100, 116, 139, 22)
        draw = _ThumbPainter(painter, self.rect(), box_color, fill, self._dark)
        getattr(draw, "draw_" + self.kind, draw.draw_frac)()


class _ThumbPainter:
    def __init__(self, painter: QPainter, rect, box_color, fill, dark):
        self.p = painter
        self.rect = rect
        self.box_color = QColor(box_color)
        self.fill = QColor(fill)
        self.dark = dark
        self.ink = QColor("#E5E7EB") if dark else QColor("#0F172A")

    # ------------------------------------------------------------------
    def _box(self, x, y, w, h):
        pen = QPen(self.box_color)
        pen.setStyle(Qt.PenStyle.DotLine)
        pen.setWidth(1)
        self.p.setPen(pen)
        self.p.setBrush(self.fill)
        self.p.drawRect(int(x), int(y), int(w), int(h))
        self.p.setBrush(Qt.BrushStyle.NoBrush)

    def _line(self, x1, y1, x2, y2):
        pen = QPen(self.ink)
        pen.setWidth(2)
        self.p.setPen(pen)
        self.p.drawLine(int(x1), int(y1), int(x2), int(y2))

    def _text(self, x, y, text, size=13):
        font = QFont(math_font_family())
        font.setPointSizeF(size)
        self.p.setFont(font)
        self.p.setPen(QPen(self.ink))
        self.p.drawText(int(x), int(y), text)

    # ------------------------------------------------------------------
    def draw_frac(self):
        cx = self.rect.center().x()
        self._box(cx - 13, 10, 26, 13)
        self._line(cx - 20, 28, cx + 20, 28)
        self._box(cx - 13, 33, 26, 13)

    def draw_sqrt(self):
        self._text(11, 40, "√", 18)
        self._line(22, 20, 66, 20)
        self._box(27, 24, 34, 12)

    def draw_root(self):
        self._text(9, 12, "3", 8)
        self._text(12, 42, "√", 17)
        self._line(23, 24, 68, 24)
        self._box(28, 28, 34, 12)

    def draw_sup(self):
        self._box(12, 30, 26, 14)
        self._box(41, 12, 16, 12)

    def draw_sub(self):
        self._box(12, 14, 26, 14)
        self._box(41, 32, 16, 12)

    def draw_supsub(self):
        self._box(10, 22, 24, 14)
        self._box(37, 10, 15, 11)
        self._box(37, 34, 15, 11)

    def draw_sum(self):
        self._box(30, 8, 20, 9)
        self._text(30, 36, "∑", 17)
        self._box(30, 42, 20, 9)

    def draw_prod(self):
        self._box(30, 8, 20, 9)
        self._text(31, 36, "∏", 15)
        self._box(30, 42, 20, 9)

    def draw_int(self):
        self._box(38, 8, 16, 9)
        self._text(26, 40, "∫", 22)
        self._box(30, 44, 16, 9)

    def draw_iint(self):
        self._box(34, 6, 15, 8)
        self._text(26, 42, "∬", 22)
        self._box(30, 46, 15, 8)

    def draw_oint(self):
        self._box(38, 8, 16, 9)
        self._text(26, 40, "∮", 22)
        self._box(30, 44, 16, 9)

    def draw_paren(self):
        self._text(14, 40, "(", 22)
        self._box(28, 20, 22, 17)
        self._text(54, 40, ")", 22)

    def draw_abs(self):
        self._text(16, 40, "|", 20)
        self._box(28, 20, 22, 17)
        self._text(54, 40, "|", 20)

    def draw_bracket(self):
        self._text(14, 40, "[", 20)
        self._box(28, 20, 22, 17)
        self._text(54, 40, "]", 20)

    def draw_overline(self):
        self._line(20, 22, 58, 22)
        self._box(25, 28, 28, 15)

    def draw_widehat(self):
        self._line(22, 21, 39, 11)
        self._line(39, 11, 56, 21)
        self._text(21, 42, "ABC", 12)

    def draw_tilde(self):
        self._text(24, 20, "~", 15)
        self._box(25, 28, 28, 15)

    def draw_vec(self):
        self._text(24, 20, "→", 11)
        self._box(25, 28, 28, 15)


# ---------------------------------------------------------------------------
# Direct tree rendering (display only)
# ---------------------------------------------------------------------------
# The editable editor is a tree of QLineEdit boxes; that is great for typing
# but hopeless for typesetting (each token is a padded box, so scripts float
# and spacing looks wrong).  For DISPLAY we walk the very same parse tree and
# draw it ourselves with QFontMetrics: glyphs get their natural widths,
# superscripts are raised and tucked to the base, fractions are stacked...
# exactly like Word.  Editing still uses the widgets; both come from _Parser.

_FRACTION_SCALE = 0.78
_SCRIPT_SCALE = 0.65
_SQRT_SIGN_FILES = None


class _Box:
    """Measured content: width + ascent/descent + draw ops.

    ``ops`` are relative to the box's *baseline* point (0, 0):
      ("t", x, y, text, point_size)
      ("l", x1, y1, x2, y2, width)
      ("p", [(x, y), ...], width)   -- polyline
    """

    __slots__ = ("w", "ascent", "descent", "ops")

    def __init__(self, w, ascent, descent, ops):
        self.w = float(w)
        self.ascent = float(ascent)
        self.descent = float(descent)
        self.ops = list(ops)

    @property
    def h(self):
        return self.ascent + self.descent


def _math_metrics(pt: float):
    font = QFont(math_font_family())
    font.setPointSizeF(max(5.0, float(pt)))
    return QFontMetrics(font)


def _shift_ops(ops, dx, dy):
    shifted = []
    for op in ops:
        kind = op[0]
        if kind == "t":
            shifted.append(("t", op[1] + dx, op[2] + dy, op[3], op[4]))
        elif kind == "l":
            shifted.append(("l", op[1] + dx, op[2] + dy, op[3] + dx, op[4] + dy, op[5]))
        elif kind == "p":
            shifted.append(("p", [(x + dx, y + dy) for x, y in op[1]], op[2]))
    return shifted


def _text_box(text: str, pt: float) -> _Box:
    fm = _math_metrics(pt)
    shown = str(text or " ")
    return _Box(
        w=fm.horizontalAdvance(shown),
        ascent=fm.ascent(),
        descent=fm.descent(),
        ops=[("t", 0.0, 0.0, shown, float(pt))],
    )


def _row_box(boxes) -> _Box:
    boxes = [b for b in boxes if b is not None]
    if not boxes:
        return _Box(0, 0, 0, [])
    ascent = max(b.ascent for b in boxes)
    descent = max(b.descent for b in boxes)
    width = 0.0
    ops = []
    for b in boxes:
        ops.extend(_shift_ops(b.ops, width, 0.0))
        width += b.w
    return _Box(width, ascent, descent, ops)


def _script_box(base, sup, sub, pt: float) -> _Box:
    sup = sup or _Box(0, 0, 0, [])
    sub = sub or _Box(0, 0, 0, [])
    width = base.w + max(sup.w, sub.w)
    ascent = base.ascent
    ops = list(base.ops)
    if sup.w > 0:
        rise = base.ascent * 0.55
        ascent = max(ascent, rise + sup.ascent)
        ops.extend(_shift_ops(sup.ops, base.w, -rise))
    descent = base.descent
    if sub.w > 0:
        sink = base.descent * 0.45
        descent = max(descent, sink + sub.descent)
        ops.extend(_shift_ops(sub.ops, base.w, sink))
    return _Box(width, ascent, descent, ops)


def _frac_box(num, den, pt: float) -> _Box:
    pad_y = pt * 0.14
    pad_x = pt * 0.22
    bar = max(0.8, pt * 0.055)
    width = max(num.w, den.w) + 2 * pad_x
    ops = []
    # bar baseline at 0
    num_baseline = -(pad_y + bar / 2.0 + num.descent)
    den_baseline = pad_y + bar / 2.0 + den.ascent
    ops.extend(_shift_ops(num.ops, (width - num.w) / 2.0, num_baseline))
    ops.append(("l", pad_x * 0.6, -bar / 2.0, width - pad_x * 0.6, -bar / 2.0, bar))
    ops.extend(_shift_ops(den.ops, (width - den.w) / 2.0, den_baseline))
    ascent = -num_baseline + num.ascent
    descent = den_baseline + den.descent
    return _Box(width, ascent, descent, ops)


def _sqrt_box(index, body, pt: float) -> _Box:
    fm = _math_metrics(pt)
    sign = "\u221a"
    sign_w = fm.horizontalAdvance(sign)
    pad = pt * 0.16
    width = sign_w + pad + body.w + pad * 0.4
    top = body.ascent + pad
    ops = [
        ("t", 0.0, 0.0, sign, float(pt)),
        ("l", sign_w + pad * 0.4, -top, width - pad * 0.1, -top,
         max(0.8, pt * 0.055)),
    ]
    ops.extend(_shift_ops(body.ops, sign_w + pad, 0.0))
    if index is not None and index.w > 0:
        ops.extend(_shift_ops(index.ops, 0.0, -(top + index.descent * 0.4)))
    return _Box(width, max(top, body.ascent), body.descent, ops)


def _bigop_box(command, lower, upper, body, pt: float) -> _Box:
    symbol = _BIG_OPS.get(command, "∑")
    sym_pt = pt * 1.35
    sym = _text_box(symbol, sym_pt)
    small = pt * _SCRIPT_SCALE
    up = upper or _Box(0, 0, 0, [])
    low = lower or _Box(0, 0, 0, [])
    width = max(sym.w, up.w, low.w)
    pad = pt * 0.1
    ops = []
    ops.extend(_shift_ops(sym.ops, (width - sym.w) / 2.0, 0.0))
    ascent = sym.ascent
    if up.w > 0:
        ascent = sym.ascent + pad + up.h
        ops.extend(_shift_ops(up.ops, (width - up.w) / 2.0, -(sym.ascent + pad + up.descent)))
    descent = sym.descent
    if low.w > 0:
        descent = sym.descent + pad + low.h
        ops.extend(_shift_ops(low.ops, (width - low.w) / 2.0, sym.descent + pad + low.ascent))
    ops.extend(_shift_ops(body.ops, width + pad, 0.0))
    return _Box(width + pad + body.w, ascent, descent, ops)


def _delim_box(left, right, body, pt: float) -> _Box:
    fm = _math_metrics(pt)
    lw = fm.horizontalAdvance(left or "(")
    rw = fm.horizontalAdvance(right or ")")
    ops = [
        ("t", 0.0, 0.0, left or "(", float(pt)),
    ]
    ops.extend(_shift_ops(body.ops, lw, 0.0))
    ops.append(("t", lw + body.w, 0.0, right or ")", float(pt)))
    return _Box(
        lw + body.w + rw,
        max(body.ascent, fm.ascent()),
        max(body.descent, fm.descent()),
        ops,
    )


def _over_box(command, body, pt: float) -> _Box:
    gap = pt * 0.1
    accent_h = pt * 0.34
    top = body.ascent + gap + accent_h
    ops = list(body.ops)
    lw = max(1.0, pt * 0.06)
    if command in (r"\overline", r"\bar", r"\underline"):
        ops.append(("l", 0.0, -top, body.w, -top, max(0.8, pt * 0.06)))
    elif command in (r"\widetilde", r"\tilde"):
        cx = body.w / 2.0
        ops.append(("p", [
            (0.0, -top + accent_h * 0.4),
            (cx * 0.55, -top - accent_h * 0.25),
            (cx + body.w * 0.1, -top + accent_h * 0.25),
            (body.w, -top + accent_h * 0.15),
        ], lw))
    elif command in (r"\vec", r"\overrightarrow"):
        ops.append(("l", 0.0, -top, body.w, -top, lw))
        ops.append(("p", [
            (body.w - pt * 0.28, -top - lw * 0.6),
            (body.w, -top),
            (body.w - pt * 0.28, -top + lw * 0.6),
        ], lw))
    else:
        # Wide hat (angle): caret spanning the whole body.
        ops.append(("p", [
            (body.w * 0.04, -top + accent_h),
            (body.w * 0.5, -top),
            (body.w * 0.96, -top + accent_h),
        ], lw))
    return _Box(body.w, top, body.descent, ops)


def _nodes_box(nodes, pt: float) -> _Box:
    boxes = []
    for node in nodes or []:
        kind = node[0]
        if kind == "text":
            boxes.append(_text_box(str(node[1]), pt))
        elif kind == "mtext":
            boxes.append(_text_box(str(node[1]), pt))
        elif kind == "frac":
            boxes.append(_frac_box(
                _nodes_box(node[1], pt * _FRACTION_SCALE),
                _nodes_box(node[2], pt * _FRACTION_SCALE),
                pt,
            ))
        elif kind == "sqrt":
            boxes.append(_sqrt_box(
                _nodes_box(node[1], pt * _SCRIPT_SCALE) if node[1] is not None else None,
                _nodes_box(node[2], pt),
                pt,
            ))
        elif kind == "bigop":
            boxes.append(_bigop_box(
                node[1],
                _nodes_box(node[2], pt * _SCRIPT_SCALE) if node[2] is not None else None,
                _nodes_box(node[3], pt * _SCRIPT_SCALE) if node[3] is not None else None,
                _nodes_box(node[4], pt),
                pt,
            ))
        elif kind == "delim":
            boxes.append(_delim_box(node[1], node[2], _nodes_box(node[3], pt), pt))
        elif kind == "over":
            boxes.append(_over_box(node[1], _nodes_box(node[2], pt), pt))
        elif kind == "script":
            boxes.append(_script_box(
                _nodes_box(node[1], pt),
                _nodes_box(node[2], pt * _SCRIPT_SCALE) if node[2] is not None else None,
                _nodes_box(node[3], pt * _SCRIPT_SCALE) if node[3] is not None else None,
                pt,
            ))
        else:
            boxes.append(_text_box(str(node[-1] if node else ""), pt))
    return _row_box(boxes)


def render_tree_pixmap(latex: str, dark: bool = False, pt: float = 14.0,
                       dpr: float = 2.0):
    """Typeset ``latex`` (a parse tree in, a pixmap out) like Word does.

    Returns a QPixmap whose devicePixelRatio is ``dpr`` so callers can read
    its logical size from ``pixmap.width() / pixmap.devicePixelRatio()``.
    """
    from PySide6.QtGui import QPixmap as _Pixmap

    text = str(latex or "").strip()
    if not text:
        return _Pixmap()
    try:
        nodes = _Parser(text).parse_sequence()
        box = _nodes_box(nodes, float(pt))
    except Exception:
        box = _text_box(text, float(pt))
    if box.w <= 0 or box.h <= 0:
        return _Pixmap()
    dpr = max(1.0, float(dpr or 1.0))
    # Khoảng dưới baseline: Qt đặt ảnh AlignBottom sao cho baseline của
    # ảnh (đo từ đáy ảnh lên) nằm tại 0.5*H - descent chữ từ đỉnh.  Muốn
    # baseline CỦA CÔNG THỨC trùng baseline dòng chữ thì phải chọn:
    #     reserve = ascent_cây - 2*descent_chữ   (rút ra từ phương trình đó)
    # Đồng thời phải ≥ descent_cây để phần dưới sâu (chỉ số dưới, mẫu số)
    # không bị cắt mất.  Nhờ vậy:
    #  - ngoặc () [] {} và chữ thường không còn "nhảy lên trên";
    #  - phân số gần như giữ nguyên vị trí (descent_cây ≈ ascent - 2*desc);
    #  - chỉ số dưới sâu vẫn đủ chỗ, chỉ chênh vài px.
    try:
        from PySide6.QtGui import QFontMetricsF
        _fm_font = QFont(math_font_family())
        _fm_font.setPointSizeF(float(pt))
        text_descent = float(QFontMetricsF(_fm_font).descent())
    except Exception:
        text_descent = float(pt) * 0.28
    if text_descent <= 0:
        text_descent = float(pt) * 0.28
    reserve = max(float(box.descent), float(box.ascent) - 2.0 * text_descent, 0.0)
    height = box.ascent + reserve
    pw = max(1, int(round(box.w * dpr)))
    ph = max(1, int(round(height * dpr)))
    pixmap = _Pixmap(pw, ph)
    pixmap.setDevicePixelRatio(dpr)
    pixmap.fill(Qt.GlobalColor.transparent)
    color = "#E5E7EB" if dark else "#0F172A"
    painter = QPainter(pixmap)
    try:
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)
        # NOTE: QPainter on a pixmap draws in *logical* units (the dpr
        # transform is applied automatically), so no painter.scale() here -
        # scaling on top of the dpr would render every formula twice as big
        # and clip it.
        pen = QPen(QColor(color))
        painter.setPen(pen)
        painter.setBrush(QColor(color))
        for op in box.ops:
            kind = op[0]
            if kind == "t":
                font = QFont(math_font_family())
                font.setPointSizeF(op[4])
                painter.setFont(font)
                painter.drawText(op[1], box.ascent + op[2], op[3])
            elif kind == "l":
                pen.setWidthF(max(0.6, op[5]))
                painter.setPen(pen)
                painter.drawLine(int(round(op[1])), int(round(box.ascent + op[2])),
                                 int(round(op[3])), int(round(box.ascent + op[4])))
            elif kind == "p":
                pen.setWidthF(max(0.6, op[2]))
                painter.setPen(pen)
                path = QPainterPath()
                pts = op[1]
                if not pts:
                    continue
                path.moveTo(pts[0][0], box.ascent + pts[0][1])
                for px, py in pts[1:]:
                    path.lineTo(px, box.ascent + py)
                painter.drawPath(path)
    finally:
        painter.end()
    return pixmap


__all__ = [
    "StructureEditor",
    "StructureButton",
    "latex_from_text",
    "render_tree_pixmap",
    "UNICODE_TO_LATEX",
    "LATEX_TO_UNICODE",
]
