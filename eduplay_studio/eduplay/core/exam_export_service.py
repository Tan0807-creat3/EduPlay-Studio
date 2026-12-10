# -*- coding: utf-8 -*-
"""
ExamExportService — xuất dự án EduPlay ra file Word "đề kiểm tra".

Định dạng theo mẫu docs/De_kiem_tra_mau_Toan_10.docx:
  * Đề trống (không in đáp án trong phần đề).
  * PHẦN I  — Trắc nghiệm nhiều phương án lựa chọn.
  * PHẦN II — Trắc nghiệm đúng/sai (mỗi câu nhiều ý a) b) c) d), mỗi ý
    đánh Đ/S vào ô).
  * PHẦN III — Câu nối và câu tự luận (matching, điền từ, trả lời ngắn,
    tự luận).
  * Kết thúc phần đề: "--- HẾT ---", sau đó sang trang mới là
    "PHẦN ĐÁP ÁN VÀ HƯỚNG DẪN CHẤM" với bảng đáp án + biểu điểm.

Quy tắc chuyển "Trả lời ngắn" thành "Tự luận": nếu danh sách đáp án có
>= 2 dòng (nghĩa là đáp án có xuống dòng) hoặc một đáp án khá dài
(>= 60 ký tự), câu hỏi được xuất thành câu tự luận (khung "Bài làm:").
"""

import base64
import io
import os
import re
from datetime import date

from eduplay.core.i18n import I18n

try:  # python-docx có thể chưa cài; service chỉ dùng khi xuất đề
    from docx.shared import Pt  # noqa: N814
except Exception:  # pragma: no cover
    Pt = None

try:  # chuyển công thức LaTeX -> Equation (OMML) cho Word
    from eduplay.core import math_omml
except Exception:  # pragma: no cover
    math_omml = None


_ESSAY_ANSWER_LENGTH_LIMIT = 100  # đáp án dài hơn 100 ký tự mới thành tự luận

# Tiền tố "a) " / "b." đôi khi đã nằm sẵn trong text của ý Đúng/Sai
# (khi import từ Word) — bỏ đi để khỏi bị lặp "c) c)" khi xuất.
_TF_LEAD_LETTER_RE = re.compile(r"^\s*[a-hA-H][\)\.]\s*")
_TF_RUBRIC = (
    "Thí sinh trả lời từ câu {start} đến câu {end}. Trong mỗi câu, ở từng ý "
    "a), b), c), d), thí sinh đánh dấu “Đúng” hoặc “Sai” vào ô tương ứng. "
    "Điểm tối đa mỗi câu là {max_points} điểm: 1 ý đúng 0,1 điểm; 2 ý đúng "
    "0,25 điểm; 3 ý đúng 0,5 điểm; 4 ý đúng trở lên 1,0 điểm."
)


def _t(key: str, lang: str, default: str, **kwargs) -> str:
    try:
        val = I18n.t(key, lang, **kwargs)
        if val and str(val).strip() and not str(val).strip().startswith("[") and str(val) != str(key):
            return str(val)
    except Exception:
        pass
    if kwargs:
        try:
            return str(default).format(**kwargs)
        except Exception:
            pass
    return default


class ExamExportService:
    """Sinh file .docx đề kiểm tra trống + bảng đáp án từ dự án EduPlay."""

    def __init__(self, project: dict):
        self.project = dict(project or {})
        self.lang = "vi"
        try:
            self.lang = I18n.current_language() or "vi"
        except Exception:
            self.lang = "vi"

    # ------------------------------------------------------------------ #
    #  Public entry point
    # ------------------------------------------------------------------ #
    def export(self, file_path: str) -> str:
        """Sinh đề ra file_path và trả về đường dẫn đã xuất."""
        from docx import Document
        from docx.enum.table import WD_TABLE_ALIGNMENT
        from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
        from docx.oxml.ns import qn
        from docx.shared import Cm, Pt
        globals()["_Cm"] = Cm

        questions = list(self.project.get("questions", []) or [])
        if not questions:
            raise ValueError(_t("export.exam.error_no_questions", self.lang, "Dự án chưa có câu hỏi nào để xuất đề."))

        doc = Document()
        self._setup_page(doc)

        groups = self._classify(questions)
        # Điểm theo app; nếu tổng vượt 100 thì chuẩn hoá về đúng 100 điểm
        # (giữ nguyên tỷ lệ trọng số giữa các câu).
        raw_total = sum(self._raw_points(q) for q in questions)
        self._point_scale = (100.0 / raw_total) if raw_total > 100 else 1.0
        total_points = sum(self._points(q) for q in questions)

        self._build_header(doc, len(questions), total_points)
        numbering = self._build_body(doc, groups)
        self._build_end_marker(doc)
        self._build_answer_section(doc, groups, numbering, total_points)

        # Font mặc định: Times New Roman 12 (chuẩn đề thi Việt Nam)
        style = doc.styles["Normal"]
        style.font.name = "Times New Roman"
        style.font.size = Pt(12)
        style.element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")

        os.makedirs(os.path.dirname(os.path.abspath(file_path)) or ".", exist_ok=True)
        doc.save(file_path)
        return file_path

    # ------------------------------------------------------------------ #
    #  Classification
    # ------------------------------------------------------------------ #
    @staticmethod
    def _norm_type(q: dict) -> str:
        t = str((q or {}).get("type", "")).strip().lower()
        return t or "multiple_choice"

    def _classify(self, questions):
        mc, tf, matching, essay = [], [], [], []
        for q in questions:
            t = self._norm_type(q)
            if t == "multiple_choice":
                mc.append(q)
            elif t in ("true_false", "truefalse", "boolean", "tf", "dung_sai", "đúng_sai"):
                tf.append(q)
            elif t == "matching":
                matching.append(q)
            else:
                essay.append(q)
        return {"mc": mc, "tf": tf, "matching": matching, "essay": essay}

    @staticmethod
    def _is_essay(q: dict) -> bool:
        """Quy tắc: chỉ đáp án dài hơn 100 ký tự mới thành tự luận."""
        answers = list((q or {}).get("answers", []) or [])
        lines = [str(a).strip() for a in answers if str(a).strip()]
        return any(len(line) > _ESSAY_ANSWER_LENGTH_LIMIT for line in lines)

    def _points(self, q: dict) -> float:
        """Điểm của câu (đã chuẩn hoá nếu tổng đề vượt 100 điểm)."""
        raw = self._raw_points(q)
        scale = getattr(self, "_point_scale", 1.0) or 1.0
        if scale == 1.0:
            return raw
        return round(raw * scale, 2)

    @staticmethod
    def _raw_points(q: dict) -> float:
        try:
            v = float((q or {}).get("points", 1) or 0)
        except Exception:
            v = 0.0
        return v if v > 0 else 1.0

    def _points_text(self, q: dict) -> str:
        p = self._points(q)
        if p <= 0:
            return ""
        return self._fmt_points(p) + " điểm"

    # ------------------------------------------------------------------ #
    #  Page setup + header
    # ------------------------------------------------------------------ #
    def _setup_page(self, doc):
        from docx.shared import Cm

        for section in doc.sections:
            section.page_width = Cm(21.0)
            section.page_height = Cm(29.7)
            section.top_margin = Cm(1.5)
            section.bottom_margin = Cm(1.5)
            section.left_margin = Cm(2.0)
            section.right_margin = Cm(1.5)

    def _build_header(self, doc, n_questions, total_points):
        """Đầu trang trang 1 — bám theo mẫu docs/De_kiem_tra_mau_Toan_10.docx:

        * Tiêu đề căn giữa, đậm, 14pt (tên đề).
        * Bảng 2 ô CÓ VIỀN: trái (Sở/Trường/(Đề gồm … trang)) —
          phải (Năm học/Môn/Thời gian/Mã đề).
        * Dòng "Họ và tên thí sinh …" + dòng "Lưu ý:" in đậm (12pt).
        """
        from docx.enum.text import WD_ALIGN_PARAGRAPH
        from docx.shared import Cm, Pt
        from docx.oxml import parse_xml
        from docx.oxml.ns import qn

        lang = self.lang
        name = str(self.project.get("name") or "").strip()

        # 1) Tiêu đề lớn căn giữa (14pt, đậm) — tên đề
        title = name.upper() if name else _t("export.exam.default_title", lang, "ĐỀ KIỂM TRA")
        self._center(doc, title, bold=True, size=14)

        # 2) Bảng 2 ô có viền như mẫu
        table = doc.add_table(rows=1, cols=2)
        table.alignment = 1  # center
        c = table.rows[0].cells
        try:
            c[0].width = Cm(8.5)
            c[1].width = Cm(8.5)
        except Exception:
            pass

        def _line(cell, text, bold=False, italic=False):
            p = cell.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            run = p.add_run(text)
            run.bold = bold
            run.italic = italic
            return p

        # Ô trái: đơn vị
        c[0].paragraphs[0].text = ""
        _line(c[0], _t("export.exam.department_line", lang, "SỞ GIÁO DỤC VÀ ĐÀO TẠO ……………"), bold=True)
        _line(c[0], _t("export.exam.school_line", lang, "TRƯỜNG THPT ……………………"), bold=True)
        _line(c[0], _t("export.exam.pages_note", lang, "(Đề gồm … trang)"), italic=True)

        # Ô phải: đề thi
        c[1].paragraphs[0].text = ""
        if not name:
            _line(c[1], _t("export.exam.exam_title", lang, "ĐỀ KIỂM TRA"), bold=True)
        try:
            year = date.today().year
            year_text = _t("export.exam.year_line", lang, "NĂM HỌC {y1} – {y2}", y1=year, y2=year + 1)
        except Exception:
            year_text = "NĂM HỌC ………"
        _line(c[1], year_text, bold=True)
        subject = str(self.project.get("subject") or "").strip() or "………"
        grade = str(self.project.get("grade") or "").strip() or "………"
        _line(c[1], _t("export.exam.subject_line", lang, "Môn:") + " %s – %s %s" % (
            subject, _t("export.exam.grade_line", lang, "Lớp"), grade), bold=True)
        _line(c[1], _t("export.exam.duration_line", lang, "Thời gian làm bài: ……… phút"), italic=True)
        _line(c[1], _t("export.exam.note_line", lang, "(không kể thời gian phát đề)"), italic=True)
        _line(c[1], _t("export.exam.exam_code", lang, "Mã đề 101"), bold=True)

        # Viền bảng như mẫu
        try:
            tbl = table._tbl
            tblPr = tbl.tblPr
            old_borders = tblPr.find(qn("w:tblBorders"))
            if old_borders is not None:
                tblPr.remove(old_borders)
            borders = parse_xml(
                '<w:tblBorders xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
                '<w:top w:val="single" w:sz="8" w:space="0" w:color="000000"/>'
                '<w:left w:val="single" w:sz="8" w:space="0" w:color="000000"/>'
                '<w:bottom w:val="single" w:sz="8" w:space="0" w:color="000000"/>'
                '<w:right w:val="single" w:sz="8" w:space="0" w:color="000000"/>'
                '<w:insideH w:val="single" w:sz="8" w:space="0" w:color="000000"/>'
                '<w:insideV w:val="single" w:sz="8" w:space="0" w:color="000000"/>'
                "</w:tblBorders>"
            )
            tblPr.append(borders)
        except Exception:
            pass

        # 3) Dòng thí sinh + lưu ý (in đậm như mẫu)
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(8)
        p.add_run(_t("export.exam.student_line", lang, "Họ và tên thí sinh: ……………………………………  Số báo danh: ……………"))
        p = doc.add_paragraph()
        run = p.add_run(_t("export.exam.warning_line", lang, "Lưu ý: Thí sinh không được sử dụng tài liệu. Giám thị coi thi không giải thích gì thêm."))
        run.bold = True
        p.paragraph_format.space_after = Pt(10)

    # ------------------------------------------------------------------ #
    #  Body
    # ------------------------------------------------------------------ #
    def _build_body(self, doc, groups):
        """Sinh phần đề; trả về dict ánh xạ câu -> (part, question)."""
        lang = self.lang
        numbering = {}  # index in continuous numbering -> (part, question, number)
        n = 0

        mc = groups["mc"]
        if mc:
            pts = sum(self._points(q) for q in mc)
            self._part_title(doc, _t("export.exam.part1", lang, "PHẦN I. Trắc nghiệm nhiều phương án lựa chọn") + " (%s)" % self._fmt_points(pts))
            self._note(doc, _t(
                "export.exam.part1_note", lang,
                "Thí sinh trả lời từ câu {start} đến câu {end}. Mỗi câu thí sinh chỉ chọn một phương án.",
                start=n + 1, end=n + len(mc),
            ))
            for q in mc:
                n += 1
                numbering[n] = ("mc", q, n)
                self._mc_question(doc, n, q)

        tf = groups["tf"]
        if tf:
            pts = sum(self._points(q) for q in tf)
            max_pts = max((self._points(q) for q in tf), default=1.0)
            self._part_title(doc, _t("export.exam.part2", lang, "PHẦN II. Trắc nghiệm đúng/sai") + " (%s)" % self._fmt_points(pts))
            self._note(doc, _t(
                "export.exam.part2_rubric", lang,
                _TF_RUBRIC,
                start=n + 1, end=n + len(tf), max_points=self._fmt_points(max_pts),
            ))
            for q in tf:
                n += 1
                numbering[n] = ("tf", q, n)
                self._tf_question(doc, n, q)

        matching = groups["matching"]
        essay = groups["essay"]
        if matching or essay:
            pts = sum(self._points(q) for q in matching + essay)
            title = _t("export.exam.part3", lang, "PHẦN III. Câu nối và câu tự luận")
            if matching and not essay:
                title = _t("export.exam.part3_matching", lang, "PHẦN III. Câu nối")
            elif essay and not matching:
                title = _t("export.exam.part3_essay", lang, "PHẦN III. Câu tự luận")
            self._part_title(doc, title + " (%s)" % self._fmt_points(pts))
            for q in matching:
                n += 1
                numbering[n] = ("matching", q, n)
                self._matching_question(doc, n, q)
            for q in essay:
                n += 1
                numbering[n] = ("essay", q, n)
                q_type = self._norm_type(q)
                if q_type == "fill_blank":
                    self._fill_question(doc, n, q)
                elif self._is_essay(q):
                    self._essay_question(doc, n, q)
                else:
                    self._short_question(doc, n, q)

        return numbering

    # ------------------------------------------------------------------ #
    #  Question renderers
    # ------------------------------------------------------------------ #
    def _question_stem(self, doc, n, q, suffix_points=True):
        from docx.shared import Pt

        text = str(q.get("question") or q.get("text") or "").strip()
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(2)
        run = p.add_run("Câu %d. " % n)
        run.bold = True
        self._rich(p, text)
        if suffix_points:
            pts = self._points_text(q)
            if pts:
                p.add_run(" (%s)" % pts)
        self._add_question_image(doc, q)
        return p

    def _mc_question(self, doc, n, q):
        from docx.shared import Cm

        self._question_stem(doc, n, q)
        options = list(q.get("options", []) or [])
        letters = "ABCDEFGH"
        pairs = []
        for i, opt in enumerate(options):
            txt = opt.get("text") if isinstance(opt, dict) else str(opt)
            if txt is None:
                txt = ""
            pairs.append("%s. %s" % (letters[i], str(txt).strip()))
        # 2 options per row, like the sample (A./B. then C./D.)
        for r in range(0, len(pairs), 2):
            line = pairs[r:r + 2]
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Cm(1.0)
            from docx.shared import Pt
            p.paragraph_format.space_after = Pt(2)
            if len(line) == 2:
                # tab keeps the B./D. column aligned; spaces guarantee a gap
                self._rich(p, line[0])
                p.add_run("        ").add_tab()
                self._rich(p, line[1])
            else:
                self._rich(p, line[0])

    @staticmethod
    def _strip_stmt_letter(text: str) -> str:
        """Bỏ tiền tố "a) " nằm sẵn trong text của ý (tránh lặp "c) c)")."""
        return _TF_LEAD_LETTER_RE.sub("", str(text or ""), count=1).strip()

    def _tf_question(self, doc, n, q):
        from docx.enum.table import WD_TABLE_ALIGNMENT
        from docx.shared import Cm, Pt

        statements = list(q.get("statements", []) or [])
        if not statements:
            # Câu Đ/S đơn: câu hỏi chính nó thành ý a)
            statements = [{"text": str(q.get("question") or "").strip() or "…", "correct": bool(q.get("correct_answer"))}]
            stem = ""
        else:
            stem = str(q.get("question") or "").strip()

        if stem:
            p = doc.add_paragraph()
            p.paragraph_format.space_after = Pt(2)
            run = p.add_run("Câu %d. " % n)
            run.bold = True
            p.add_run(stem)
            pts = self._points_text(q)
            if pts:
                p.add_run(" (%s)" % pts)
            p.add_run("")
            self._add_question_image(doc, q)
            intro = doc.add_paragraph(_t("export.exam.tf_intro", self.lang, "Xét tính đúng/sai của các khẳng định sau:"))
            intro.paragraph_format.space_after = Pt(4)
        else:
            self._question_stem(doc, n, q, suffix_points=False)

        table = doc.add_table(rows=1 + len(statements), cols=3)
        table.style = "Table Grid"
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        widths = (Cm(11.5), Cm(2.3), Cm(2.3))
        hdr = table.rows[0].cells
        self._cell_text(hdr[0], _t("export.exam.tf_content", self.lang, "Nội dung"), bold=True, center=True)
        self._cell_text(hdr[1], _t("export.exam.tf_true", self.lang, "Đúng"), bold=True, center=True)
        self._cell_text(hdr[2], _t("export.exam.tf_false", self.lang, "Sai"), bold=True, center=True)
        mark_true = _t("export.exam.tf_mark_true", self.lang, "Đúng")
        mark_false = _t("export.exam.tf_mark_false", self.lang, "Sai")
        for i, s in enumerate(statements):
            cells = table.rows[i + 1].cells
            self._cell_text(cells[0], "%s) %s" % (chr(97 + i), self._strip_stmt_letter(s.get("text"))))
            # Ghi đáp án của ý ngay dưới nội dung: "Đúng" / "Sai"
            mark = mark_true if bool(s.get("correct")) else mark_false
            mp = cells[0].add_paragraph()
            if math_omml:
                math_omml.add_rich_runs(mp, mark, bold=True)
            else:
                mp.add_run(mark).bold = True
            self._cell_text(cells[1], "", center=True)
            self._cell_text(cells[2], "", center=True)
        # fix widths
        for row in table.rows:
            for i, cell in enumerate(row.cells):
                if i < len(widths):
                    cell.width = widths[i]
        doc.add_paragraph().paragraph_format.space_after = Pt(2)

    def _matching_question(self, doc, n, q):
        from docx.enum.table import WD_TABLE_ALIGNMENT
        from docx.shared import Cm, Pt

        p = self._question_stem(doc, n, q)
        pairs = list(q.get("pairs", []) or [])
        if not pairs:
            return
        table = doc.add_table(rows=max(2, 1 + len(pairs)), cols=2)
        table.style = "Table Grid"
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        hdr = table.rows[0].cells
        self._cell_text(hdr[0], _t("export.exam.match_col_a", self.lang, "Cột A"), bold=True, center=True)
        self._cell_text(hdr[1], _t("export.exam.match_col_b", self.lang, "Cột B"), bold=True, center=True)
        for i, pr in enumerate(pairs):
            cells = table.rows[i + 1].cells
            self._cell_text(cells[0], "%d) %s" % (i + 1, str(pr.get("left", "")).strip()))
            self._cell_text(cells[1], "%s) %s" % (chr(97 + i), str(pr.get("right", "")).strip()))
        doc.add_paragraph().paragraph_format.space_after = Pt(2)

    def _essay_question(self, doc, n, q):
        self._question_stem(doc, n, q)
        p = doc.add_paragraph()
        p.add_run(_t("export.exam.essay_do_it_here", self.lang, "Bài làm:")).bold = True
        for _ in range(6):
            line = doc.add_paragraph()
            line.paragraph_format.space_after = None
            # use plain underscore-free empty lines; teachers write by hand
        doc.add_paragraph().paragraph_format.space_after = None

    def _fill_question(self, doc, n, q):
        self._question_stem(doc, n, q)
        p = doc.add_paragraph()
        p.add_run(_t("export.exam.fill_answer_line", self.lang, "Điền vào chỗ trống: ………………………………………"))

    def _short_question(self, doc, n, q):
        self._question_stem(doc, n, q)
        p = doc.add_paragraph()
        p.add_run(_t("export.exam.short_answer_line", self.lang, "Trả lời: ………………………………………………………"))

    # ------------------------------------------------------------------ #
    #  End marker + answer section
    # ------------------------------------------------------------------ #
    def _build_end_marker(self, doc):
        from docx.enum.text import WD_ALIGN_PARAGRAPH

        doc.add_paragraph()
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.add_run(_t("export.exam.the_end", self.lang, "------------------------------- HẾT -------------------------------"))

    def _build_answer_section(self, doc, groups, numbering, total_points):
        from docx.enum.table import WD_TABLE_ALIGNMENT
        from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
        from docx.shared import Cm, Pt

        lang = self.lang
        code = _t("export.exam.exam_code", lang, "Mã đề 101")

        # Page break
        p = doc.add_paragraph()
        p.add_run().add_break(WD_BREAK.PAGE)

        title = _t("export.exam.answers_title", lang, "PHẦN ĐÁP ÁN VÀ HƯỚNG DẪN CHẤM")
        self._center(doc, "%s – %s" % (title, code), bold=True, size=14)

        # A. Answer table (every question)
        self._heading(doc, _t("export.exam.answers_table_title", lang, "A. Đáp án và biểu điểm"), size=13)

        table = doc.add_table(rows=1, cols=4)
        table.style = "Table Grid"
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        hdr = table.rows[0].cells
        self._cell_text(hdr[0], _t("export.exam.answers_col_q", lang, "Câu"), bold=True, center=True)
        self._cell_text(hdr[1], _t("export.exam.answers_col_ans", lang, "Đáp án"), bold=True, center=True)
        self._cell_text(hdr[2], _t("export.exam.answers_col_points", lang, "Điểm"), bold=True, center=True)
        self._cell_text(hdr[3], _t("export.exam.answers_col_guide", lang, "Hướng dẫn chấm / Lời giải ngắn"), bold=True, center=True)
        widths = (Cm(1.4), Cm(4.0), Cm(1.8), Cm(9.5))

        for num in sorted(numbering.keys()):
            part, q, _ = numbering[num]
            ans = self._answer_text(part, q)
            cells = table.add_row().cells
            self._cell_text(cells[0], str(num), center=True)
            self._cell_text(cells[1], ans)
            self._cell_text(cells[2], self._fmt_points(self._points(q)) or "—", center=True)
            self._cell_text(cells[3], str(q.get("explanation") or "").strip())
        for row in table.rows:
            for i, cell in enumerate(row.cells):
                if i < len(widths):
                    cell.width = widths[i]
        doc.add_paragraph()

        # B. Essay grading guide
        essays = [(num, q) for num in sorted(numbering.keys()) for (part, q, _) in [numbering[num]] if part == "essay" and self._is_essay(q)]
        if essays:
            self._heading(doc, _t("export.exam.essay_guide_title", lang, "B. Hướng dẫn chấm chi tiết phần tự luận"), size=13)
            for num, q in essays:
                pts = self._fmt_points(self._points(q))
                p = doc.add_paragraph()
                run = p.add_run("Câu %d (%s điểm)" % (num, pts))
                run.bold = True
                expl = str(q.get("explanation") or "").strip()
                answers = list(q.get("answers", []) or [])
                if expl:
                    for line in expl.split("\n"):
                        line = line.strip()
                        if not line:
                            continue
                        li = doc.add_paragraph(style="List Bullet")
                        li.add_run(line)
                elif answers:
                    li = doc.add_paragraph(style="List Bullet")
                    li.add_run(_t("export.exam.expected_answer", lang, "Đáp án mong đợi: ") + " | ".join(str(a) for a in answers if str(a).strip()))
                else:
                    li = doc.add_paragraph(style="List Bullet")
                    li.add_run(_t("export.exam.grade_manual", lang, "Chấm theo yêu cầu của đề, chia đều biểu điểm."))

        p = doc.add_paragraph()
        run = p.add_run(_t(
            "export.exam.total_note", lang,
            "Ghi chú: Điểm toàn bài là {points} điểm. Thí sinh giải đúng bằng cách khác vẫn được đủ điểm tương ứng.",
            points=("100" if (getattr(self, "_point_scale", 1.0) or 1.0) != 1.0 else (self._fmt_points(total_points) or "10")),
        ))
        run.italic = True

    # ------------------------------------------------------------------ #
    #  Answer text per question
    # ------------------------------------------------------------------ #
    def _answer_text(self, part, q) -> str:
        lang = self.lang
        if part == "mc":
            options = list(q.get("options", []) or [])
            letters = "ABCDEFGH"

            def _opt_text(o) -> str:
                if isinstance(o, dict):
                    return str(o.get("text") or o.get("label") or o.get("value") or "").strip()
                return str(o or "").strip()

            # Ưu tiên correct_answer dạng chỉ số (0 = A, 1 = B, …) — định dạng
            # phổ biến khi import từ Word/PDF (options là list chuỗi).
            ca = q.get("correct_answer")
            if isinstance(ca, int) and not isinstance(ca, bool) and 0 <= ca < len(options):
                return letters[ca] + ". " + _opt_text(options[ca])
            for i, opt in enumerate(options):
                if isinstance(opt, dict) and bool(opt.get("correct")):
                    return letters[i] + ". " + _opt_text(opt)
            return "—"
        if part == "tf":
            mark_true = _t("export.exam.tf_mark_true", lang, "Đúng")
            mark_false = _t("export.exam.tf_mark_false", lang, "Sai")
            stmts = list(q.get("statements", []) or [])
            if not stmts:
                ca_tf = q.get("correct_answer")
                if isinstance(ca_tf, str) and ca_tf.strip():
                    return ca_tf.strip()
                return mark_true if bool(ca_tf) else mark_false
            lines = []
            for i, s in enumerate(stmts):
                mark = mark_true if bool(s.get("correct")) else mark_false
                lines.append("%s) %s" % (chr(97 + i), mark))
            return "\n".join(lines)
        if part == "matching":
            pairs = list(q.get("pairs", []) or [])
            return "; ".join("%d → %s" % (i + 1, chr(97 + i)) for i in range(len(pairs)))
        # essay / short — LUÔN có đáp án trong phần đáp án
        answers = list(q.get("answers", []) or [])
        lines = [str(a).strip() for a in answers if str(a).strip()]
        if not lines:
            expl = str(q.get("explanation") or "").strip()
            if expl:
                return expl
            return _t("export.exam.essay_open", lang, "(Tự luận — theo hướng dẫn chấm)")
        if self._is_essay(q):
            return _t("export.exam.essay_answer_note", lang, "Tự luận: ") + " | ".join(lines)
        return " | ".join(lines)

    # ------------------------------------------------------------------ #
    #  Helpers
    # ------------------------------------------------------------------ #
    @staticmethod
    def _fmt_points(v) -> str:
        try:
            v = float(v)
        except Exception:
            return ""
        if v <= 0:
            return ""
        # Hiển thị tối đa 2 chữ số thập phân (điểm chuẩn hoá có thể lẻ)
        s = ("%.2f" % v).rstrip("0").rstrip(".")
        if "," not in s and "." not in s:
            s = ("%.1f" % v).rstrip("0").rstrip(".")
        return s.replace(".", ",")

    def _part_title(self, doc, text):
        from docx.shared import Pt

        p = doc.add_paragraph()
        run = p.add_run(text)
        run.bold = True
        p.paragraph_format.space_before = Pt(8)
        p.paragraph_format.space_after = Pt(4)

    def _note(self, doc, text):
        p = doc.add_paragraph()
        run = p.add_run(text)
        run.italic = True
        p.paragraph_format.space_after = Pt(6)

    def _center(self, doc, text, bold=False, size=12, italic=False):
        from docx.enum.text import WD_ALIGN_PARAGRAPH
        from docx.shared import Pt

        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run(text)
        run.bold = bold
        run.italic = italic
        if size and size != 12:
            run.font.size = Pt(size)

    def _heading(self, doc, text, size=13):
        from docx.shared import Pt

        p = doc.add_paragraph()
        run = p.add_run(text)
        run.bold = True
        if size:
            run.font.size = Pt(size)
        p.paragraph_format.space_before = Pt(6)
        p.paragraph_format.space_after = Pt(4)

    def _cell_text(self, cell, text, bold=False, italic=False, center=False):
        from docx.enum.text import WD_ALIGN_PARAGRAPH

        cell.text = ""
        first = True
        for line in str(text or "").split("\n"):
            if first:
                p = cell.paragraphs[0]
                first = False
            else:
                p = cell.add_paragraph()
            if center:
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            if math_omml and math_omml.has_math(line):
                math_omml.add_rich_runs(p, line, bold=bold, italic=italic)
            else:
                run = p.add_run(line)
                run.bold = bold
                run.italic = italic

    def _rich(self, p, text, bold=False, italic=False):
        """Thêm văn bản (kèm công thức OMML nếu có) vào paragraph sẵn có."""
        if math_omml:
            math_omml.add_rich_runs(p, text, bold=bold, italic=italic)
            return None
        run = p.add_run(str(text or ""))
        run.bold = bool(bold)
        run.italic = bool(italic)
        return run

    def _merge_cells(self, table, row, c0, c1):
        try:
            table.rows[row].cells[c0].merge(table.rows[row].cells[c1])
        except Exception:
            pass

    # Kích thước khung ảnh tối đa trong đề (cm) — trình bày gọn gàng như đề gốc:
    # ảnh căn giữa, không vượt quá 10cm ngang / 6cm dọc, có khoảng đệm trên dưới.
    _IMG_MAX_W_CM = 10.0
    _IMG_MAX_H_CM = 6.0

    def _add_question_image(self, doc, q):
        """Chèn ảnh của câu hỏi (data URI hoặc đường dẫn) nếu có.

        Ảnh được tự căn chỉnh vừa khung câu hỏi: giữ nguyên tỷ lệ, không
        vượt quá 12cm ngang / 6,5cm dọc (khổ A4 với lề chuẩn).
        """
        entries = []
        img = str(q.get("image") or "").strip()
        if img:
            entries.append(img)
        for it in list(q.get("images", []) or []):
            s = str(it or "").strip()
            if s and s not in entries:
                entries.append(s)
        for entry in entries[:1]:
            data = self._image_bytes(entry)
            if data:
                try:
                    from docx.shared import Cm

                    w_px, h_px, dpi = self._image_dimensions(data)
                    if w_px and h_px:
                        dpi = float(dpi) if dpi else 96.0
                        if dpi < 36:  # dpi sai trong metadata
                            dpi = 96.0
                        w_cm = w_px / dpi * 2.54
                        h_cm = h_px / dpi * 2.54
                        scale = min(1.0, self._IMG_MAX_W_CM / w_cm, self._IMG_MAX_H_CM / h_cm)
                        doc.add_picture(
                            io.BytesIO(data),
                            width=Cm(round(w_cm * scale, 2)),
                            height=Cm(round(h_cm * scale, 2)),
                        )
                    else:
                        # không đọc được kích thước -> giới hạn chiều rộng
                        doc.add_picture(io.BytesIO(data), width=Cm(self._IMG_MAX_W_CM))
                    img_p = doc.paragraphs[-1]
                    img_p.alignment = 1  # căn giữa như đề gốc
                    try:
                        from docx.shared import Pt as _Pt

                        img_p.paragraph_format.space_before = _Pt(6)
                        img_p.paragraph_format.space_after = _Pt(8)
                        img_p.paragraph_format.first_line_indent = _Pt(0)
                        img_p.paragraph_format.left_indent = _Pt(0)
                    except Exception:
                        pass
                except Exception:
                    try:
                        doc.add_picture(io.BytesIO(data), width=None)
                        doc.paragraphs[-1].alignment = 1
                    except Exception:
                        pass
                break

    @staticmethod
    def _image_dimensions(data: bytes):
        """Trả về (width_px, height_px, dpi) của ảnh; (None, None, None) nếu lỗi."""
        try:
            from PIL import Image

            im = Image.open(io.BytesIO(data))
            dpi = None
            try:
                raw = (im.info or {}).get("dpi")
                if raw and raw[0]:
                    dpi = float(raw[0])
            except Exception:
                dpi = None
            return int(im.size[0]), int(im.size[1]), dpi
        except Exception:
            pass
        try:  # PNG IHDR
            if data[:8] == b"\x89PNG\r\n\x1a\n" and len(data) >= 24:
                import struct

                w, h = struct.unpack(">II", data[16:24])
                return int(w), int(h), None
        except Exception:
            pass
        try:  # JPEG SOF
            if data[:2] == b"\xff\xd8":
                import struct

                i = 2
                while i + 9 < len(data):
                    if data[i] != 0xFF:
                        i += 1
                        continue
                    marker = data[i + 1]
                    if marker in (0xD8, 0x01) or 0xD0 <= marker <= 0xD7:
                        i += 2
                        continue
                    seg_len = struct.unpack(">H", data[i + 2 : i + 4])[0]
                    if 0xC0 <= marker <= 0xCF and marker not in (0xC4, 0xC8, 0xCC):
                        h, w = struct.unpack(">HH", data[i + 5 : i + 9])
                        return int(w), int(h), None
                    i += 2 + seg_len
        except Exception:
            pass
        return None, None, None

    def _image_bytes(self, entry: str):
        try:
            if entry.lower().startswith("data:"):
                _, _, b64 = entry.partition(",")
                return base64.b64decode(b64)
            from eduplay.core.path_resolver import PathResolver

            norm = PathResolver.normalize_user_path(entry)
            if norm:
                entry = norm
            resolved = PathResolver.resolve_user_file(entry) if hasattr(PathResolver, "resolve_user_file") else None
            if resolved and os.path.isfile(str(resolved)):
                with open(str(resolved), "rb") as f:
                    return f.read()
            if os.path.isfile(entry):
                with open(entry, "rb") as f:
                    return f.read()
        except Exception:
            return None
        return None
