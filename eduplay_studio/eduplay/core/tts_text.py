"""Chuan bi van ban cho TTS (doc thanh tieng).

AI tra loi theo markdown: **in dam**, *nghieng*, `code`, # tieu de, - gach
dan, [link](url), | bang |... Khi doc thang, may se doc ca "sao sao sao" va
" dau ngoac " -> nghe rất khó chịu.

Ngoai ra, may doc ten thuong hieu sai: "EduPlay" bi doc thieu "e-đu-play",
"Edubot" bi doc thieu... De sua, ta thay bang cach viet ma may doc dung.

Ham o day thuan (khong I/O) de test duoc ngay.
"""
from __future__ import annotations

import re
from typing import Optional

# Tu can sua cach doc. Key la regex (khop khong phan biet hoa thuong).
# Value la cach viet thay the de may doc dung.
PRONUNCIATION_RULES = [
    # "EduPlay Studio", "EduPlay", "Edu-Play" -> "Edu Play"
    (r"\bEdu\s*[-_]?\s*Play\s*Studio\b", "Edu Play Studio"),
    (r"\bEdu\s*[-_]?\s*Play\b", "Edu Play"),
    # "Edubot" / "EduBot" -> "Edu Bot"
    (r"\bEdu\s*[-_]?\s*Bot\b", "Edu Bot"),
    (r"\bEdubot\b", "Edu Bot"),
    # "EduPlayAI" -> "Edu Play A I"
    (r"\bEdu\s*Play\s*AI\b", "Edu Play A I"),
    # Viet rut gon hay gap: "www.eduplay-studio.io.vn" -> doc tung phan
    (r"\bwww\.", "w w w dot "),
    (r"\.io\.vn\b", " i o v n "),
    (r"\.com\b", " dot com "),
    (r"\.vn\b", " dot v n "),
    # Ky tu hay bi doc sai
    (r"&nbsp;", " "),
    (r"&amp;", "and"),
    (r"&lt;", "less than"),
    (r"&gt;", "greater than"),
]

_EMOJI_RANGES = (
    (0x1F000, 0x1FAFF),
    (0x2600, 0x27BF),
    (0x2B00, 0x2BFF),
    (0xFE00, 0xFE0F),
    (0x1F1E6, 0x1F1FF),
)


def strip_html(text: str) -> str:
    """Bo the HTML (chat render dung HTML de hien thi)."""
    try:
        return re.sub(r"<[^>]+>", " ", str(text or ""))
    except Exception:
        return str(text or "")


def strip_markdown(text: str) -> str:
    """Bo dau markdown, giu nguyen noi dung.

    - `**in dam**` / `***in dam italic***` -> chi con chu
    - `*nghieng*` / `_nghieng_` -> chi con chu
    - `` `code` `` -> bo dau backtick
    - ``` ... ``` (code block) -> bo fence
    - `# tieu de` -> bo dau #
    - `> trich dan` -> bo dau >
    - `- / * / 1. gach dan` -> bo dau muc
    - `[chu](url)` -> chi con "chu"
    - `~~gach ngang~~` -> bo dau
    - `| a | b |` (bang) -> bo dau |
    """
    try:
        s = str(text or "")
    except Exception:
        return ""

    # Code block (``` ... ```) -> bo fence, giu noi dung ben trong
    s = re.sub(r"```[a-zA-Z0-9_+-]*\n?", " ", s)
    s = s.replace("```", " ")
    # Link: [text](url) -> text
    s = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", s)
    # Link dang gac: <url> -> bo (da xu ly HTML o tren)
    s = re.sub(r"https?://\S+", " ", s)
    # Gach ngang: ~~text~~ -> text
    s = re.sub(r"~~([^~]+)~~", r"\1", s)
    # In dam / italic: bo moi dau * va _ dung canh nhau
    s = re.sub(r"\*\*\*(.+?)\*\*\*", r"\1", s, flags=re.DOTALL)
    s = re.sub(r"\*\*(.+?)\*\*", r"\1", s, flags=re.DOTALL)
    s = re.sub(r"(?<![\w*])\*([^*\n]+)\*(?![\w*])", r"\1", s)
    s = re.sub(r"(?<![\w_])_([^_\n]+)_(?![\w_])", r"\1", s)
    # Backtick: bo luon dau (chua chu) de khong de lai khoang trang thua
    s = s.replace("`", "")
    # Tieu de: # / ## / ### o dau dong
    s = re.sub(r"(?m)^\s{0,3}#{1,6}\s*", "", s)
    # Trich dan: > o dau dong
    s = re.sub(r"(?m)^\s{0,3}>\s?", "", s)
    # Gach dan: - / * / + / 1. o dau dong
    s = re.sub(r"(?m)^\s{0,3}([-*+•]|\d+[.)])\s+", "", s)
    # Bang: bo dau |
    s = s.replace("|", " ")
    # Duong ke ngang cua bang: --- hoac ===
    s = re.sub(r"(?m)^\s*[-=]{3,}\s*$", " ", s)
    return s


def remove_emoji(text: str) -> str:
    """Bo emoji (may doc "cau cam" hoac im lu)."""
    try:
        s = str(text or "")
    except Exception:
        return ""
    out = []
    for ch in s:
        code = ord(ch)
        if any(lo <= code <= hi for lo, hi in _EMOJI_RANGES):
            continue
        out.append(ch)
    return "".join(out)


def fix_pronunciation(text: str) -> str:
    """Sua cach doc cac tu kho nang doc sai (ten thuong hieu, dau html)."""
    try:
        s = str(text or "")
    except Exception:
        return ""
    for pattern, replacement in PRONUNCIATION_RULES:
        try:
            s = re.sub(pattern, replacement, s, flags=re.IGNORECASE)
        except Exception:
            continue
    return s


def prepare_speech_text(text: str, lang: Optional[str] = None) -> str:
    """Chuan bi hoan chinh van ban de doc: HTML -> markdown -> emoji -> cach doc."""
    try:
        s = str(text or "")
    except Exception:
        s = ""
    if not s.strip():
        return ""
    s = strip_html(s)
    s = strip_markdown(s)
    s = remove_emoji(s)
    s = fix_pronunciation(s)
    s = re.sub(r"[ \t]+", " ", s)
    s = re.sub(r"\n{3,}", "\n\n", s)
    s = re.sub(r"[ \t]+\n", "\n", s)
    return s.strip()
