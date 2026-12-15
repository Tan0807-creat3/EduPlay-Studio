"""Word-like WYSIWYG equation field, powered by MathLive (fully offline).

Unlike the structure widget in :mod:`math_structure` (which lays out plain Qt
line edits), this editor renders the equation itself: fractions have a real
bar, radicals a real sign, powers are raised, and every empty slot shows as a
placeholder box - exactly like Word's equation editor.  The user types straight
into the rendered formula; ``Tab``/``Shift+Tab`` hop between slots, arrows move
the caret, and typing ``1/2`` or ``x^2`` builds the structure automatically.

The heavy lifting is done by `MathLive <https://cortexjs.io/mathlive/>`_, which
is bundled under ``eduplay/resources/mathlive`` together with its fonts, so no
network access is ever needed.  The math field lives in a ``QWebEngineView``
and reports its LaTeX back through ``QWebChannel``.
"""

from __future__ import annotations

import json
import os
import re
from pathlib import Path

from PySide6.QtCore import QObject, Qt, QUrl, Signal, Slot
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QSizePolicy, QVBoxLayout, QWidget

_LOCAL_RESOURCE_DIR = Path(__file__).resolve().parents[2] / "resources" / "mathlive"
_RESOURCE_DIR_CACHE: Path | None = None


def resource_dir() -> Path:
    """Directory holding the bundled MathLive assets.

    In a frozen build the resources sit next to the executable, not next to
    the Python module, so fall back to the project's asset loader (which also
    materialises encrypted assets into the runtime cache when needed).
    """
    global _RESOURCE_DIR_CACHE
    if _RESOURCE_DIR_CACHE is not None:
        return _RESOURCE_DIR_CACHE
    local = _LOCAL_RESOURCE_DIR
    if (local / "mathlive.min.js").is_file():
        _RESOURCE_DIR_CACHE = local
        return local
    try:
        from eduplay.core.asset_loader import materialize_asset_tree

        cached = materialize_asset_tree("eduplay/resources/mathlive")
        if (cached / "mathlive.min.js").is_file():
            _RESOURCE_DIR_CACHE = cached
            return cached
    except Exception:
        pass
    _RESOURCE_DIR_CACHE = local
    return local


#: Palette template -> LaTeX inserted into the field.
#: ``#@`` is MathLive's "current selection / empty box", ``#0``..``#9`` are
#: extra empty boxes.  They render as the familiar dashed Word-like slots.
TEMPLATES = {
    "frac": r"\frac{#@}{#0}",
    "sqrt": r"\sqrt{#@}",
    "root": r"\sqrt[#0]{#@}",
    "sup": r"#@^{#0}",
    "sub": r"#@_{#0}",
    "supsub": r"#@^{#0}_{#1}",
    "sum": r"\displaystyle\sum_{#0}^{#1}#@",
    "prod": r"\displaystyle\prod_{#0}^{#1}#@",
    "int": r"\int_{#0}^{#1}#@",
    "paren": r"\left(#@\right)",
    "bracket": r"\left[#@\right]",
    "abs": r"\left|#@\right|",
    "overline": r"\overline{#@}",
    "widehat": r"\widehat{#@}",
    "vec": r"\vec{#@}",
}

_PLACEHOLDER_RE = re.compile(r"\\placeholder(?![A-Za-z])")

#: Palette symbol -> LaTeX.  MathLive mangles literal non-ASCII characters
#: inserted through ``mf.insert()`` (``±`` arrives as ``\ufffd``), while the
#: equivalent LaTeX command renders correctly and round-trips as clean LaTeX.
SYMBOLS = {
    "±": r"\pm",
    "×": r"\times",
    "÷": r"\div",
    "≤": r"\le",
    "≥": r"\ge",
    "≠": r"\ne",
    "≈": r"\approx",
    "≡": r"\equiv",
    "π": r"\pi",
    "α": r"\alpha",
    "β": r"\beta",
    "γ": r"\gamma",
    "θ": r"\theta",
    "λ": r"\lambda",
    "μ": r"\mu",
    "σ": r"\sigma",
    "φ": r"\varphi",
    "ω": r"\omega",
    "∞": r"\infty",
    "∈": r"\in",
    "∪": r"\cup",
    "∩": r"\cap",
    "→": r"\to",
    "⇒": r"\Rightarrow",
    "⇔": r"\Leftrightarrow",
    "⇌": r"\rightleftharpoons",
    "∠": r"\angle",
    "△": r"\triangle",
    "⊥": r"\perp",
    "↑": r"\uparrow",
    "↓": r"\downarrow",
    "°": r"^{\circ}",
}


def symbols_to_latex(text: str) -> str:
    """Replace palette glyphs with their LaTeX commands (``±`` -> ``\\pm``)."""
    return "".join(SYMBOLS.get(ch, ch) for ch in str(text or ""))



def sanitize_latex(value: str) -> str:
    """Turn MathLive's internal LaTeX into LaTeX KaTeX understands."""
    text = str(value or "")
    # An empty slot is exported as ``\placeholder{}`` (often wrapped in braces,
    # which leaves ``{}`` behind - exactly what KaTeX expects).
    text = text.replace(r"\placeholder{}", "")
    text = _PLACEHOLDER_RE.sub("", text)
    # Fix 2026-12-15: mũ/chỉ số rỗng (x^{} sau khi bỏ placeholder) render
    # thành ô trống lơ lửng — bỏ hẳn dấu ^/_ rỗng.
    text = re.sub(r"[\^_]\{\s*}", "", text)
    return text.strip()


def web_math_available() -> bool:
    """True when the embedded MathLive editor can be used."""
    if os.environ.get("EDUPLAY_NO_WEB_MATH"):
        return False
    try:
        if not (resource_dir() / "mathlive.min.js").is_file():
            return False
    except Exception:
        return False
    try:
        import PySide6.QtWebChannel  # noqa: F401
        import PySide6.QtWebEngineWidgets  # noqa: F401
    except Exception:
        return False
    return True


_HTML = """<!doctype html>
<html lang="vi" class="{theme_class}">
<head>
<meta charset="utf-8">
<title>formula</title>
<style>
  html, body {{ margin: 0; height: 100%; background: {bg}; }}
  #page {{
    box-sizing: border-box; height: 100%; display: flex; align-items: center;
    padding: 10px 16px; overflow: hidden;
  }}
  math-field {{
    width: 100%; min-height: 100%; font-size: {font_size}px; border: none;
    outline: none; background: transparent; color: {fg};
    --caret-color: {caret};
    --selection-background-color: {selection};
    --contains-highlight-background-color: {contains};
    --placeholder-color: {muted};
    --smart-fence-color: {fg};
  }}
  math-field::part(virtual-keyboard-toggle),
  math-field::part(menu-toggle) {{ display: none; }}
  math-field::part(placeholder) {{ color: {muted}; font-style: italic; font-size: 15px; }}
</style>
<script src="qwebchannel.js"></script>
<script src="mathlive.min.js"></script>
</head>
<body>
<div id="page"><math-field id="mf" placeholder="{placeholder}"></math-field></div>
<script>
  const mf = document.getElementById('mf');
  const bridge = {{ current: null }};
  MathfieldElement.fontsDirectory = 'fonts';
  MathfieldElement.soundsDirectory = null;
  mf.mathVirtualKeyboardPolicy = 'manual';
  mf.smartFence = true;
  mf.smartMode = true;
  mf.defaultMode = 'math';

  // Every command carries a token: a monotonically increasing number Python
  // stamps on itself, so it can tell the answer to the command it just sent
  // apart from stale leftovers of earlier ones (and drop them).
  var __live = 0;
  function notify(token) {{
    if (bridge.current) bridge.current.notify(mf.value || '', token || __live);
  }}
  mf.addEventListener('input', function () {{ notify(__live); }});

  mf.addEventListener('keydown', function (ev) {{
    if (ev.key === 'Tab') {{
      ev.preventDefault();
      mf.executeCommand(ev.shiftKey ? 'moveToPreviousPlaceholder' : 'moveToNextPlaceholder');
    }}
  }});

  window.__m = {{
    set: function (value, token) {{ __live = token || 0; mf.value = String(value || ''); notify(__live); }},
    get: function () {{ return mf.value || ''; }},
    insert: function (value, token) {{
      __live = token || 0;
      mf.focus();
      mf.insert(String(value || ''));
      notify(__live);
    }},
    clear: function (token) {{ __live = token || 0; mf.value = ''; mf.focus(); notify(__live); }},
    focus: function () {{ mf.focus(); }},
    command: function (name, token) {{ __live = token || 0; mf.executeCommand(String(name || '')); notify(__live); }}
  }};

  if (window.qt && window.qt.webChannelTransport) {{
    new QWebChannel(qt.webChannelTransport, function (channel) {{
      bridge.current = channel.objects.bridge;
      bridge.current.ready();
    }});
  }} else {{
    // Opened outside Qt (dev preview): still usable.
    window.__m.ready = function () {{}};
  }}
</script>
</body>
</html>
"""


class _Bridge(QObject):
    """Receives values from the page (JS -> Python)."""

    def __init__(self, editor: "MathLiveEditor"):
        super().__init__(editor)
        self._editor = editor

    @Slot(str, int)
    def notify(self, latex: str, token: int = 0):
        self._editor._handle_value(latex, token)

    @Slot()
    def ready(self):
        self._editor._handle_ready()


class MathLiveEditor(QWidget):
    """A rendered equation the user edits directly (Word-like)."""

    changed = Signal(str)

    def __init__(self, parent=None, dark: bool = False, font_size: int = 28):
        super().__init__(parent)
        self._dark = bool(dark)
        self._font_size = int(font_size)
        self._ready = False
        self._failed = False
        self._latex = ""
        self._pending = []
        self._pending_set = None
        #: Token of the last command sent to the page.  The page stamps every
        #: value it reports with the token of the command that produced it, so
        #: a late answer to an old command (typically the empty value the page
        #: reports right when it becomes ready) can be recognised and dropped.
        self._token = 0
        self._seen = 0

        self.view = None
        self._bridge = _Bridge(self)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        self._layout = layout

        if not web_math_available():
            self._failed = True
            return

        from PySide6.QtWebChannel import QWebChannel
        from PySide6.QtWebEngineWidgets import QWebEngineView

        view = QWebEngineView(self)
        view.setObjectName("mathLiveView")
        view.setContextMenuPolicy(Qt.ContextMenuPolicy.NoContextMenu)
        view.setMinimumHeight(140)
        view.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        layout.addWidget(view)
        self.view = view

        channel = QWebChannel(self)
        channel.registerObject("bridge", self._bridge)
        view.page().setWebChannel(channel)
        self._channel = channel

        view.page().setBackgroundColor(self._background())
        view.loadFinished.connect(self._on_load_finished)
        view.setHtml(self._html(), QUrl.fromLocalFile(str(resource_dir()) + "/"))
        view.loadStarted.connect(self._on_load_started)

    # -------------------------------------------------------------- helpers
    def _background(self) -> QColor:
        return QColor("#1C2436" if self._dark else "#FFFFFF")

    def _html(self) -> str:
        if self._dark:
            colors = {
                "bg": "#1C2436",
                "fg": "#E5E7EB",
                "muted": "#94A3B8",
                "caret": "#34D399",
                "selection": "rgba(52,211,153,.22)",
                "contains": "rgba(52,211,153,.10)",
            }
        else:
            colors = {
                "bg": "#FFFFFF",
                "fg": "#0F172A",
                "muted": "#94A3B8",
                "caret": "#2563EB",
                "selection": "rgba(37,99,235,.16)",
                "contains": "rgba(37,99,235,.08)",
            }
        try:
            from eduplay.core.i18n import I18n

            placeholder = I18n.t("editor.math.input_placeholder") or "Nhập công thức…"
        except Exception:
            placeholder = "Nhập công thức…"
        return _HTML.format(
            theme_class="dark" if self._dark else "light",
            font_size=self._font_size,
            placeholder=placeholder,
            **colors,
        )

    # --------------------------------------------------------------- events
    def _on_load_started(self):
        self._ready = False

    def _on_load_finished(self, ok: bool):
        if not ok:
            self._failed = True
            self._pending.clear()
            return
        # The channel reports "ready" a moment later; nothing to do here.

    def _handle_ready(self):
        self._ready = True
        pending, self._pending = self._pending, []
        for code in pending:
            self._run(code)
        if self._pending_set is not None:
            text, self._pending_set = self._pending_set, None
            self._run_op("window.__m && window.__m.set", text)

    def _handle_value(self, latex: str, token: int = 0):
        try:
            token = int(token)
        except (TypeError, ValueError):
            token = 0
        if token < self._seen:
            return  # late answer to a command that has already been superseded
        self._seen = token
        value = sanitize_latex(latex)
        if value == self._latex:
            return
        self._latex = value
        self.changed.emit(value)

    def _run(self, code: str):
        if self.view is None or self._failed:
            return
        if not self._ready:
            self._pending.append(code)
            return
        try:
            self.view.page().runJavaScript(code)
        except Exception:
            pass

    def _run_op(self, function: str, value: str | None = None):
        """Call ``window.__m.<function>`` stamped with a fresh token."""
        self._token += 1
        self._seen = self._token
        if value is None:
            code = "%s(%d)" % (function, self._token)
        else:
            code = "%s(%s, %d)" % (function, json.dumps(value), self._token)
        self._run(code)

    # ------------------------------------------------------------------ api
    @property
    def failed(self) -> bool:
        return self._failed

    @property
    def is_ready(self) -> bool:
        return self._ready

    def latex(self) -> str:
        return self._latex

    def set_latex(self, text: str):
        value = str(text or "")
        self._latex = sanitize_latex(value)
        if self._ready:
            self._run_op("window.__m && window.__m.set", value)
        else:
            self._pending_set = value

    def clear(self):
        self._latex = ""
        if self._ready:
            self._run_op("window.__m && window.__m.clear")
        else:
            self._pending_set = ""

    def focus_first(self):
        self._run("window.__m && window.__m.focus()")

    def apply_kind(self, kind: str):
        template = TEMPLATES.get(str(kind))
        if template is None:
            return
        self._run_op("window.__m && window.__m.insert", template)

    def insert_symbol(self, text: str):
        latex = symbols_to_latex(text)
        if not latex:
            return
        self._run_op("window.__m && window.__m.insert", latex)

    def insert_snippet(self, latex: str):
        latex = str(latex or "")
        if not latex:
            return
        self._run_op("window.__m && window.__m.insert", latex)

    #: Small compatibility shim with :class:`StructureEditor`.
    def slots(self):
        return []


__all__ = [
    "MathLiveEditor",
    "TEMPLATES",
    "SYMBOLS",
    "resource_dir",
    "sanitize_latex",
    "symbols_to_latex",
    "web_math_available",
]
