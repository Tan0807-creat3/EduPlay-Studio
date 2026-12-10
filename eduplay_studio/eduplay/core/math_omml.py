# -*- coding: utf-8 -*-
"""Chuyển công thức toán (LaTeX / ký hiệu Unicode) trong văn bản thành
phương trình OMML (Office Math Markup Language) để chèn vào file Word.

EduPlay cho phép gõ công thức dạng LaTeX thô (vd ``\\frac{3}{4}``, ``x^2``,
``\\sqrt{2}``) hoặc ký hiệu Unicode (≤, ≥, ≠, ∈, π…). Khi xuất HTML/KaTeX thì
hiển thị đúng, nhưng khi xuất đề thi ra .docx chuỗi LaTeX thô sẽ hiện nguyên
văn. Module này tách các đoạn công thức trong văn bản thường và biến chúng
thành ``<m:oMath>`` để Word hiển thị như phương trình thật (công thức chỉnh
suỷ được trong Word).

API chính:
    * ``has_math(text)``         -> True nếu văn bản có chứa công thức
    * ``split_rich(text)``       -> [("text", s) | ("math", inner_xml), ...]
    * ``add_rich_runs(p, text)`` -> ghi văn bản + công thức vào paragraph
"""

from __future__ import annotations

import re

try:
    from docx.oxml import parse_xml  # noqa: N813
except Exception:  # pragma: no cover - python-docx chưa cài
    parse_xml = None

M_NS = "http://schemas.openxmlformats.org/officeDocument/2006/math"
W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
_OMML_OPEN = '<m:oMath xmlns:m="%s" xmlns:w="%s">' % (M_NS, W_NS)

# ----- Bảng ký hiệu LaTeX -> Unicode ------------------------------------- #
_SYMBOLS = {
    "times": "×", "div": "÷", "cdot": "·", "ast": "∗", "star": "⋆",
    "pm": "±", "mp": "∓", "oplus": "⊕", "otimes": "⊗", "odot": "⊙",
    "leq": "≤", "le": "≤", "leqslant": "≤", "geq": "≥", "ge": "≥",
    "geqslant": "≥", "neq": "≠", "ne": "≠", "approx": "≈", "equiv": "≡",
    "sim": "∼", "simeq": "≃", "cong": "≅", "propto": "∝", "ll": "≪",
    "gg": "≫", "lt": "<", "gt": ">", "eq": "=",
    "subset": "⊂", "supset": "⊃", "subseteq": "⊆", "supseteq": "⊇",
    "subsetneq": "⊊", "supsetneq": "⊋", "in": "∈", "notin": "∉",
    "ni": "∋", "cup": "∪", "cap": "∩", "setminus": "∖", "emptyset": "∅",
    "varnothing": "∅", "forall": "∀", "exists": "∃", "nexists": "∄",
    "partial": "∂", "nabla": "∇", "perp": "⊥", "parallel": "∥",
    "angle": "∠", "measuredangle": "∡", "triangle": "△", "square": "□",
    "because": "∵", "therefore": "∴", "mid": "∣", "nmid": "∤",
    "to": "→", "gets": "←", "mapsto": "↦", "rightarrow": "→",
    "leftarrow": "←", "leftrightarrow": "↔", "Rightarrow": "⇒",
    "Leftarrow": "⇐", "Leftrightarrow": "⇔", "longrightarrow": "⟶",
    "longleftarrow": "⟵", "implies": "⇒", "iff": "⇔", "uparrow": "↑",
    "downarrow": "↓", "updownarrow": "↕", "rightleftharpoons": "⇌",
    "infty": "∞", "partial": "∂", "hbar": "ℏ", "ell": "ℓ", "Re": "ℜ", "Im": "ℑ",
    "aleph": "ℵ", "prime": "′", "degree": "°", "circ": "°", "bullet": "•",
    "sum": "∑", "prod": "∏", "coprod": "∐", "int": "∫", "iint": "∬",
    "iiint": "∭", "oint": "∮",
    "alpha": "α", "beta": "β", "gamma": "γ", "delta": "δ", "epsilon": "ϵ",
    "varepsilon": "ε", "zeta": "ζ", "eta": "η", "theta": "θ",
    "vartheta": "ϑ", "iota": "ι", "kappa": "κ", "lambda": "λ", "mu": "μ",
    "nu": "ν", "xi": "ξ", "omicron": "ο", "pi": "π", "varpi": "ϖ",
    "rho": "ρ", "varrho": "ϱ", "sigma": "σ", "varsigma": "ς", "tau": "τ",
    "upsilon": "υ", "phi": "ϕ", "varphi": "φ", "chi": "χ", "psi": "ψ",
    "omega": "ω", "Gamma": "Γ", "Delta": "Δ", "Theta": "Θ", "Lambda": "Λ",
    "Xi": "Ξ", "Pi": "Π", "Sigma": "Σ", "Upsilon": "Υ", "Phi": "Φ",
    "Psi": "Ψ", "Omega": "Ω",
    "ldots": "…", "cdots": "⋯", "dots": "…", "vdots": "⋮", "ddots": "⋱",
    "langle": "⟨", "rangle": "⟩", "lfloor": "⌊", "rfloor": "⌋",
    "lceil": "⌈", "rceil": "⌉", "lbrace": "{", "rbrace": "}",
    "dollar": "$", "percent": "%", "amp": "&", "#": "#", "_": "_",
    "overrightarrow": "⃗",
}

_FUNCTIONS = {
    "lim": "lim", "log": "log", "ln": "ln", "lg": "lg", "exp": "exp",
    "sin": "sin", "cos": "cos", "tan": "tan", "cot": "cot", "sec": "sec",
    "csc": "csc", "arcsin": "arcsin", "arccos": "arccos", "arctan": "arctan",
    "sinh": "sinh", "cosh": "cosh", "tanh": "tanh", "det": "det",
    "gcd": "gcd", "max": "max", "min": "min", "sup": "sup", "inf": "inf",
}

# Regex phát hiện công thức trong văn bản thường (không có $...$):
#  - lệnh LaTeX \\frac, \\sqrt, \\times…
#  - chỉ số trên/dưới: x^2, x^{n+1}, a_1, a_{ij}
_HAS_LATEX = re.compile(
    r"\\[a-zA-Z]{2,}"
    r"|\^"
    r"|(?<=[A-Za-z0-9\)\]])_\{?[A-Za-z0-9]"
)

# Đóng gói công thức bằng $ ... $, $$ ... $$, \( ... \), \[ ... \]
_DELIM_RE = re.compile(
    r"\$\$(.+?)\$\$|\$(.+?)\$|\\\((.+?)\\\)|\\\[(.+?)\\\]",
    re.S,
)

# Ký tự điều khiển không hợp lệ trong XML (Word từ chối nếu còn sót)
_CONTROL_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


def _sanitize(text: str) -> str:
    return _CONTROL_RE.sub("", str(text or ""))


def _xml_escape(s: str) -> str:
    return (
        str(s)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def _mr(text: str) -> str:
    """Một run toán học <m:r><m:t>…</m:t></m:r>."""
    if not text:
        return ""
    return '<m:r><m:t xml:space="preserve">%s</m:t></m:r>' % _xml_escape(_sanitize(text))


def has_math(text: str) -> bool:
    """Kiểm tra nhanh xem văn bản có chứa công thức cần convert không."""
    t = _sanitize(text)
    if not t:
        return False
    if "$" in t or "\\(" in t or "\\[" in t:
        return True
    return bool(_HAS_LATEX.search(t))


def _read_group(expr: str, i: int):
    """Đọc một "group" tại vị trí i: ``{...}`` (có lồng nhau) hoặc 1 ký tự.

    Trả về (nội dung, vị trí kế tiếp) hoặc (None, i) nếu không có group.
    """
    n = len(expr)
    if i >= n:
        return None, i
    if expr[i] == "{":
        depth = 0
        for k in range(i, n):
            c = expr[k]
            if c == "\\" and k + 1 < n:
                continue  # bỏ qua ký tự đã escape
            if c == "{":
                depth += 1
            elif c == "}":
                depth -= 1
                if depth == 0:
                    return expr[i + 1 : k], k + 1
        return expr[i + 1 :], n  # thiếu dấu } — lấy hết phần còn lại
    if expr[i] == "\\":
        m = re.match(r"\\[a-zA-Z]+", expr[i:])
        if m:
            return m.group(0), i + len(m.group(0))
        return expr[i : i + 2], i + 2
    if expr[i].isspace():
        return None, i
    return expr[i], i + 1


def _tokenize(expr: str):
    """Tách biểu thức thành list ("text", s) / ("math", inner_xml).

    ``inner_xml`` là XML con của <m:oMath> (chưa bọc oMath).
    """
    items = []
    buf = []
    n = len(expr)
    i = 0

    def flush():
        if buf:
            items.append(("text", "".join(buf)))
            del buf[:]

    def take_base():
        """Lấy "atom" đứng trước làm base cho ^/_ (vd x trong x^2)."""
        if buf:
            m = re.search(r"([A-Za-z0-9\)\]]+)$", "".join(buf))
            if m:
                base = m.group(1)
                del buf[-len(base) :]
                return base
        return None

    while i < n:
        c = expr[i]
        if c == "\\":
            m = _COMMAND_RE.match(expr, i)
            if m:
                cmd = m.group(1)
                j = m.end()
                if cmd in ("frac", "dfrac", "tfrac", "cfrac"):
                    g1, j1 = _read_group(expr, j)
                    if g1 is not None:
                        g2, j2 = _read_group(expr, j1)
                        if g2 is not None:
                            flush()
                            items.append((
                                "math",
                                "<m:f><m:num>%s</m:num><m:den>%s</m:den></m:f>"
                                % (_inner(g1), _inner(g2)),
                            ))
                            i = j2
                            continue
                elif cmd == "binom":
                    g1, j1 = _read_group(expr, j)
                    if g1 is not None:
                        g2, j2 = _read_group(expr, j1)
                        if g2 is not None:
                            flush()
                            items.append((
                                "math",
                                "<m:d><m:dPr><m:begChr m:val=\"(\"/><m:endChr m:val=\")\"/></m:dPr>"
                                "<m:e><m:f><m:num>%s</m:num><m:den>%s</m:den></m:f></m:e></m:d>"
                                % (_inner(g1), _inner(g2)),
                            ))
                            i = j2
                            continue
                elif cmd == "sqrt":
                    k = j
                    idx = None
                    if k < n and expr[k] == "[":
                        close = expr.find("]", k)
                        if close != -1:
                            idx = expr[k + 1 : close]
                            k = close + 1
                    g, j2 = _read_group(expr, k)
                    if g is not None:
                        flush()
                        deg = _inner(idx) if idx else ""
                        rad_pr = '<m:radPr><m:degHide m:val="1"/></m:radPr>' if not idx else ""
                        items.append((
                            "math",
                            "<m:rad>%s<m:deg>%s</m:deg><m:e>%s</m:e></m:rad>"
                            % (rad_pr, deg, _inner(g)),
                        ))
                        i = j2
                        continue
                elif cmd == "overline":
                    g, j2 = _read_group(expr, j)
                    if g is not None:
                        flush()
                        items.append((
                            "math",
                            "<m:bar><m:barPr><m:pos m:val=\"top\"/></m:barPr><m:e>%s</m:e></m:bar>"
                            % _inner(g),
                        ))
                        i = j2
                        continue
                elif cmd == "underline":
                    g, j2 = _read_group(expr, j)
                    if g is not None:
                        flush()
                        items.append((
                            "math",
                            "<m:bar><m:barPr><m:pos m:val=\"bot\"/></m:barPr><m:e>%s</m:e></m:bar>"
                            % _inner(g),
                        ))
                        i = j2
                        continue
                elif cmd in ("vec", "hat", "widehat", "widetilde", "overbrace", "underbrace"):
                    g, j2 = _read_group(expr, j)
                    if g is not None:
                        flush()
                        # Phai dung ky tu dau COMBINING (U+0302...) — neu dung
                        # ASCII "^" Word se ve dau mu lech/kem dep.
                        acc = {"vec": "⃗", "hat": "̂", "widehat": "̂",
                               "widetilde": "̃", "overbrace": "⏞", "underbrace": "⏟"}.get(cmd, "̂")
                        items.append((
                            "math",
                            "<m:acc><m:accPr><m:chr m:val=\"%s\"/></m:accPr><m:e>%s</m:e></m:acc>"
                            % (_xml_escape(acc), _inner(g)),
                        ))
                        i = j2
                        continue
                elif cmd in ("text", "textrm", "textbf", "textit", "textup", "mathrm", "mathbf", "mathit", "operatorname"):
                    g, j2 = _read_group(expr, j)
                    if g is not None:
                        buf.append(g)
                        i = j2
                        continue
                elif cmd == "mathbb":
                    g, j2 = _read_group(expr, j)
                    if g is not None:
                        bb = {"R": "ℝ", "N": "ℕ", "Z": "ℤ", "Q": "ℚ", "C": "ℂ", "P": "ℙ", "H": "ℍ", "E": "𝔼"}
                        flush()
                        items.append(("math", _mr(bb.get(g.strip(), g.strip()))))
                        i = j2
                        continue
                elif cmd in ("mathcal", "mathfrak", "mathscr", "mathsf", "mathtt", "bm", "boldsymbol", "hat", "bar"):
                    # mất trang trí, giữ nội dung (hat/bar đã xử lý ở trên)
                    g, j2 = _read_group(expr, j)
                    if g is not None:
                        buf.append(g)
                        i = j2
                        continue
                elif cmd in ("left", "right"):
                    # bỏ qua \left/\right, ký tự phân cách theo sau được giữ lại
                    i = j
                    continue
                elif cmd in ("quad", "qquad"):
                    buf.append("\u2003")
                    i = j
                    continue
                elif cmd in ("hspace", "space", "!"):
                    buf.append(" ")
                    i = j if cmd != "!" else j - 1
                    continue
                elif cmd in _FUNCTIONS:
                    flush()
                    items.append(("math", _mr(_FUNCTIONS[cmd])))
                    i = j
                    continue
                elif cmd in _SYMBOLS:
                    flush()
                    items.append(("math", _mr(_SYMBOLS[cmd])))
                    i = j
                    continue
                elif cmd in ("begin", "end"):
                    g, j2 = _read_group(expr, j)
                    i = j2 if g is not None else j
                    continue
                else:
                    # lệnh không biết: nếu có group thì giữ nội dung group,
                    # nếu không thì in nguyên tên lệnh (bỏ backslash)
                    g, j2 = _read_group(expr, j)
                    if g:
                        buf.append(g)
                        i = j2
                    else:
                        buf.append(cmd)
                        i = j
                    continue
            else:
                # \{ \} \% \\ \, v.v.
                if i + 1 < n:
                    nxt = expr[i + 1]
                    if nxt in "{}%$&#_":
                        buf.append(nxt)
                        i += 2
                        continue
                    if nxt == "\\":
                        buf.append(" ")
                        i += 2
                        continue
                    if nxt == ",":
                        buf.append(" ")
                        i += 2
                        continue
                buf.append(c)
                i += 1
                continue
        if c in "^_":
            base = take_base()
            if base is None and items and items[-1][0] == "math":
                # bọc nguyên phương trình đứng trước thành base (vd \frac{a}{b}^2)
                prev = items.pop()[1]
                kind_base = ("<m:e>%s</m:e>" % prev, True)
            else:
                kind_base = (base, False) if base else (None, False)
            base_xml, from_prev = kind_base
            # đọc chỉ số: {…} hoặc 1 ký tự
            g, j2 = _read_group(expr, i + 1)
            if g is None or (g and g.strip() == "" ):
                if i + 1 < n and not expr[i + 1].isspace():
                    g = expr[i + 1]
                    j2 = i + 2
                else:
                    # không có chỉ số -> giữ nguyên ký tự
                    buf.append(c)
                    i += 1
                    continue
            if base_xml is None:
                buf.append(c)
                i += 1
                continue
            flush()
            if c == "^":
                items.append((
                    "math",
                    "<m:sSup><m:e>%s</m:e><m:sup>%s</m:sup></m:sSup>"
                    % (base_xml if from_prev else _inner(base_xml), _inner(g)),
                ))
            else:
                items.append((
                    "math",
                    "<m:sSub><m:e>%s</m:e><m:sub>%s</m:sub></m:sSub>"
                    % (base_xml if from_prev else _inner(base_xml), _inner(g)),
                ))
            i = j2
            continue
        if c == "'":
            # dấu phẩy đạo hàm: x' hoặc x'^2 -> gộp vào chỉ số trên
            base = take_base()
            if base:
                flush()
                # xem tiếp có ^ hay không
                if i + 1 < n and expr[i + 1] == "^":
                    g, j2 = _read_group(expr, i + 2)
                    sup = (_inner(g) if g else "") + _mr("′")
                    i = j2 if g else i + 2
                else:
                    sup = _mr("′")
                    i += 1
                items.append((
                    "math",
                    "<m:sSup><m:e>%s</m:e><m:sup>%s</m:sup></m:sSup>"
                    % (_inner(base), sup),
                ))
                continue
            buf.append(c)
            i += 1
            continue
        buf.append(c)
        i += 1

    flush()
    return items


_COMMAND_RE = re.compile(r"\\([a-zA-Z]+)")


def _inner(expr: str) -> str:
    """XML con cho 1 group (text -> m:r, công thức lồng giữ nguyên)."""
    parts = []
    for kind, val in _tokenize(expr):
        parts.append(_mr(val) if kind == "text" else val)
    return "".join(parts)


def split_rich(text: str):
    """Tách văn bản thành các đoạn ("text", s) / ("math", inner_xml).

    Các đoạn math liền kề được gộp thành một phương trình duy nhất.
    """
    text = _sanitize(text)
    raw = []
    pos = 0
    for m in _DELIM_RE.finditer(text):
        if m.start() > pos:
            raw.append(("text", text[pos : m.start()]))
        inner = m.group(1) or m.group(2) or m.group(3) or m.group(4) or ""
        raw.append(("math", _inner(inner)))
        pos = m.end()
    if pos < len(text):
        raw.append(("text", text[pos:]))

    out = []
    for kind, val in raw:
        if kind == "text" and _HAS_LATEX.search(val):
            out.extend(_tokenize(val))
        else:
            out.append((kind, val))

    # gộp các đoạn math liền kề
    merged = []
    for kind, val in out:
        if kind == "math" and merged and merged[-1][0] == "math":
            merged[-1] = ("math", merged[-1][1] + val)
        else:
            merged.append((kind, val))
    return merged


def add_rich_runs(paragraph, text: str, bold=False, italic=False):
    """Ghi ``text`` vào paragraph: văn bản thường -> run, công thức -> oMath."""
    text = _sanitize(text)
    if parse_xml is None or not has_math(text):
        if text:
            run = paragraph.add_run(text)
            run.bold = bool(bold)
            run.italic = bool(italic)
        return
    for kind, val in split_rich(text):
        if kind == "text":
            if val:
                run = paragraph.add_run(val)
                run.bold = bool(bold)
                run.italic = bool(italic)
        else:
            if not val:
                continue
            try:
                el = parse_xml(_OMML_OPEN + val + "</m:oMath>")
                paragraph._p.append(el)
            except Exception:
                # fallback: hiện chuỗi gốc thay vì mất nội dung
                run = paragraph.add_run(text)
                run.bold = bool(bold)
                run.italic = bool(italic)
                return
