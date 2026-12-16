"""
Offline math rendering support (KaTeX bundled inside eduplay/resources/katex).

Every math surface used to point at the KaTeX CDN, so on machines without
internet (this is the OFFLINE edition) formulas silently degraded to raw
LaTeX such as ``\\frac{13}{xy}``. This module inlines the whole KaTeX bundle
(CSS with fonts embedded as data: URLs + minified JS + auto-render) into any
HTML document, so formulas render without any network access.

Public API:
    * ``build_offline_math_head``  -> `<style>`/`<script>` head block (cached)
    * ``inject_offline_math``      -> idempotently inserts that block into HTML
    * ``math_assets_available``    -> True when the bundled assets are present
    * ``MATH_PLACEHOLDER``         -> safe template token, replaced by
                                      ``inject``-equivalent text after template
                                      rendering (use this inside Jinja/f-string
                                      templates, never raw ``$``-heavy JS)
    * ``expand_math_placeholder``  -> replaces that token in a rendered string
"""
from __future__ import annotations

import base64
import re
from pathlib import Path

_KATEX_DIR_EXP = "eduplay/resources/katex"
# Relative to this file: eduplay/core/math_render.py -> eduplay/resources/katex
_KATEX_DIR_LOCAL = Path(__file__).resolve().parent.parent / "resources" / "katex"

# Sentinels used across templates; injection replaces them post-render.
MATH_PLACEHOLDER = "___EDUPLAY_OFFLINE_MATH_HEAD___"

_MATH_HEAD_SIGNATURE = "__EDUPLAY_MATH_INLINE__"

_KATEX_VERSION = "0.16.8"

_AUTORUN_JS = r"""
(function () {
  var _render = function (root) {
    if (typeof window.renderMathInElement !== "function") { return false; }
    try { return !!window.renderMathInElement(root || document.body, {
      delimiters: [
        { left: "$$", right: "$$", display: true },
        { left: "$", right: "$", display: false },
        { left: "\\(", right: "\\)", display: false },
        { left: "\\[", right: "\\]", display: true }
      ],
      throwOnError: false
    }); }
    catch (e) { return false; }
  };
  window.__EDUPLAY_RENDER_FORMULAS = _render;

  // ---------------------------------------------------------------------
  // Raw LaTeX support: questions written as "Câu 13: \frac{3}{2} + ..."
  // (no $...$ delimiters) must still render. We detect LaTeX command runs
  // anywhere inside a text node and wrap only that run in $...$.
  // ---------------------------------------------------------------------
  var _LATEX_COMMANDS = {
    frac:1, dfrac:1, tfrac:1, cfrac:1, sqrt:1, sum:1, prod:1, coprod:1, int:1, iint:1, iiint:1,
    oint:1, lim:1, log:1, ln:1, lg:1, exp:1, sin:1, cos:1, tan:1, cot:1, sec:1, csc:1,
    arcsin:1, arccos:1, arctan:1, sinh:1, cosh:1, tanh:1, det:1, gcd:1, mod:1, bmod:1,
    alpha:1, beta:1, gamma:1, delta:1, epsilon:1, varepsilon:1, zeta:1, eta:1, theta:1,
    vartheta:1, iota:1, kappa:1, lambda:1, mu:1, nu:1, xi:1, omicron:1, pi:1, varpi:1,
    rho:1, varrho:1, sigma:1, varsigma:1, tau:1, upsilon:1, phi:1, varphi:1, chi:1, psi:1,
    omega:1, Gamma:1, Delta:1, Theta:1, Lambda:1, Xi:1, Pi:1, Sigma:1, Upsilon:1, Phi:1,
    Psi:1, Omega:1,
    infty:1, pm:1, mp:1, times:1, div:1, cdot:1, ast:1, star:1, circ:1, bullet:1, oplus:1,
    otimes:1, odot:1, leq:1, le:1, geq:1, ge:1, neq:1, ne:1, approx:1, equiv:1, sim:1,
    simeq:1, cong:1, propto:1, ll:1, gg:1, subset:1, supset:1, subseteq:1, supseteq:1,
    subsetneq:1, supsetneq:1, in:1, notin:1, ni:1, cup:1, cap:1, setminus:1, emptyset:1,
    varnothing:1, forall:1, exists:1, nexists:1, partial:1, nabla:1, perp:1, parallel:1,
    angle:1, triangle:1, degree:1, measuredangle:1, because:1, therefore:1,
    to:1, gets:1, mapsto:1, rightarrow:1, leftarrow:1, leftrightarrow:1, Rightarrow:1,
    Leftarrow:1, Leftrightarrow:1, longrightarrow:1, longleftarrow:1, implies:1, iff:1,
    uparrow:1, downarrow:1, updownarrow:1, rightleftharpoons:1, leftrightharpoons:1,
    xrightarrow:1, xleftarrow:1, overrightarrow:1, overleftarrow:1, vec:1, hat:1, bar:1,
    overline:1, underline:1, widehat:1, widetilde:1, overbrace:1, underbrace:1,
    text:1, textrm:1, textbf:1, textit:1, textup:1, mathrm:1, mathbf:1, mathit:1,
    mathbb:1, mathcal:1, mathfrak:1, operatorname:1, left:1, right:1, quad:1, qquad:1,
    hspace:1, space:1, begin:1, end:1, boxed:1, overset:1, underset:1, stackrel:1,
    binom:1, choose:1, ldots:1, cdots:1, dots:1, vdots:1, ddots:1, prime:1,
    percent:1, dollar:1, amp:1, lbrace:1, rbrace:1, langle:1, rangle:1, lfloor:1,
    rfloor:1, lceil:1, rceil:1, mid:1, nmid:1, leqslant:1, geqslant:1, lt:1, gt:1, eq:1
  };

  var _MATH_CHAR = /[\x20-\x7E\u00B0\u00B1\u00D7\u00F7\u0370-\u03FF\u2070-\u209F\u2190-\u21FF\u2200-\u22FF]/;
  var _LETTER_CHAR = /[A-Za-z\u00C0-\u024F\u1E00-\u1EFF]/;
  var _SPACE_CHAR = /\s/;

  var _commandRe = /\\[A-Za-z]{2,}/g;

  var _findLatexRuns = function (text) {
    var candidates = [];
    var match;
    _commandRe.lastIndex = 0;
    while ((match = _commandRe.exec(text)) !== null) {
      if (_LATEX_COMMANDS[match[0].slice(1)]) { candidates.push(match.index); }
    }
    // Also catch sub/superscript formulas without a command, e.g. "x^{2}".
    var scriptRe = /[\^_]\{/g;
    while ((match = scriptRe.exec(text)) !== null) {
      var scriptStart = match.index;
      if (scriptStart > 0) {
        var prevChar = text.charAt(scriptStart - 1);
        if (/[A-Za-z0-9)\]]/.test(prevChar)) { scriptStart -= 1; }
      }
      candidates.push(scriptStart);
    }
    // Fix 2026-12-16: also catch BARE sub/superscripts without braces, e.g.
    // "3x^2 + 2x - 5", "e^x + 1", "a_n + 1" — AI/user input often skips
    // the braces and those stayed as raw text in exported games.
    var bareScriptRe = /[\^_](?=[^\s{])/g;
    while ((match = bareScriptRe.exec(text)) !== null) {
      var bIdx = match.index;
      if (text.charAt(bIdx + 1) === "{") { continue; }
      if (bIdx > 0) {
        var bPrev = text.charAt(bIdx - 1);
        if (/[A-Za-z0-9)\]]/.test(bPrev)) { bIdx -= 1; }
      }
      candidates.push(bIdx);
    }
    // Also catch standalone math operators: = + - × ÷ < > ≤ ≥ ≠ ≈ ± ∓ · ⋅ ∞ π ² ³ °
    var _OP_RE = /[=+\-×÷<>\u2264\u2265\u2260\u2248\u00b1\u2213\u00b7\u22c5\u221e\u03c0\u00b2\u00b3\u00b9\u2070-\u209f]/g;
    while ((match = _OP_RE.exec(text)) !== null) {
      var opStart = match.index;
      var prev = opStart > 0 ? text.charAt(opStart - 1) : '';
      var next = opStart + 1 < text.length ? text.charAt(opStart + 1) : '';
      var isMath = (prev === '' || _SPACE_CHAR.test(prev) || _MATH_CHAR.test(prev) || /\d/.test(prev)) &&
                   (next === '' || _SPACE_CHAR.test(next) || _MATH_CHAR.test(next) || /\d/.test(next));
      if (isMath) { candidates.push(opStart); }
    }
    candidates.sort(function (a, b) { return a - b; });

    var runs = [];
    for (var c = 0; c < candidates.length; c++) {
      var start = candidates[c];
      // Pull in a leading coefficient/operator glued to the formula so
      // "3x^{2}" becomes one math run instead of "3" + "x^{2}".
      var prevEnd = runs.length ? runs[runs.length - 1].end : 0;
      while (start > prevEnd && !_SPACE_CHAR.test(text.charAt(start - 1)) && _MATH_CHAR.test(text.charAt(start - 1))) { start -= 1; }
      if (runs.length && start < runs[runs.length - 1].end) { continue; }
      var end = start;
      var depth = 0;
      var i = start;
      while (i < text.length) {
        var ch = text.charAt(i);
        if (depth > 0) {
          if (ch === "{") { depth += 1; }
          else if (ch === "}") { depth -= 1; }
          i += 1;
          end = i;
          continue;
        }
        if (ch === "{") {
          depth = 1;
          i += 1;
          end = i;
          continue;
        }
        if (_SPACE_CHAR.test(ch)) {
          var j = i;
          while (j < text.length && _SPACE_CHAR.test(text.charAt(j))) { j += 1; }
          if (j >= text.length) { break; }
          var next = text.charAt(j);
          if (next === "\\") {
            i = j;
            end = i;
            continue;
          }
          if (!_MATH_CHAR.test(next)) { break; }
          if (_LETTER_CHAR.test(next)) {
            var k = j;
            while (k < text.length && _LETTER_CHAR.test(text.charAt(k))) { k += 1; }
            if ((k - j) > 1 && text.charAt(j - 1) !== "\\") { break; }
          }
          i = j;
          end = i;
          continue;
        }
        if (!_MATH_CHAR.test(ch)) { break; }
        if (_LETTER_CHAR.test(ch)) {
          var w = i;
          while (w < text.length && _LETTER_CHAR.test(text.charAt(w))) { w += 1; }
          i = w;
          end = i;
          continue;
        }
        i += 1;
        end = i;
      }
      while (end > start && _SPACE_CHAR.test(text.charAt(end - 1))) { end -= 1; }
      if (end > start) {
        runs.push({ start: start, end: end });
      }
    }
    return runs;
  };

  var _skipTextNode = function (node) {
    var parent = node.parentNode;
    if (!parent || parent.nodeType !== 1) { return true; }
    var tag = parent.nodeName ? parent.nodeName.toUpperCase() : "";
    if (tag === "SCRIPT" || tag === "STYLE" || tag === "NOSCRIPT" || tag === "TEXTAREA" ||
        tag === "CODE" || tag === "PRE" || tag === "OPTION" || tag === "MATH") {
      return true;
    }
    try {
      if (parent.closest && (parent.closest(".katex") || parent.closest(".eduplay-math-keypad") || parent.closest(".eduplay-inline-math"))) {
        return true;
      }
    } catch (e) {}
    return false;
  };

  var _normalizeMathText = function (t) {
    // Fix 2026-12-16: mirror of the Python normalize_math_text — brace-less
    // exponent/subscript groups and \frac(a)(b) into valid LaTeX before the
    // run scanner + KaTeX see the text.
    t = t.replace(/\^\s*\(([^()]*)\)/g, "^{$1}");
    t = t.replace(/_\s*\(([^()]*)\)/g, "_{$1}");
    t = t.replace(/\\frac\s*\(([^()]*)\)\s*\(([^()]*)\)/g, "\\frac{$1}{$2}");
    return t;
  };

  var _wrapRawLatex = function (root) {
    if (!root || root.nodeType !== 1) { return 0; }
    var walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT, null, false);
    var node;
    var targets = [];
    while ((node = walker.nextNode())) {
      var text = node.textContent || "";
      if (!text || text.indexOf("$") !== -1) { continue; }
      if (text.indexOf("\\") === -1 && !/[\\^_=]/.test(text)) { continue; }
      if (_skipTextNode(node)) { continue; }
      targets.push(node);
    }
    var replaced = 0;
    targets.forEach(function (textNode) {
      var text = _normalizeMathText(textNode.textContent || "");
      if (text !== (textNode.textContent || "")) { textNode.textContent = text; }
      var runs = _findLatexRuns(text);
      if (!runs.length) { return; }
      var frag = document.createDocumentFragment();
      var cursor = 0;
      runs.forEach(function (run) {
        if (run.start > cursor) {
          frag.appendChild(document.createTextNode(text.slice(cursor, run.start)));
        }
        var span = document.createElement("span");
        span.className = "eduplay-inline-math";
        span.textContent = "$" + text.slice(run.start, run.end) + "$";
        frag.appendChild(span);
        cursor = run.end;
      });
      if (cursor < text.length) {
        frag.appendChild(document.createTextNode(text.slice(cursor)));
      }
      try {
        textNode.parentNode.replaceChild(frag, textNode);
        replaced += 1;
      } catch (e) {}
    });
    return replaced;
  };
  window.__EDUPLAY_WRAP_RAW_LATEX = _wrapRawLatex;
  window.__EDUPLAY_FIND_LATEX_RUNS = _findLatexRuns;

  var _pending = false;
  var _debouncedRender = function () {
    if (_pending) { return; }
    _pending = true;
    setTimeout(function () {
      _pending = false;
      _wrapRawLatex(document.body);
      _render(document.body);
    }, 200);
  };

  var _installObserver = function () {
    try {
      if (typeof MutationObserver !== "function") { return; }
      var obs = new MutationObserver(function (mutations) {
        for (var i = 0; i < mutations.length; i++) {
          var target = mutations[i].target;
          if (target && target.nodeType === 1) {
            try {
              if (target.closest && (target.closest(".katex") || target.closest(".eduplay-math-keypad"))) { return; }
            } catch (e) {}
          }
        }
        _debouncedRender();
      });
      var root = document.body || document.documentElement;
      obs.observe(root, { childList: true, subtree: true, characterData: true });
      window.__EDUPLAY_MATH_OBSERVER = obs;
    } catch (e) {}
  };

  var _start = function () {
    _wrapRawLatex(document.body);
    _render(document.body);
    _installObserver();
  };

  if (document.readyState === "complete" || document.readyState === "interactive") {
    _start();
  } else {
    document.addEventListener("DOMContentLoaded", _start);
  }
  window.addEventListener("load", _start);
})();
"""

# ---------------------------------------------------------------------------
# In-game math/chemistry keypad for answer <input> fields.
#
# Generated games (fishing, quiz, millionaire, ...) render their answer inputs
# from JavaScript, so the helper auto-attaches itself to every
# ``.text-input`` / ``.inline-blank-input`` field and inserts LaTeX at the
# caret. It is bundled together with KaTeX so previews and exports both get it
# with no network access.
# ---------------------------------------------------------------------------
_MATH_INPUT_CSS = r"""
/* The wrapper *is* the text box frame (same look as the app's answer box):
   a single rounded border with the ∑ button sitting inside it. */
.eduplay-math-input-wrap {
  display: flex;
  flex-direction: column;
  align-items: stretch;
  justify-content: flex-start;
  gap: 6px;
  width: min(92%, 560px);
  max-width: 100%;
  margin: 0 auto;
  padding: 8px 12px 10px;
  border: 1px solid rgba(147, 197, 253, 0.75);
  border-radius: 12px;
  background: rgba(255, 255, 255, 0.96);
  box-shadow: 0 10px 22px rgba(148, 163, 184, 0.16);
  box-sizing: border-box;
  grid-column: 1 / -1;
  text-align: left;
  transition: border-color 150ms ease, box-shadow 150ms ease;
}
.eduplay-math-input-wrap:focus-within {
  border-color: #93A5F8;
  box-shadow: 0 0 0 4px rgba(147, 165, 248, 0.16), 0 12px 24px rgba(148, 163, 184, 0.18);
}
.eduplay-math-input-wrap:has(> .text-input.input-incorrect) {
  border-color: #F04438;
  background: rgba(254, 242, 242, 0.96);
  box-shadow: 0 0 0 4px rgba(240, 68, 56, 0.16), 0 12px 22px rgba(15, 23, 42, 0.12);
}
.eduplay-math-input-header {
  display: flex;
  align-items: center;
  justify-content: flex-start;
  padding-bottom: 4px;
  border-bottom: 1px solid #f1f5f9;
}
.eduplay-math-input-wrap > .text-input {
  flex: 1 1 auto;
  width: 100%;
  min-width: 100%;
  max-width: 100%;
  margin: 0;
  padding: 4px 0;
  border: none;
  border-radius: 0;
  background: transparent;
  color: inherit;
  font-family: inherit;
  font-size: 1rem;
  line-height: 1.6;
  box-shadow: none;
  outline: none;
  resize: none;
  box-sizing: border-box;
}
.eduplay-math-input-wrap > textarea.text-input {
  min-height: 76px;
  max-height: 240px;
  overflow-y: auto;
  white-space: pre-wrap;
  word-break: break-word;
  overflow-wrap: break-word;
}
.eduplay-math-editor {
  flex: 1 1 auto;
  width: 100%;
  min-width: 100%;
  max-width: 100%;
  margin: 0;
  padding: 6px 0;
  border: none;
  background: transparent;
  color: inherit;
  font-family: inherit;
  font-size: 1.05rem;
  line-height: 1.6;
  outline: none;
  box-sizing: border-box;
  min-height: 76px;
  max-height: 240px;
  overflow-y: auto;
  white-space: pre-wrap;
  word-break: break-word;
  user-select: text;
  cursor: text;
  position: relative;
  text-align: left !important;
  direction: ltr !important;
}
.eduplay-math-editor::before {
  content: "";
  display: none !important;
}
.eduplay-math-editor[data-empty="true"]::before {
  content: attr(data-placeholder);
  display: block !important;
  position: absolute;
  left: 0;
  top: 6px;
  color: #94a3b8;
  pointer-events: none;
  user-select: none;
  white-space: nowrap;
}
.eduplay-math-editor[data-empty="false"]::before {
  display: none !important;
  content: "" !important;
}
.eduplay-math-editor:focus {
  outline: none;
}
.eduplay-math-struct {
  display: inline-flex;
  vertical-align: middle;
  margin: 0 2px;
  user-select: none;
}
.eduplay-math-frac {
  display: inline-flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  vertical-align: -0.55em;
  padding: 0 2px;
  line-height: 1.1;
  font-size: 0.95em;
}
.eduplay-math-bar {
  display: block;
  width: 100%;
  min-width: 18px;
  height: 1.5px;
  background: currentColor;
  margin: 2px 0;
  border-radius: 1px;
}
.eduplay-math-slot {
  display: inline-block;
  min-width: 18px;
  min-height: 20px;
  padding: 1px 4px;
  text-align: center;
  outline: none;
  user-select: text;
  cursor: text;
  border-radius: 4px;
  font-family: inherit;
  box-sizing: border-box;
  line-height: 1.2;
}
.eduplay-math-slot:empty,
.eduplay-math-slot[data-empty="true"] {
  border: 1px dashed #93c5fd;
  background: rgba(238, 242, 255, 0.7);
}
.eduplay-math-slot:focus {
  border: 1.5px solid #10b981 !important;
  background: #ffffff !important;
  box-shadow: 0 0 0 2px rgba(16, 185, 129, 0.2);
}
.eduplay-math-sqrt {
  display: inline-flex;
  align-items: flex-end;
  vertical-align: -0.2em;
  padding: 0 2px;
}
.eduplay-math-sqrt-sym {
  font-size: 1.25em;
  line-height: 1;
  margin-right: 1px;
  user-select: none;
}
.eduplay-math-sqrt > .eduplay-math-slot {
  border-top: 1.5px solid currentColor;
  border-top-left-radius: 0;
  margin-top: 1px;
}
.eduplay-math-sup {
  display: inline-flex;
  vertical-align: super;
  font-size: 0.8em;
  margin-left: 1px;
}
.eduplay-math-sup > .eduplay-math-slot {
  min-width: 14px;
  min-height: 16px;
  padding: 0 2px;
}
.eduplay-math-sub {
  display: inline-flex;
  vertical-align: sub;
  font-size: 0.8em;
  margin-left: 1px;
}
.eduplay-math-sub > .eduplay-math-slot {
  min-width: 14px;
  min-height: 16px;
  padding: 0 2px;
}
.eduplay-math-input-wrap-inline {
  display: inline-flex;
  flex-direction: row;
  width: auto;
  max-width: 100%;
  margin: 4px 0;
  padding: 3px 6px 3px 2px;
  gap: 4px;
  border-radius: 10px;
  vertical-align: middle;
  align-items: center;
  box-shadow: none;
  grid-column: auto;
}
.eduplay-math-input-wrap-inline > .inline-blank-input {
  flex: 1 1 auto;
  width: clamp(110px, 20vw, 210px);
  min-width: 90px;
  max-width: 100%;
  margin: 0;
  padding: 8px 6px;
  border: none;
  border-radius: 0;
  background: transparent;
  box-shadow: none;
  text-align: center;
}
.eduplay-math-toggle {
  flex: 0 0 auto;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 4px;
  height: 28px;
  padding: 0 8px;
  border-radius: 6px;
  border: 1px solid #c7d2fe;
  background: #eef2ff;
  color: #3730a3;
  font-family: system-ui, "Segoe UI", Arial, sans-serif;
  font-size: 12px;
  font-weight: 700;
  line-height: 1;
  cursor: pointer;
  white-space: nowrap;
  user-select: none;
  transition: all 120ms ease;
}
.eduplay-math-toggle:hover { background: #e0e7ff; border-color: #a5b4fc; }
.eduplay-math-toggle .eduplay-math-sigma { font-size: 13px; font-weight: 800; line-height: 1; }
.eduplay-math-toggle .eduplay-math-arrow { font-size: 9px; opacity: 0.75; }
.eduplay-math-input-wrap-inline > .eduplay-math-toggle {
  width: 26px;
  height: 26px;
  padding: 0;
  font-size: 12px;
}
.eduplay-math-keypad {
  position: fixed;
  z-index: 2147483000;
  width: 320px;
  max-width: calc(100vw - 16px);
  max-height: min(420px, 75vh);
  overflow-y: auto;
  overscroll-behavior: contain;
  -webkit-overflow-scrolling: touch;
  padding: 10px;
  border: 1px solid #cbd5e1;
  border-radius: 12px;
  background: #ffffff;
  box-shadow: 0 16px 40px rgba(15, 23, 42, 0.22);
  font-family: system-ui, "Segoe UI", Arial, sans-serif;
  box-sizing: border-box;
}
.eduplay-math-keypad-title {
  margin: 6px 0 4px;
  color: #64748b;
  font-size: 11px;
  font-weight: 700;
  letter-spacing: 0.02em;
  text-transform: uppercase;
}
.eduplay-math-keypad-title:first-child { margin-top: 0; }
.eduplay-math-keypad-grid {
  display: grid;
  grid-template-columns: repeat(5, minmax(0, 1fr));
  gap: 5px;
  margin-bottom: 8px;
}
.eduplay-math-keypad-grid button {
  height: 32px;
  padding: 0 4px;
  border: 1px solid #e5e7eb;
  border-radius: 6px;
  background: #f8fafc;
  color: #1f2937;
  font-size: 12px;
  font-weight: 600;
  cursor: pointer;
  overflow: hidden;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: all 100ms ease;
}
.eduplay-math-keypad-grid button .katex { font-size: 0.95em; pointer-events: none; }
.eduplay-math-keypad-grid button:hover { background: #e0e7ff; border-color: #a5b4fc; }
.eduplay-math-live-preview {
  flex: 0 0 100%;
  display: none;
  min-height: 0;
  margin-top: 2px;
  padding: 4px 8px;
  border-radius: 8px;
  background: rgba(238, 242, 255, 0.75);
  color: #1e293b;
  font-size: 1.05rem;
  line-height: 1.5;
  text-align: center;
  overflow-x: auto;
  overflow-y: hidden;
}
.eduplay-math-live-preview .katex { font-size: 1.1em; }
/* Word-like equation popover (MathLive), used by every math button. */
.eduplay-ml-pop {
  position: fixed;
  z-index: 2147483000;
  width: 392px;
  max-width: calc(100vw - 16px);
  padding: 10px;
  border: 1px solid #cbd5e1;
  border-radius: 12px;
  background: #ffffff;
  box-shadow: 0 18px 44px rgba(15, 23, 42, 0.22);
  font-family: system-ui, "Segoe UI", Arial, sans-serif;
  box-sizing: border-box;
}
.eduplay-ml-title {
  margin: 0 0 6px;
  color: #64748b;
  font-size: 11px;
  font-weight: 700;
  letter-spacing: 0.02em;
  text-transform: uppercase;
}
math-field.eduplay-ml-field {
  display: block;
  width: 100%;
  min-height: 56px;
  padding: 4px 8px;
  border: 1px solid #e2e8f0;
  border-radius: 9px;
  background: #ffffff;
  color: #0f172a;
  font-size: 22px;
  box-sizing: border-box;
}
math-field.eduplay-ml-field:focus-within { border-color: #93a5f8; }
math-field.eduplay-ml-field::part(virtual-keyboard-toggle),
math-field.eduplay-ml-field::part(menu-toggle) { display: none; }
.eduplay-ml-palette {
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
  margin: 8px 0 6px;
  max-height: 190px;
  overflow-y: auto;
}
.eduplay-ml-palette button {
  min-width: 58px;
  height: 34px;
  padding: 0 8px;
  border: 1px solid #e5e7eb;
  border-radius: 6px;
  background: #f8fafc;
  color: #1f2937;
  font-size: 11.5px;
  font-weight: 600;
  cursor: pointer;
}
.eduplay-ml-palette button .katex { font-size: 1.05em; pointer-events: none; }
.eduplay-ml-palette button:hover { background: #e0e7ff; border-color: #a5b4fc; }
.eduplay-ml-actions {
  display: flex;
  justify-content: flex-end;
  gap: 6px;
  margin-top: 6px;
}
.eduplay-ml-actions button {
  height: 30px;
  padding: 0 14px;
  border-radius: 7px;
  font-size: 12px;
  font-weight: 700;
  cursor: pointer;
}
.eduplay-ml-actions button[data-act="cancel"] {
  border: 1px solid #e2e8f0;
  background: transparent;
  color: #334155;
}
.eduplay-ml-actions button[data-act="cancel"]:hover { background: #f1f5f9; }
.eduplay-ml-actions button[data-act="insert"] {
  border: none;
  background: #10b981;
  color: #ffffff;
}
.eduplay-ml-actions button[data-act="insert"]:hover { background: #0ea371; }
.eduplay-ml-hint { margin-top: 6px; color: #94a3b8; font-size: 10.5px; line-height: 1.4; }
"""

_MATH_INPUT_JS = r"""
(function () {
  if (window.__EDUPLAY_MATH_INPUT_HELPER) { return; }
  window.__EDUPLAY_MATH_INPUT_HELPER = true;

  var GROUPS = [
    { title: "Mẫu công thức", items: [
      ["a/b", "\\frac{}{}"],
      ["√", "\\sqrt{}"],
      ["ⁿ√", "\\sqrt[n]{}"],
      ["xⁿ", "^{}"],
      ["xₙ", "_{}"],
      ["xₙⁿ", "_{}^{}"],
      ["∑", "\\sum"],
      ["∏", "\\prod"],
      ["∫", "\\int"],
      ["∬", "\\iint"],
      ["∮", "\\oint"],
      ["( )", "\\left(\\right)"],
      ["[ ]", "\\left[\\right]"],
      ["| |", "\\left|\\right|"],
      ["x̄", "\\overline{}"],
      ["x⃗", "\\vec{}"],
      ["C(n,k)", "\\binom{}{}"],
      ["|x|", "\\left|x\\right|"]
    ]},
    { title: "Số & phép tính", items: [
      ["±", "±"], ["∓", "∓"], ["×", "×"], ["÷", "÷"], ["·", "·"], ["⋅", "⋅"],
      ["%", "%"], ["‰", "‰"], ["°", "°"], ["′", "′"], ["″", "″"], ["∞", "\\infty"],
      ["π", "π"], ["½", "½"], ["⅓", "⅓"], ["¼", "¼"], ["¾", "¾"], ["⅔", "⅔"]
    ]},
    { title: "So sánh", items: [
      ["<", "<"], [">", ">"], ["≤", "≤"], ["≥", "≥"], ["≠", "≠"], ["≈", "≈"],
      ["≡", "≡"], ["≅", "≅"], ["∼", "∼"], ["∝", "\\propto"], ["≪", "≪"], ["≫", "≫"]
    ]},
    { title: "Chữ Hy Lạp", items: [
      ["α", "\\alpha"], ["β", "\\beta"], ["γ", "\\gamma"], ["δ", "\\delta"],
      ["ε", "\\varepsilon"], ["ζ", "\\zeta"], ["η", "\\eta"], ["θ", "\\theta"],
      ["λ", "\\lambda"], ["μ", "\\mu"], ["ν", "\\nu"], ["ξ", "\\xi"],
      ["ρ", "\\rho"], ["σ", "\\sigma"], ["τ", "\\tau"], ["υ", "\\upsilon"],
      ["φ", "\\varphi"], ["χ", "\\chi"], ["ψ", "\\psi"], ["ω", "\\omega"],
      ["Γ", "\\Gamma"], ["Δ", "\\Delta"], ["Θ", "\\Theta"], ["Λ", "\\Lambda"],
      ["Ξ", "\\Xi"], ["Π", "\\Pi"], ["Σ", "\\Sigma"], ["Φ", "\\Phi"],
      ["Ψ", "\\Psi"], ["Ω", "\\Omega"]
    ]},
    { title: "Tập hợp & logic", items: [
      ["∈", "\\in"], ["∉", "\\notin"], ["⊂", "\\subset"], ["⊃", "\\supset"],
      ["⊆", "\\subseteq"], ["⊇", "\\supseteq"], ["∪", "\\cup"], ["∩", "\\cap"],
      ["∅", "\\varnothing"], ["∀", "\\forall"], ["∃", "\\exists"], ["¬", "\\neg"],
      ["∧", "\\wedge"], ["∨", "\\vee"], ["⊕", "\\oplus"], ["∴", "\\therefore"],
      ["∵", "\\because"], ["ℕ", "\\mathbb{N}"], ["ℤ", "\\mathbb{Z}"],
      ["ℚ", "\\mathbb{Q}"], ["ℝ", "\\mathbb{R}"], ["ℂ", "\\mathbb{C}"]
    ]},
    { title: "Mũi tên", items: [
      ["→", "\\to"], ["←", "\\leftarrow"], ["↑", "\\uparrow"], ["↓", "\\downarrow"],
      ["↔", "\\leftrightarrow"], ["↕", "\\updownarrow"], ["⇒", "\\Rightarrow"],
      ["⇐", "\\Leftarrow"], ["⇔", "\\Leftrightarrow"], ["⇑", "\\Uparrow"],
      ["⇓", "\\Downarrow"], ["↦", "\\mapsto"]
    ]},
    { title: "Hình học & giải tích", items: [
      ["∠", "\\angle"], ["△", "\\triangle"], ["⊥", "\\perp"], ["∥", "\\parallel"],
      ["ABĈ", "\\widehat{ABC}"], ["⌒", "\\frown"], ["∂", "\\partial"], ["∇", "\\nabla"], ["∑", "\\sum"],
      ["∏", "\\prod"], ["∫", "\\int"], ["√", "\\sqrt{}"], ["∛", "\\sqrt[3]{}"]
    ]},
    { title: "Phản ứng", items: [
      ["→", "\\to"], ["⇌", "\\rightleftharpoons"], ["⇄", "\\rightleftarrows"],
      ["↑", "\\uparrow"], ["↓", "\\downarrow"], ["t°", "\\xrightarrow{t^{0}}"]
    ]},
    { title: "Chất thường gặp", items: [
      ["H₂O", "\\text{H}_2\\text{O}"],
      ["CO₂", "\\text{CO}_2"],
      ["O₂", "\\text{O}_2"],
      ["N₂", "\\text{N}_2"],
      ["H₂", "\\text{H}_2"],
      ["NH₃", "\\text{NH}_3"],
      ["CO", "\\text{CO}"],
      ["SO₂", "\\text{SO}_2"],
      ["NO₂", "\\text{NO}_2"],
      ["HCl", "\\text{HCl}"],
      ["HNO₃", "\\text{HNO}_3"],
      ["H₂SO₄", "\\text{H}_2\\text{SO}_4"],
      ["H₃PO₄", "\\text{H}_3\\text{PO}_4"],
      ["NaOH", "\\text{NaOH}"],
      ["KOH", "\\text{KOH}"],
      ["Ca(OH)₂", "\\text{Ca(OH)}_2"],
      ["NaCl", "\\text{NaCl}"],
      ["CaCO₃", "\\text{CaCO}_3"],
      ["CuSO₄", "\\text{CuSO}_4"],
      ["Fe₂O₃", "\\text{Fe}_2\\text{O}_3"],
      ["KMnO₄", "\\text{KMnO}_4"],
      ["CH₄", "\\text{CH}_4"],
      ["C₂H₅OH", "\\text{C}_2\\text{H}_5\\text{OH}"],
      ["CH₃COOH", "\\text{CH}_3\\text{COOH}"],
      ["C₆H₁₂O₆", "\\text{C}_6\\text{H}_{12}\\text{O}_6"],
      ["NH₄Cl", "\\text{NH}_4\\text{Cl}"], ["AgNO₃", "\\text{Ag}\\text{NO}_3"],
      ["BaSO₄", "\\text{Ba}\\text{SO}_4"], ["AgCl", "\\text{AgCl}"],
      ["CuCl₂", "\\text{CuCl}_2"], ["FeCl₃", "\\text{FeCl}_3"],
      ["Al₂(SO₄)₃", "\\text{Al}_2(\\text{SO}_4)_3"], ["K₂CO₃", "\\text{K}_2\\text{CO}_3"],
      ["NaHCO₃", "\\text{NaH}\\text{CO}_3"], ["CH₃COONa", "\\text{CH}_3\\text{COONa}"],
      ["C₂H₅COOH", "\\text{C}_2\\text{H}_5\\text{COOH}"], ["C₃H₈", "\\text{C}_3\\text{H}_8"],
      ["C₆H₆", "\\text{C}_6\\text{H}_6"]
    ]},
    { title: "Ion", items: [
      ["H⁺", "\\text{H}^+"], ["Na⁺", "\\text{Na}^+"], ["K⁺", "\\text{K}^+"],
      ["NH₄⁺", "\\text{NH}_4^+"], ["Ca²⁺", "\\text{Ca}^{2+}"],
      ["Mg²⁺", "\\text{Mg}^{2+}"], ["Cu²⁺", "\\text{Cu}^{2+}"],
      ["Fe²⁺", "\\text{Fe}^{2+}"], ["Fe³⁺", "\\text{Fe}^{3+}"],
      ["Al³⁺", "\\text{Al}^{3+}"], ["OH⁻", "\\text{OH}^-"],
      ["Cl⁻", "\\text{Cl}^-"], ["NO₃⁻", "\\text{NO}_3^-"],
      ["SO₄²⁻", "\\text{SO}_4^{2-}"], ["CO₃²⁻", "\\text{CO}_3^{2-}"],
      ["e⁻", "\\text{e}^-"]
    ]}
  ];

  // Localised keypad labels (keyed by the Vietnamese source text).
  var _MATH_LANG = "vi";
  try { _MATH_LANG = (document.documentElement.getAttribute("lang") || "vi").slice(0, 2).toLowerCase(); } catch (e) {}
  var _MATH_LABELS = {
    en: {
      "Mẫu công thức": "Templates", "Số & phép tính": "Numbers & operations",
      "So sánh": "Comparisons", "Chữ Hy Lạp": "Greek letters",
      "Tập hợp & logic": "Sets & logic", "Mũi tên": "Arrows",
      "Hình học & giải tích": "Geometry & calculus", "Phản ứng": "Reactions",
      "Chất thường gặp": "Common substances", "Ion": "Ions",
      "Toán/Hóa": "Math/Chem",
      "Chèn công thức / ký hiệu Toán – Hóa": "Insert formula / math & chemistry symbols",
      "Phân số": "Fraction", "Căn": "Root", "Căn bậc n": "nth root",
      "Lũy thừa": "Power", "Chỉ số": "Subscript", "Mũ & chỉ số": "Power & subscript",
      "Tổng": "Sum", "Tích": "Product", "Tích phân": "Integral",
      "Tích phân bội": "Double integral", "Tích phân đường": "Contour integral",
      "Ngoặc": "Parentheses", "Ngoặc vuông": "Square brackets",
      "Trị tuyệt đối": "Absolute value", "Gạch ngang": "Overline",
      "Góc": "Angle", "Vectơ": "Vector",
      "Công thức": "Formula", "Nhập công thức…": "Type a formula…",
      "Hủy": "Cancel", "Chèn": "Insert",
      "Gõ 1/2 ra phân số • x^2 ra số mũ • Tab sang ô kế tiếp": "Type 1/2 for a fraction • x^2 for a power • Tab to the next box",
      "Nhập câu trả lời của bạn": "Type your answer"
    },
    fr: {
      "Mẫu công thức": "Modèles", "Số & phép tính": "Nombres et opérations",
      "So sánh": "Comparaisons", "Chữ Hy Lạp": "Lettres grecques",
      "Tập hợp & logic": "Ensembles et logique", "Mũi tên": "Flèches",
      "Hình học & giải tích": "Géométrie et analyse", "Phản ứng": "Réactions",
      "Chất thường gặp": "Substances courantes", "Ion": "Ions",
      "Toán/Hóa": "Maths/Chimie",
      "Chèn công thức / ký hiệu Toán – Hóa": "Insérer une formule / symboles maths et chimie",
      "Phân số": "Fraction", "Căn": "Racine", "Căn bậc n": "Racine n-ième",
      "Lũy thừa": "Puissance", "Chỉ số": "Indice", "Mũ & chỉ số": "Puissance et indice",
      "Tổng": "Somme", "Tích": "Produit", "Tích phân": "Intégrale",
      "Tích phân bội": "Intégrale double", "Tích phân đường": "Intégrale curviligne",
      "Ngoặc": "Parenthèses", "Ngoặc vuông": "Crochets",
      "Trị tuyệt đối": "Valeur absolue", "Gạch ngang": "Barre",
      "Góc": "Angle", "Vectơ": "Vecteur",
      "Công thức": "Formule", "Nhập công thức…": "Saisissez une formule…",
      "Hủy": "Annuler", "Chèn": "Insérer",
      "Gõ 1/2 ra phân số • x^2 ra số mũ • Tab sang ô kế tiếp": "Tapez 1/2 pour une fraction • x^2 pour une puissance • Tab pour le champ suivant",
      "Nhập câu trả lời của bạn": "Saisissez votre réponse"
    },
    es: {
      "Mẫu công thức": "Plantillas", "Số & phép tính": "Números y operaciones",
      "So sánh": "Comparaciones", "Chữ Hy Lạp": "Letras griegas",
      "Tập hợp & logic": "Conjuntos y lógica", "Mũi tên": "Flechas",
      "Hình học & giải tích": "Geometría y cálculo", "Phản ứng": "Reacciones",
      "Chất thường gặp": "Sustancias comunes", "Ion": "Iones",
      "Toán/Hóa": "Mat./Quím.",
      "Chèn công thức / ký hiệu Toán – Hóa": "Insertar fórmula / símbolos de matemáticas y química",
      "Phân số": "Fracción", "Căn": "Raíz", "Căn bậc n": "Raíz n-ésima",
      "Lũy thừa": "Potencia", "Chỉ số": "Subíndice", "Mũ & chỉ số": "Potencia y subíndice",
      "Tổng": "Suma", "Tích": "Producto", "Tích phân": "Integral",
      "Tích phân bội": "Integral doble", "Tích phân đường": "Integral de línea",
      "Ngoặc": "Paréntesis", "Ngoặc vuông": "Corchetes",
      "Trị tuyệt đối": "Valor absoluto", "Gạch ngang": "Barra",
      "Góc": "Ángulo", "Vectơ": "Vector",
      "Công thức": "Fórmula", "Nhập công thức…": "Escribe una fórmula…",
      "Hủy": "Cancelar", "Chèn": "Insertar",
      "Gõ 1/2 ra phân số • x^2 ra số mũ • Tab sang ô kế tiếp": "Escribe 1/2 para una fracción • x^2 para una potencia • Tab al siguiente cuadro",
      "Nhập câu trả lời của bạn": "Escribe tu respuesta"
    },
    de: {
      "Mẫu công thức": "Vorlagen", "Số & phép tính": "Zahlen & Rechenarten",
      "So sánh": "Vergleiche", "Chữ Hy Lạp": "Griechische Buchstaben",
      "Tập hợp & logic": "Mengen & Logik", "Mũi tên": "Pfeile",
      "Hình học & giải tích": "Geometrie & Analysis", "Phản ứng": "Reaktionen",
      "Chất thường gặp": "Häufige Stoffe", "Ion": "Ionen",
      "Toán/Hóa": "Math./Chem.",
      "Chèn công thức / ký hiệu Toán – Hóa": "Formel / Mathe- und Chemiesymbole einfügen",
      "Phân số": "Bruch", "Căn": "Wurzel", "Căn bậc n": "n-te Wurzel",
      "Lũy thừa": "Potenz", "Chỉ số": "Index", "Mũ & chỉ số": "Potenz & Index",
      "Tổng": "Summe", "Tích": "Produkt", "Tích phân": "Integral",
      "Tích phân bội": "Doppelintegral", "Tích phân đường": "Kurvenintegral",
      "Ngoặc": "Klammern", "Ngoặc vuông": "Eckige Klammern",
      "Trị tuyệt đối": "Betrag", "Gạch ngang": "Überstrich",
      "Góc": "Winkel", "Vectơ": "Vektor",
      "Công thức": "Formel", "Nhập công thức…": "Formel eingeben…",
      "Hủy": "Abbrechen", "Chèn": "Einfügen",
      "Gõ 1/2 ra phân số • x^2 ra số mũ • Tab sang ô kế tiếp": "1/2 für einen Bruch • x^2 für eine Potenz • Tab zum nächsten Feld",
      "Nhập câu trả lời của bạn": "Antwort eingeben"
    }
  };
  function _mt(s) {
    try { var m = _MATH_LABELS[_MATH_LANG]; return (m && m[s]) || s; } catch (e) { return s; }
  }

  var _activeInput = null;
  var _panel = null;

  // Fonts are inlined in this document and sounds are not used: stop MathLive
  // from resolving relative asset URLs (which fails on file:// pages).
  try {
    if (window.MathfieldElement) {
      window.MathfieldElement.fontsDirectory = null;
      window.MathfieldElement.soundsDirectory = null;
    }
  } catch (e) {}

  function _closePanel() {
    if (_panel && _panel.parentNode) { _panel.parentNode.removeChild(_panel); }
    _panel = null;
  }
  window.__EDUPLAY_CLOSE_MATH_KEYPAD = _closePanel;

  /* ---------------------------------------------------------------
     Word-like equation popover.  If MathLive is bundled it renders a
     real equation (fraction bar, radicals, raised powers, placeholder
     boxes) and the user types directly into it; otherwise we fall back
     to the small symbol keypad above.
     --------------------------------------------------------------- */
  var ML_TEMPLATES = [
    ["Phân số", "\\frac{#@}{#0}", "\\frac{a}{b}"],
    ["Căn", "\\sqrt{#@}", "\\sqrt{x}"],
    ["Căn bậc n", "\\sqrt[#0]{#@}", "\\sqrt[3]{x}"],
    ["Lũy thừa", "#@^{#0}", "x^{2}"],
    ["Chỉ số", "#@_{#0}", "x_{n}"],
    ["Mũ & chỉ số", "#@_{#0}^{#1}", "x_{n}^{2}"],
    ["Tổng", "\\sum_{#0}^{#1}#@", "\\sum"],
    ["Tích", "\\prod_{#0}^{#1}#@", "\\prod"],
    ["Tích phân", "\\int_{#0}^{#1}#@", "\\int"],
    ["Tích phân bội", "\\iint_{#0}^{#1}#@", "\\iint"],
    ["Tích phân đường", "\\oint_{#0}^{#1}#@", "\\oint"],
    ["Ngoặc", "\\left(#@\\right)", "\\left(x\\right)"],
    ["Ngoặc vuông", "\\left[#@\\right]", "\\left[x\\right]"],
    ["Trị tuyệt đối", "\\left|#@\\right|", "\\left|x\\right|"],
    ["Gạch ngang", "\\overline{#@}", "\\overline{x}"],
    ["Góc", "\\widehat{#@}", "\\widehat{ABC}"],
    ["Vectơ", "\\vec{#@}", "\\vec{x}"]
  ];

  var _mlPanel = null;
  var _mlInput = null;
  var _mlField = null;

  function _mathLiveAvailable() {
    try {
      return !!(window.customElements && customElements.get("math-field"));
    } catch (e) { return false; }
  }

  function _mlClean(value) {
    return String(value == null ? "" : value)
      .replace(/\\placeholder\{\}/g, "")
      .replace(/\\placeholder(?![A-Za-z])/g, "")
      .trim();
  }

  function _closeMathLive() {
    if (_mlPanel && _mlPanel.parentNode) { _mlPanel.parentNode.removeChild(_mlPanel); }
    _mlPanel = null;
    _mlInput = null;
    _mlField = null;
  }
  window.__EDUPLAY_CLOSE_MATHLIVE = _closeMathLive;

  function _placePanel(panel, anchor) {
    var rect = anchor.getBoundingClientRect();
    var width = panel.offsetWidth || 392;
    var height = panel.offsetHeight || 260;
    var left = Math.min(Math.max(8, rect.left), Math.max(8, window.innerWidth - width - 8));
    var top = rect.bottom + 8;
    if (top + height > window.innerHeight - 8) { top = rect.top - height - 8; }
    if (top < 8) { top = 8; }
    panel.style.left = left + "px";
    panel.style.top = top + "px";
  }

  function _openMathLive(anchor, input) {
    _closePanel();
    _closeMathLive();
    if (!_mathLiveAvailable()) { _open(anchor, input); return; }
    try {
      window.MathfieldElement.fontsDirectory = null;
      window.MathfieldElement.soundsDirectory = null;
    } catch (e) {}

    var panel = document.createElement("div");
    panel.className = "eduplay-ml-pop";

    var title = document.createElement("div");
    title.className = "eduplay-ml-title";
    title.textContent = _mt("Công thức");
    panel.appendChild(title);

    var field = document.createElement("math-field");
    field.className = "eduplay-ml-field";
    try { field.setAttribute("placeholder", _mt("Nhập công thức…")); } catch (e) {}
    panel.appendChild(field);

    var palette = document.createElement("div");
    palette.className = "eduplay-ml-palette";
    ML_TEMPLATES.forEach(function (item) {
      var btn = document.createElement("button");
      btn.type = "button";
      btn.className = "eduplay-ml-tpl";
      btn.title = _mt(item[0]) + "  (" + item[1] + ")";
      // Draw the template itself (real fraction bar, radical, ...) like Word's gallery.
      var drawn = false;
      try {
        if (window.katex && item[2]) {
          window.katex.render(item[2], btn, { throwOnError: true, displayMode: false });
          drawn = true;
        }
      } catch (e) { drawn = false; }
      if (!drawn) { btn.textContent = item[0]; }
      btn.addEventListener("mousedown", function (ev) { ev.preventDefault(); });
      btn.onclick = function (ev) {
        ev.preventDefault();
        ev.stopPropagation();
        try { field.focus(); field.insert(item[1]); } catch (e) {}
      };
      palette.appendChild(btn);
    });
    panel.appendChild(palette);

    var actions = document.createElement("div");
    actions.className = "eduplay-ml-actions";
    var cancel = document.createElement("button");
    cancel.type = "button";
    cancel.setAttribute("data-act", "cancel");
    cancel.textContent = _mt("Hủy");
    cancel.onclick = function (ev) { ev.preventDefault(); _closeMathLive(); };
    var insert = document.createElement("button");
    insert.type = "button";
    insert.setAttribute("data-act", "insert");
    insert.textContent = _mt("Chèn");
    insert.onclick = function (ev) {
      ev.preventDefault();
      ev.stopPropagation();
      var latex = _mlClean(_mlField ? _mlField.value : "");
      var target = _mlInput;
      _closeMathLive();
      if (latex && target) { _insert(latex, target); }
    };
    actions.appendChild(cancel);
    actions.appendChild(insert);
    panel.appendChild(actions);

    var hint = document.createElement("div");
    hint.className = "eduplay-ml-hint";
    hint.textContent = _mt("Gõ 1/2 ra phân số • x^2 ra số mũ • Tab sang ô kế tiếp");
    panel.appendChild(hint);

    document.body.appendChild(panel);

    try {
      window.MathfieldElement.fontsDirectory = null;
      window.MathfieldElement.soundsDirectory = null;
    } catch (e) {}
    try {
      field.mathVirtualKeyboardPolicy = "manual";
      field.smartFence = true;
      var current = String(input.value == null ? "" : input.value);
      if (_looksLikeMath(current)) { field.value = current; }
    } catch (e) {}

    _placePanel(panel, anchor);
    _mlPanel = panel;
    _mlInput = input;
    _mlField = field;
    setTimeout(function () { try { field.focus(); } catch (e) {} }, 0);
  }

  var _activeEditor = null;

  function _updateEmpty(editor) {
    if (!editor) return;
    var hasStruct = !!editor.querySelector(".eduplay-math-struct");
    var text = (editor.innerText || editor.textContent || "").replace(/[\s\u00A0\r\n]+/g, "").trim();
    var val = _serializeMath(editor).trim();
    var hasContent = hasStruct || text.length > 0 || val.length > 0;
    editor.dataset.empty = hasContent ? "false" : "true";
  }

  function _serializeMath(root) {
    if (!root) return "";
    var res = "";
    for (var i = 0; i < root.childNodes.length; i++) {
      var child = root.childNodes[i];
      if (child.nodeType === 3) {
        res += child.nodeValue.replace(/\u00A0/g, " ");
      } else if (child.nodeType === 1) {
        if (child.classList && child.classList.contains("eduplay-math-frac")) {
          var num = child.querySelector(".eduplay-math-slot-num");
          var den = child.querySelector(".eduplay-math-slot-den");
          res += "\\frac{" + _serializeMath(num).trim() + "}{" + _serializeMath(den).trim() + "}";
        } else if (child.classList && child.classList.contains("eduplay-math-sqrt")) {
          var rad = child.querySelector(".eduplay-math-slot-rad");
          res += "\\sqrt{" + _serializeMath(rad).trim() + "}";
        } else if (child.classList && child.classList.contains("eduplay-math-sup")) {
          var sup = child.querySelector(".eduplay-math-slot-sup");
          res += "^{" + _serializeMath(sup).trim() + "}";
        } else if (child.classList && child.classList.contains("eduplay-math-sub")) {
          var sub = child.querySelector(".eduplay-math-slot-sub");
          res += "_{" + _serializeMath(sub).trim() + "}";
        } else if (child.tagName === "BR") {
          res += "\n";
        } else if (child.tagName === "DIV") {
          res += (res.length > 0 && res[res.length - 1] !== "\n" ? "\n" : "") + _serializeMath(child);
        } else {
          res += _serializeMath(child);
        }
      }
    }
    return res;
  }

  function _createSlot(cls, initialText) {
    var slot = document.createElement("span");
    slot.className = "eduplay-math-slot " + (cls || "");
    slot.contentEditable = "true";
    slot.spellcheck = false;
    slot.dataset.empty = initialText ? "false" : "true";
    if (initialText) slot.textContent = initialText;

    slot.addEventListener("input", function () {
      slot.dataset.empty = slot.textContent.trim().length === 0 ? "true" : "false";
      _updateEmpty(slot.closest(".eduplay-math-editor"));
      _sync();
    });
    slot.addEventListener("keydown", function (ev) {
      if (ev.key === "Tab" || ev.key === "ArrowDown") {
        ev.preventDefault();
        var next = _findNextSlot(slot, 1);
        if (next) { next.focus(); }
        else { _moveCursorAfter(slot.closest(".eduplay-math-struct")); }
      } else if (ev.key === "ArrowUp") {
        ev.preventDefault();
        var prev = _findNextSlot(slot, -1);
        if (prev) { prev.focus(); }
        else { _moveCursorBefore(slot.closest(".eduplay-math-struct")); }
      } else if (ev.key === "Backspace" && slot.textContent.length === 0) {
        ev.preventDefault();
        var struct = slot.closest(".eduplay-math-struct");
        if (struct) {
          _moveCursorBefore(struct);
          if (struct.parentNode) struct.parentNode.removeChild(struct);
          _sync();
        }
      } else if (ev.key === "Enter" && (ev.ctrlKey || ev.metaKey)) {
        ev.preventDefault();
        var sBtn = document.getElementById("submit-btn") || document.querySelector(".btn-submit") || document.querySelector("button[type='submit']");
        if (sBtn) sBtn.click();
      }
    });
    return slot;
  }

  function _createFrac(numText, denText) {
    var frac = document.createElement("span");
    frac.className = "eduplay-math-struct eduplay-math-frac";
    frac.contentEditable = "false";
    var num = _createSlot("eduplay-math-slot-num", numText);
    var bar = document.createElement("span");
    bar.className = "eduplay-math-bar";
    var den = _createSlot("eduplay-math-slot-den", denText);
    frac.appendChild(num);
    frac.appendChild(bar);
    frac.appendChild(den);
    return { element: frac, firstSlot: num };
  }

  function _createSqrt(radText) {
    var sqrt = document.createElement("span");
    sqrt.className = "eduplay-math-struct eduplay-math-sqrt";
    sqrt.contentEditable = "false";
    var sym = document.createElement("span");
    sym.className = "eduplay-math-sqrt-sym";
    sym.textContent = "√";
    var rad = _createSlot("eduplay-math-slot-rad", radText);
    sqrt.appendChild(sym);
    sqrt.appendChild(rad);
    return { element: sqrt, firstSlot: rad };
  }

  function _createSup(supText) {
    var sup = document.createElement("span");
    sup.className = "eduplay-math-struct eduplay-math-sup";
    sup.contentEditable = "false";
    var slot = _createSlot("eduplay-math-slot-sup", supText);
    sup.appendChild(slot);
    return { element: sup, firstSlot: slot };
  }

  function _createSub(subText) {
    var sub = document.createElement("span");
    sub.className = "eduplay-math-struct eduplay-math-sub";
    sub.contentEditable = "false";
    var slot = _createSlot("eduplay-math-slot-sub", subText);
    sub.appendChild(slot);
    return { element: sub, firstSlot: slot };
  }

  function _findNextSlot(currentSlot, dir) {
    var editor = currentSlot.closest(".eduplay-math-editor");
    if (!editor) return null;
    var slots = Array.from(editor.querySelectorAll(".eduplay-math-slot"));
    var idx = slots.indexOf(currentSlot);
    if (idx !== -1 && idx + dir >= 0 && idx + dir < slots.length) {
      return slots[idx + dir];
    }
    return null;
  }

  function _moveCursorAfter(node) {
    if (!node || !node.parentNode) return;
    var sel = window.getSelection();
    var range = document.createRange();
    if (node.nextSibling) {
      range.setStart(node.nextSibling, node.nextSibling.nodeType === 3 ? 1 : 0);
    } else {
      var spacer = document.createTextNode("\u00A0");
      node.parentNode.appendChild(spacer);
      range.setStart(spacer, 1);
    }
    range.collapse(true);
    if (sel) {
      sel.removeAllRanges();
      sel.addRange(range);
    }
  }

  function _moveCursorBefore(node) {
    if (!node || !node.parentNode) return;
    var sel = window.getSelection();
    var range = document.createRange();
    range.setStartBefore(node);
    range.collapse(true);
    if (sel) {
      sel.removeAllRanges();
      sel.addRange(range);
    }
  }

  function _parseLatexToVisual(latex) {
    var frag = document.createDocumentFragment();
    if (!latex) return frag;
    var fracRegex = /\\frac\{([^{}]*)\}\{([^{}]*)\}/g;
    var pos = 0;
    var match;
    while ((match = fracRegex.exec(latex)) !== null) {
      if (match.index > pos) {
        frag.appendChild(document.createTextNode(latex.substring(pos, match.index)));
      }
      // Trim whitespace inside numerator and denominator to avoid rendering glitches
      var fracObj = _createFrac(match[1].trim(), match[2].trim());
      frag.appendChild(fracObj.element);
      pos = fracRegex.lastIndex;
    }
    if (pos < latex.length) {
      frag.appendChild(document.createTextNode(latex.substring(pos)));
    }
    return frag;
  }

  function _insertNodeAtCaret(container, nodeToInsert, focusSlot) {
    container.focus();
    var sel = window.getSelection();
    if (sel && sel.rangeCount > 0) {
      var range = sel.getRangeAt(0);
      if (container.contains(range.commonAncestorContainer)) {
        range.deleteContents();
        range.insertNode(nodeToInsert);
        var spacer = document.createTextNode("\u00A0");
        if (nodeToInsert.nextSibling) {
          nodeToInsert.parentNode.insertBefore(spacer, nodeToInsert.nextSibling);
        } else {
          nodeToInsert.parentNode.appendChild(spacer);
        }
        _updateEmpty(container);
        _sync();
        if (focusSlot) {
          setTimeout(function () { focusSlot.focus(); }, 10);
        }
        return;
      }
    }
    container.appendChild(nodeToInsert);
    var spacer = document.createTextNode("\u00A0");
    container.appendChild(spacer);
    _updateEmpty(container);
    _sync();
    if (focusSlot) {
      setTimeout(function () { focusSlot.focus(); }, 10);
    }
  }

  function _insertTextAtCaret(container, text) {
    container.focus();
    var sel = window.getSelection();
    if (sel && sel.rangeCount > 0) {
      var range = sel.getRangeAt(0);
      if (container.contains(range.commonAncestorContainer)) {
        range.deleteContents();
        var tn = document.createTextNode(text);
        range.insertNode(tn);
        range.setStartAfter(tn);
        range.setEndAfter(tn);
        sel.removeAllRanges();
        sel.addRange(range);
        _updateEmpty(container);
        _sync();
        return;
      }
    }
    container.appendChild(document.createTextNode(text));
    _updateEmpty(container);
    _sync();
  }

  function _insertVisualItem(item, editor, input) {
    var raw = item[1];
    if (raw === "\\frac{}{}") {
      var frac = _createFrac("", "");
      _insertNodeAtCaret(editor, frac.element, frac.firstSlot);
    } else if (raw === "\\sqrt{}") {
      var sqrt = _createSqrt("");
      _insertNodeAtCaret(editor, sqrt.element, sqrt.firstSlot);
    } else if (raw === "^{}") {
      var sup = _createSup("");
      _insertNodeAtCaret(editor, sup.element, sup.firstSlot);
    } else if (raw === "_{}") {
      var sub = _createSub("");
      _insertNodeAtCaret(editor, sub.element, sub.firstSlot);
    } else if (raw === "_{}^{}") {
      var subObj = _createSub("");
      var supObj = _createSup("");
      var span = document.createElement("span");
      span.className = "eduplay-math-struct";
      span.contentEditable = "false";
      span.appendChild(subObj.element);
      span.appendChild(supObj.element);
      _insertNodeAtCaret(editor, span, subObj.firstSlot);
    } else {
      _insertTextAtCaret(editor, item[0]);
    }
  }

  function _sync() {
    if (!_activeEditor || !_activeInput) return;
    _updateEmpty(_activeEditor);
    var val = _serializeMath(_activeEditor);
    // ``input.value`` is a live getter over the visual editor, so comparing it
    // with ``val`` always matched and no ``input`` event was ever dispatched.
    // The game reads the answer from ``input.oninput``, so it stayed empty and
    // every formula answer was rejected ("please choose an answer").
    try { _activeInput.setAttribute("value", val); } catch (e) {}
    try { _activeInput.dispatchEvent(new Event("input", { bubbles: true })); } catch (e) {}
    try { _activeInput.dispatchEvent(new Event("change", { bubbles: true })); } catch (e) {}
    _autoGrow(_activeInput);
  }

  function _insert(text, target) {
    var input = target || _activeInput;
    if (!input) { return; }
    var value = String(input.value == null ? "" : input.value);
    var start = (typeof input.selectionStart === "number") ? input.selectionStart : value.length;
    var end = (typeof input.selectionEnd === "number") ? input.selectionEnd : value.length;
    input.value = value.slice(0, start) + text + value.slice(end);
    var caret = start + text.length;
    if (/\{\}$/.test(text)) { caret -= 1; }
    try { input.selectionStart = input.selectionEnd = caret; } catch (e) {}
    try { input.focus(); } catch (e) {}
    try { input.dispatchEvent(new Event("input", { bubbles: true })); } catch (e) {}
    try { input.dispatchEvent(new Event("change", { bubbles: true })); } catch (e) {}
  }

  function _open(anchor, input) {
    _closePanel();
    _activeInput = input;
    _activeEditor = (input && input.__eduplayVisualEditor) ? input.__eduplayVisualEditor : null;
    var panel = document.createElement("div");
    panel.className = "eduplay-math-keypad";
    GROUPS.forEach(function (group) {
      var title = document.createElement("div");
      title.className = "eduplay-math-keypad-title";
      title.textContent = _mt(group.title);
      panel.appendChild(title);
      var grid = document.createElement("div");
      grid.className = "eduplay-math-keypad-grid";
      group.items.forEach(function (item) {
        var btn = document.createElement("button");
        btn.type = "button";
        btn.title = item[1];
        var drawn = false;
        if (window.katex && item[1]) {
          var kExpr = null;
          if (item[1] === "\\vec{}") kExpr = "\\vec{x}";
          else if (item[1] === "\\overline{}") kExpr = "\\bar{x}";
          else if (item[1] === "^{}") kExpr = "x^n";
          else if (item[1] === "_{}") kExpr = "x_n";
          else if (item[1] === "_{}^{}") kExpr = "x_n^n";
          else if (item[1] === "\\frac{}{}") kExpr = "\\frac{a}{b}";
          else if (item[1] === "\\sqrt{}") kExpr = "\\sqrt{x}";
          else if (item[1] === "\\sqrt[n]{}") kExpr = "\\sqrt[n]{x}";
          else if (item[1] === "\\left(\\right)") kExpr = "(x)";
          else if (item[1] === "\\left[\\right]") kExpr = "[x]";
          else if (item[1] === "\\left|\\right|") kExpr = "|x|";
          else if (item[1] === "\\binom{}{}") kExpr = "\\binom{n}{k}";
          if (kExpr) {
            try {
              window.katex.render(kExpr, btn, { throwOnError: false, displayMode: false });
              drawn = true;
            } catch (e) { drawn = false; }
          }
        }
        if (!drawn) {
          // Fallback text without broken unicode combining arrow:
          var label = (item[0] === "x⃗" || item[1] === "\\vec{}") ? "x→" : item[0];
          btn.textContent = label;
        }
        btn.addEventListener("mousedown", function (ev) { ev.preventDefault(); });
        btn.onclick = function (ev) {
          ev.preventDefault();
          ev.stopPropagation();
          if (_activeEditor) {
            _insertVisualItem(item, _activeEditor, _activeInput);
          } else {
            _insert(item[1], _activeInput);
          }
          _closePanel();
        };
        grid.appendChild(btn);
      });
      panel.appendChild(grid);
    });
    panel.addEventListener("wheel", function (ev) {
      ev.stopPropagation();
    }, { passive: true });
    document.body.appendChild(panel);
    var rect = anchor.getBoundingClientRect();
    var width = panel.offsetWidth || 320;
    var naturalH = panel.scrollHeight || panel.offsetHeight || 420;
    var left = Math.min(Math.max(8, rect.left), Math.max(8, window.innerWidth - width - 8));
    var spaceBelow = window.innerHeight - rect.bottom - 8;
    var spaceAbove = rect.top - 8;
    var openAbove = spaceBelow < naturalH && spaceAbove > spaceBelow;
    var availH, top;
    if (openAbove) {
      availH = Math.min(naturalH, spaceAbove);
      top = rect.top - availH - 6;
      if (top < 8) { top = 8; availH = Math.min(naturalH, rect.top - 14); }
    } else {
      top = rect.bottom + 6;
      availH = Math.min(naturalH, spaceBelow);
    }
    panel.style.maxHeight = Math.max(120, availH) + "px";
    panel.style.left = left + "px";
    panel.style.top = top + "px";
    _panel = panel;
  }

  function _looksLikeMath(value) {
    var text = String(value == null ? "" : value);
    return /[\\^_{}]/.test(text) || /\$[^$]+\$/.test(text);
  }

  function _renderPreview(input) {
    var preview = input ? input.__eduplayMathPreview : null;
    if (!preview) { return; }
    var value = String(input.value == null ? "" : input.value).trim();
    if (!value || !_looksLikeMath(value)) {
      preview.style.display = "none";
      preview.innerHTML = "";
      return;
    }
    preview.style.display = "block";
    if (window.katex && typeof window.katex.render === "function") {
      try {
        window.katex.render(value, preview, { throwOnError: false, displayMode: false });
        return;
      } catch (e) { /* fall through to plain text */ }
    }
    preview.textContent = value;
  }

  function _schedulePreview(input) {
    if (!input || !input.__eduplayMathPreview) { return; }
    try { clearTimeout(input.__eduplayPreviewTimer); } catch (e) {}
    input.__eduplayPreviewTimer = setTimeout(function () { _renderPreview(input); }, 180);
  }

  function _autoGrow(input) {
    if (!input || input.tagName !== "TEXTAREA") { return; }
    try {
      input.style.height = "auto";
      var minH = 76;
      var max = 240;
      var next = Math.max(minH, Math.min(input.scrollHeight || 0, max));
      input.style.height = next + "px";
      input.style.overflowY = (input.scrollHeight > max + 1) ? "auto" : "hidden";
    } catch (e) {}
  }

  function _attach(input) {
    if (!input || input.__eduplayMathAttached) { return; }
    if (input.tagName === "INPUT" && input.type && String(input.type).toLowerCase() !== "text") { return; }
    input.__eduplayMathAttached = true;
    var isInline = !!(input.className && String(input.className).indexOf("inline-blank-input") !== -1);
    var btn = document.createElement("button");
    btn.type = "button";
    btn.className = "eduplay-math-toggle";
    if (isInline) {
      btn.innerHTML = '<span class="eduplay-math-sigma">∑</span>';
      btn.title = _mt("Chèn công thức / ký hiệu Toán – Hóa");
    } else {
      btn.innerHTML = '<span class="eduplay-math-sigma">∑</span> <span class="eduplay-math-label">' + _mt("Toán/Hóa") + '</span> <span class="eduplay-math-arrow">▾</span>';
      btn.title = _mt("Chèn công thức / ký hiệu Toán – Hóa");
    }
    btn.addEventListener("mousedown", function (ev) { ev.preventDefault(); });
    btn.onclick = function (ev) {
      ev.preventDefault();
      ev.stopPropagation();
      if (_panel && _activeInput === input) { _closePanel(); return; }
      if (_mlPanel && _mlInput === input) { _closeMathLive(); return; }
      _open(btn, input);
    };
        if (input.__eduplayMathAttached && input.__eduplayVisualEditor && document.body.contains(input.__eduplayVisualEditor)) {
      return;
    }
    var parent = input.parentNode;
    if (!parent) { return; }
    // If input is already inside an eduplay wrapper or previous sibling is visual editor, clean up or abort
    if (input.closest && input.closest(".eduplay-math-input-wrap")) { return; }
    if (parent.querySelector && parent.querySelector(".eduplay-math-editor")) { return; }
    if (input.__eduplayMathWrapper) { return; }
    var wrapper = document.createElement(isInline ? "span" : "div");
    wrapper.className = "eduplay-math-input-wrap" + (isInline ? " eduplay-math-input-wrap-inline" : "");
    parent.insertBefore(wrapper, input);
    input.__eduplayMathWrapper = wrapper;
    if (!isInline) {
      var header = document.createElement("div");
      header.className = "eduplay-math-input-header";
      header.appendChild(btn);
      wrapper.appendChild(header);

      // Create interactive visual WYSIWYG editor
      var editor = document.createElement("div");
      editor.className = "eduplay-math-editor text-input";
      editor.contentEditable = "true";
      editor.spellcheck = false;
      var ph = input.placeholder || _mt("Nhập câu trả lời của bạn");
      editor.setAttribute("data-placeholder", ph);
      if (input.value) {
        editor.appendChild(_parseLatexToVisual(input.value));
      }
      _updateEmpty(editor);

      editor.addEventListener("input", function () {
        _updateEmpty(editor);
        _sync();
      });
      editor.addEventListener("focus", function () {
        _activeInput = input;
        _activeEditor = editor;
      });
      editor.addEventListener("keydown", function (ev) {
        if (ev.key === "Enter" && (ev.ctrlKey || ev.metaKey)) {
          ev.preventDefault();
          var sBtn = document.getElementById("submit-btn") || document.querySelector(".btn-submit") || document.querySelector("button[type='submit']");
          if (sBtn) sBtn.click();
        }
      });

      wrapper.appendChild(editor);
      wrapper.appendChild(input);
      input.__eduplayVisualEditor = editor;
      input.style.display = "none";

      try {
        var origVal = input.value;
        Object.defineProperty(input, "value", {
          get: function () {
            if (editor) return _serializeMath(editor);
            return input.getAttribute("value") || "";
          },
          set: function (v) {
            input.setAttribute("value", v);
            if (editor) {
              editor.innerHTML = "";
              if (v) editor.appendChild(_parseLatexToVisual(v));
              _updateEmpty(editor);
            }
          },
          configurable: true
        });
      } catch (e) {}

    } else {
      wrapper.appendChild(btn);
      wrapper.appendChild(input);
    }
    try { input.__eduplayMathWrapper = wrapper; } catch (e) {}
    if (input.tagName === "TEXTAREA") {
      input.addEventListener("input", function () { _autoGrow(input); });
      input.addEventListener("change", function () { _autoGrow(input); });
      _autoGrow(input);
    }
    if (isInline) {
      // Plain <input> blanks cannot render rich content, so mirror the formula
      // in a small KaTeX preview under them.  The WYSIWYG answer editor above
      // already shows the formula, and adding the preview there made the same
      // formula appear twice after reopening the game.
      var preview = document.createElement("div");
      preview.className = "eduplay-math-live-preview";
      wrapper.appendChild(preview);
      try { input.__eduplayMathPreview = preview; } catch (e) {}
      input.addEventListener("input", function () { _schedulePreview(input); });
      input.addEventListener("change", function () { _schedulePreview(input); });
      input.addEventListener("keyup", function () { _schedulePreview(input); });
      _renderPreview(input);
    }
  }

  function _scan(root) {
    try {
      var nodes = (root || document).querySelectorAll(
        "input.text-input, input.inline-blank-input, textarea.text-input"
      );
      for (var i = 0; i < nodes.length; i++) { _attach(nodes[i]); }
    } catch (e) {}
  }
  window.__EDUPLAY_ATTACH_MATH_INPUTS = _scan;

  document.addEventListener("mousedown", function (ev) {
    if (_mlPanel && !_mlPanel.contains(ev.target)) {
      if (!(ev.target && ev.target.className && String(ev.target.className).indexOf("eduplay-math-toggle") !== -1)) {
        _closeMathLive();
      }
    }
    if (!_panel) { return; }
    if (_panel.contains(ev.target)) { return; }
    if (ev.target && ev.target.className && String(ev.target.className).indexOf("eduplay-math-toggle") !== -1) { return; }
    _closePanel();
  }, true);
  window.addEventListener("resize", function () { _closePanel(); _closeMathLive(); });
  window.addEventListener("scroll", function (ev) {
    if (_panel && ev.target && (_panel === ev.target || _panel.contains(ev.target))) { return; }
    if (_mlPanel && ev.target && (_mlPanel === ev.target || _mlPanel.contains(ev.target))) { return; }
    _closePanel();
  }, true);

  var _start = function () {
    _scan(document);
    try {
      var obs = new MutationObserver(function (mutations) {
        for (var i = 0; i < mutations.length; i++) {
          if (mutations[i].addedNodes && mutations[i].addedNodes.length) { _scan(document); return; }
        }
      });
      obs.observe(document.body || document.documentElement, { childList: true, subtree: true });
      window.__EDUPLAY_MATH_INPUT_OBSERVER = obs;
    } catch (e) {}
  };
  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", _start);
  } else {
    _start();
  }
  window.addEventListener("load", _start);
})();
"""

_bundle_cache = None

_MATHLIVE_DIR_LOCAL = Path(__file__).resolve().parent.parent / "resources" / "mathlive"


def _read_mathlive_asset(rel: str) -> bytes:
    """Read a bundled MathLive asset (offline WYSIWYG equation editor)."""
    local = _MATHLIVE_DIR_LOCAL / rel
    if local.is_file():
        return local.read_bytes()
    try:
        from eduplay.core.asset_loader import load_asset_bytes

        return load_asset_bytes(f"eduplay/resources/mathlive/{rel}")
    except Exception:
        raise FileNotFoundError(f"Missing MathLive asset: {rel}")


def mathlive_assets_available() -> bool:
    try:
        return bool(_read_mathlive_asset("mathlive.min.js")) and bool(
            _read_mathlive_asset("mathlive-fonts.css")
        )
    except Exception:
        return False


def math_assets_available() -> bool:
    try:
        css = _read_asset("katex.min.css")
        js = _read_asset("katex.min.js")
        return bool(css) and bool(js)
    except Exception:
        return False


def _read_asset(rel: str) -> bytes:
    """Read a bundled asset, preferring the real folder."""
    local = _KATEX_DIR_LOCAL / rel
    if local.is_file():
        return local.read_bytes()
    try:
        from eduplay.core.asset_loader import load_asset_bytes

        return load_asset_bytes(f"eduplay/resources/katex/{rel}")
    except Exception:
        raise FileNotFoundError(f"Missing KaTeX asset: {rel}")


def _inline_css_fonts(css: str, reader=None) -> str:
    """Embed woff2 fonts as data: URLs so no external files are needed."""
    read = reader or (lambda rel: _read_asset(rel))

    def repl(match: "re.Match") -> str:
        name = match.group(1)
        try:
            data = read(Path("fonts") / name)
        except Exception:
            return match.group(0)
        b64 = base64.b64encode(data).decode("ascii")
        return f'url(data:font/woff2;base64,{b64})'

    return re.sub(
        r'url\((?:["\'])?(?:\./)?fonts/([A-Za-z0-9_\-\.]+\.woff2)(?:["\'])?\)',
        repl,
        css,
    )


def _strip_font_fallbacks(css: str) -> str:
    """Drop woff/ttf fallback sources whose files are not bundled."""
    css = re.sub(
        r',url\((?:["\'])?fonts/[A-Za-z0-9_\-\.]+\.woff(?:["\'])?\)\s*format\((?:["\'])?woff(?:["\'])?\)',
        "",
        css,
    )
    css = re.sub(
        r',url\((?:["\'])?fonts/[A-Za-z0-9_\-\.]+\.ttf(?:["\'])?\)\s*format\((?:["\'])?truetype(?:["\'])?\)',
        "",
        css,
    )
    return css


def _mathlive_head() -> str:
    """Inline MathLive (JS + fonts) for the Word-like equation popover."""
    try:
        fonts_css = _inline_css_fonts(
            _read_mathlive_asset("mathlive-fonts.css").decode("utf-8"),
            _read_mathlive_asset,
        )
        js = _read_mathlive_asset("mathlive.min.js").decode("utf-8")
    except Exception:
        return ""
    if not fonts_css or not js:
        return ""
    js = js.replace("</script", "<\\/script")
    return (
        "<style data-eduplay-mathlive-fonts>\n" + fonts_css + "\n</style>\n"
        "<script data-eduplay-mathlive>" + js + "</script>\n"
    )


def build_offline_math_head(max_cache_size: int = 1) -> str:
    """Return the inline `<style>`/`<script>` head block for KaTeX (cached)."""
    global _bundle_cache
    if _bundle_cache is not None:
        return _bundle_cache
    css = _inline_css_fonts(_read_asset("katex.min.css").decode("utf-8"))
    css = _strip_font_fallbacks(css)
    css = css + "\n" + _MATH_INPUT_CSS.strip()
    katex_js = _read_asset("katex.min.js").decode("utf-8")
    auto_js = _read_asset("auto-render.min.js").decode("utf-8")

    head = (
        f"<!-- Offline KaTeX math ({_KATEX_VERSION}, bundled locally) "
        f"{_MATH_HEAD_SIGNATURE} -->\n"
        f'<style data-offline-katex-css="{_KATEX_VERSION}">\n{css}\n</style>\n'
        f"<script data-offline-katex-core>{katex_js}</script>\n"
        f"<script data-offline-katex-autorender>{auto_js}</script>\n"
        "<script data-offline-katex-autorun>"
        "...AUTORUN..."
        "</script>\n"
        "...MATHLIVE_HEAD..."
        "<script data-eduplay-math-input>"
        "...MATH_INPUT_JS..."
        "</script>\n"
    )
    head = head.replace("...AUTORUN...", _AUTORUN_JS.strip())
    head = head.replace("...MATHLIVE_HEAD...", _mathlive_head())
    head = head.replace("...MATH_INPUT_JS...", _MATH_INPUT_JS.strip())
    _bundle_cache = head
    return head


def expand_math_placeholder(text: str) -> str:
    """Replace MATH_PLACEHOLDER tokens in already-rendered HTML."""
    text = str(text or "")
    if MATH_PLACEHOLDER not in text:
        return text
    return text.replace(MATH_PLACEHOLDER, build_offline_math_head())


def inject_offline_math(html: str) -> str:
    """Idempotently inject the offline KaTeX bundle into an HTML document."""
    html = str(html or "")
    if not html or _MATH_HEAD_SIGNATURE in html:
        return html
    head_content = build_offline_math_head()
    # Inject at the very end of </body> to ensure DOM is ready
    if re.search(r"</body\b", html, flags=re.IGNORECASE):
        html = re.sub(
            r"</body\s*>",
            lambda _match: head_content + "\n</body>",
            html,
            count=1,
            flags=re.IGNORECASE,
        )
    elif re.search(r"<head\b[^>]*>", html, flags=re.IGNORECASE):
        head_open = re.search(r"<head\b[^>]*>", html, flags=re.IGNORECASE)
        insert_at = head_open.end()
        html = html[:insert_at] + "\n" + head_content + html[insert_at:]
    else:
        html = head_content + "\n" + html
    return html
