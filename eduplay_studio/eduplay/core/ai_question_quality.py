"""Kiem tra chat luong cau hoi AI tao ra (chay offline, khong can mang).

Ly do ton tai: chi yeu cau AI (prompt) khong bao gio dam bao 100%. Model
hay nhan:
- `correct_answer` tro khoi danh sach lua chon (vd tra 3 khi chi co 4 dap
  an theo thu tu khac, hoac tra "B" thay vi so 1);
- 2 dap an trung nhau trong 1 cau;
- cau trung y voi cau da co trong du an, hoac trung voi cau ngay trong cung
  lo AI vua tra;
- cau hoi qua ngan hoac con "?" rong.

O day kiem tra + sua duoc o code, khong phai chi "noi voi AI cho vay".
Ham deu thuan (khong I/O) de test duoc ngay.
"""
from __future__ import annotations

import re
import unicodedata
from typing import Any, Dict, Iterable, List, Optional, Tuple

MIN_QUESTION_CHARS = 8
MIN_MC_OPTIONS = 2
TRUE_FALSE_TRUE = {"true", "dung", "đúng", "co", "có", "1", "yes", "y", "d"}
TRUE_FALSE_FALSE = {"false", "sai", "khong", "không", "0", "no", "n", "s"}

_PUNCT_RE = re.compile(r"[^\w\s]", flags=re.UNICODE)
_SPACE_RE = re.compile(r"\s+", flags=re.UNICODE)


def strip_accents(text: str) -> str:
    """Bo dau de so sanh on dinh (tieng Viet co the kiem tra duoc).

    Luu y: chu "đ/D" KHONG phai la dau ghep ma la mot chu rieng (U+0110/0111)
    nen `unicodedata` khong tach duoc - phai doi tay.
    """
    try:
        raw = str(text or "")
        raw = raw.replace("đ", "d").replace("Đ", "D")
        normalized = unicodedata.normalize("NFD", raw)
        return "".join(ch for ch in normalized
                       if unicodedata.category(ch) != "Mn")
    except Exception:
        return str(text or "").replace("đ", "d").replace("Đ", "D")


def normalize_text(text: str) -> str:
    """Chuan hoa de so sanh trung: bo dau, chu thuong, bo dau cham, ghep khoang."""
    try:
        base = strip_accents(str(text or "")).lower()
        base = _PUNCT_RE.sub(" ", base)
        return _SPACE_RE.sub(" ", base).strip()
    except Exception:
        return str(text or "").strip().lower()


def question_signature(question: Dict[str, Any]) -> str:
    """Chu ky de so sanh trung: noi dung cau hoi + dap an dung."""
    if not isinstance(question, dict):
        return ""
    try:
        qtype = str(question.get("type") or "").strip().lower()
    except Exception:
        qtype = ""
    text = normalize_text(question.get("question"))
    if not text:
        return ""

    answer_part = ""
    if qtype == "multiple_choice":
        try:
            idx = question.get("correct_answer", question.get("correct"))
            options = list(question.get("options") or [])
            if isinstance(idx, int) and 0 <= idx < len(options):
                answer_part = normalize_text(options[idx])
        except Exception:
            answer_part = ""
    elif qtype in ("true_false",):
        value = question.get("correct_answer", question.get("correct"))
        answer_part = "true" if value in (True, "true", "1") else "false"
    elif qtype in ("fill_blank", "short_answer"):
        try:
            answers = question.get("answers") or question.get("answer") or []
            if isinstance(answers, str):
                answers = [answers]
            answer_part = "|".join(sorted(normalize_text(a) for a in answers))
        except Exception:
            answer_part = ""

    return f"{qtype}|{text}|{answer_part}"


def is_duplicate(candidate: Dict[str, Any],
                 existing: Iterable[Dict[str, Any]]) -> bool:
    """True neu cau da co (cung noi dung + cung dap an) trong `existing`."""
    sig = question_signature(candidate)
    if not sig:
        return False
    for item in existing or ():
        if question_signature(item) == sig:
            return True
    return False


def _as_bool(value: Any) -> Optional[bool]:
    if isinstance(value, bool):
        return value
    text = strip_accents(str(value or "")).strip().lower()
    if text in TRUE_FALSE_TRUE:
        return True
    if text in TRUE_FALSE_FALSE:
        return False
    return None


def _resolve_index(raw: Any, options: List[str]) -> Optional[int]:
    """Chuyen dap an cua AI ve chi so dung (chi so bat dau tu 0).

    App va prompt dung chuan 0-based (`"correct_answer":0`). Do vay KHONG
    doi 1-based sang 0-based khi AI tra so 1..n - lam vay se lam doi dap an
    dung cua AI. Chi truong hop khong the nao khac la 1-based: so bang dung
    do dai danh sach (vi du 4 dap an ma tra 4) -> moi doi ve chi so cuoi.
    """
    if isinstance(raw, bool):
        return int(raw)
    n = len(options)
    if isinstance(raw, int):
        if 0 <= raw < n:
            return raw
        if raw == n:  # chi 1-based moi cho ra gia tri nay
            return n - 1
        return raw
    text = str(raw if raw is not None else "").strip()
    if not text:
        return None
    if re.fullmatch(r"-?\d+", text):
        try:
            value = int(text)
        except Exception:
            return None
        if 0 <= value < n:
            return value
        if value == n:
            return n - 1
        return value
    # Chu "A"/"B"/"C"/"D" hoac chinh dap an.
    if len(text) == 1 and text.isalpha():
        idx = ord(text.upper()) - ord("A")
        if 0 <= idx < n:
            return idx
    for i, opt in enumerate(options):
        if normalize_text(opt) == normalize_text(text):
            return i
    return None


def validate_question(question: Dict[str, Any]) -> Tuple[Optional[Dict[str, Any]],
                                                         List[str]]:
    """Sua nhu loi co the sua; tra ve (cau_hoi, danh_sach_loi).

    - cau khong dung dict / cau hoi rong -> (None, ["empty"])
    - cau hoi qua ngan -> bo (AI sinh "cau hoi?" rat khong co y nghia)
    - dap an chi so ngoai khoang -> tim theo noi dung/chu cai, hoac dat 0
    - dap an trung trong 1 cau -> bo dap an trung (chi con 1 lan)
    - dien khuyet khong co dap an -> them dap an rong de khong viet nguoc
    """
    issues: List[str] = []
    if not isinstance(question, dict):
        return None, ["not_a_dict"]

    fixed = dict(question)
    text = str(fixed.get("question") or "").strip()
    if not text:
        return None, ["empty_question"]
    if len(text) < MIN_QUESTION_CHARS:
        return None, ["question_too_short"]

    try:
        qtype = str(fixed.get("type") or "").strip().lower()
    except Exception:
        qtype = ""

    if qtype == "multiple_choice":
        try:
            options = list(fixed.get("options") or [])
        except Exception:
            options = []
        cleaned: List[str] = []
        seen = set()
        for opt in options:
            opt_text = str(opt or "").strip()
            if not opt_text:
                continue
            key = normalize_text(opt_text)
            if key in seen:
                issues.append("duplicate_option")
                continue
            seen.add(key)
            cleaned.append(opt_text)
        if len(cleaned) < MIN_MC_OPTIONS:
            return None, ["not_enough_options"]
        fixed["options"] = cleaned
        raw_correct = fixed.get("correct_answer", fixed.get("correct"))
        idx = _resolve_index(raw_correct, cleaned)
        if idx is None:
            fixed["correct_answer"] = 0
            issues.append("correct_answer_missing")
        elif not (0 <= idx < len(cleaned)):
            fixed["correct_answer"] = 0
            issues.append("correct_answer_out_of_range")
        else:
            fixed["correct_answer"] = idx

    elif qtype == "true_false":
        value = _as_bool(fixed.get("correct_answer", fixed.get("correct")))
        if value is None:
            fixed["correct_answer"] = True
            issues.append("correct_answer_missing")
        else:
            fixed["correct_answer"] = value
        for key in ("options", "choices"):
            try:
                fixed.pop(key, None)
            except Exception:
                pass

    elif qtype == "fill_blank":
        try:
            answers = fixed.get("answers") or fixed.get("answer") or []
        except Exception:
            answers = []
        if isinstance(answers, str):
            answers = [answers]
        answers = [str(a).strip() for a in answers if str(a or "").strip()]
        if not answers:
            answers = [""]
            issues.append("missing_answers")
        fixed["answers"] = answers

    elif qtype == "matching":
        try:
            pairs = list(fixed.get("pairs") or [])
        except Exception:
            pairs = []
        good_pairs = [p for p in pairs
                      if isinstance(p, dict) and str(p.get("left") or "").strip()
                      and str(p.get("right") or "").strip()]
        if len(good_pairs) < 2:
            return None, ["not_enough_pairs"]
        fixed["pairs"] = good_pairs

    try:
        fixed["explanation"] = str(fixed.get("explanation") or "").strip()
    except Exception:
        fixed["explanation"] = ""

    return fixed, issues


def filter_ai_questions(
    raw_questions: Iterable[Dict[str, Any]],
    existing_questions: Iterable[Dict[str, Any]] = (),
) -> Tuple[List[Dict[str, Any]], Dict[str, int]]:
    """Kiem tra + khu trung cho ca lo cau AI tra ve.

    Tra ve (danh_sach_cau_hop_le, thong_ke) voi thong_ke:
    kept / dropped_duplicate / dropped_invalid / fixed
    """
    kept: List[Dict[str, Any]] = []
    stats = {"kept": 0, "dropped_duplicate": 0, "dropped_invalid": 0, "fixed": 0}
    seen: List[Dict[str, Any]] = list(existing_questions or [])

    for raw in raw_questions or ():
        fixed, issues = validate_question(raw)
        if not fixed:
            stats["dropped_invalid"] += 1
            continue
        if issues:
            stats["fixed"] += 1
        if is_duplicate(fixed, seen):
            stats["dropped_duplicate"] += 1
            continue
        seen.append(fixed)
        kept.append(fixed)
        stats["kept"] += 1

    return kept, stats
