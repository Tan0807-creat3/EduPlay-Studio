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
from datetime import date

from eduplay.core.i18n import I18n

try:  # python-docx có thể chưa cài; service chỉ dùng khi xuất đề
    from docx.shared import Pt  # noqa: N814
except Exception:  # pragma: no cover
    Pt = None


_ESSAY_ANSWER_LENGTH_LIMIT = 60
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
        """Quy tắc: đáp án ngắn có xuống dòng hoặc khá dài -> tự luận."""
        answers = list((q or {}).get("answers", []) or [])
        lines = [str(a).strip() for a in answers if str(a).strip()]
        if len(lines) >= 2:
            return True
        return any(len(line) >= _ESSAY_ANSWER_LENGTH_LIMIT for line in lines)

    @staticmethod
    def _points(q: dict) -> float:
        try:
            return float((q or {}).get("points", 0) or 0)
        except Exception:
            return 0.0

    @staticmethod
    def _points_text(q: dict) -> str:
        p = ExamExportService._points(q)
        if p <= 0:
            return ""
        return ("%.1f" % p).replace(".", ",").rstrip(",0") + " điểm" if p else ""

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
        from docx.enum.text import WD_ALIGN_PARAGRAPH
        from docx.shared import Cm, Pt

        lang = self.lang
        name = str(self.project.get("name") or "").strip() or _t("export.exam.default_title", lang, "ĐỀ KIỂM TRA")

        # 3-col institutional header: Sở | Trường | (Đề gồm … trang)
        table = doc.add_table(rows=1, cols=3)
        table.alignment = 0
        c = table.rows[0].cells
        self._cell_text(c[0], _t("export.exam.department_line", lang, "SỞ GIÁO DỤC VÀ ĐÀO TẠO ……………"), bold=True)
        self._cell_text(c[1], _t("export.exam.school_line", lang, "TRƯỜNG THPT ……………………"), bold=True)
        self._cell_text(c[2], _t("export.exam.pages_note", lang, "(Đề gồm … trang)"), italic=True)

        # Centered title block
        self._center(doc, name.upper(), bold=True, size=14)
        try:
            year = date.today().year
            year_text = "NĂM HỌC %d – %d" % (year, year + 1)
        except Exception:
            year_text = "NĂM HỌC ………"
        self._center(doc, year_text, bold=True, size=13)
        subject = str(self.project.get("subject") or "").strip() or "………"
        grade = str(self.project.get("grade") or "").strip() or "………"
        self._center(doc, _t("export.exam.subject_line", lang, "Môn:") + " %s – " % subject + _t("export.exam.grade_line", lang, "Lớp") + " %s" % grade, bold=True, size=13)
        self._center(doc, _t("export.exam.duration_line", lang, "Thời gian làm bài: ……… phút"), italic=False)
        self._center(doc, _t("export.exam.note_line", lang, "(không kể thời gian phát đề)"), italic=True)

        # Mã đề (right aligned) + student info line + lưu ý
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(4)
        run = p.add_run(_t("export.exam.exam_code", lang, "Mã đề 101"))
        run.bold = True
        p.alignment = WD_ALIGN_PARAGRAPH.RIGHT

        p = doc.add_paragraph()
        p.add_run(_t("export.exam.student_line", lang, "Họ và tên thí sinh: ……………………………………  Số báo danh: ……………"))
        p = doc.add_paragraph()
        p.add_run(_t("export.exam.warning_line", lang, "Lưu ý: Thí sinh không được sử dụng tài liệu. Giám thị coi thi không giải thích gì thêm."))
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
        p.add_run(text)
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
                p.add_run(line[0] + "        ").add_tab()
                p.add_run(line[1])
            else:
                p.add_run(line[0])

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
        for i, s in enumerate(statements):
            cells = table.rows[i + 1].cells
            self._cell_text(cells[0], "%s) %s" % (chr(97 + i), str(s.get("text") or "").strip()))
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
            points=self._fmt_points(total_points) or "10",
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
            for i, opt in enumerate(options):
                correct = bool(opt.get("correct")) if isinstance(opt, dict) else False
                if correct:
                    return letters[i] + ". " + str(opt.get("text") if isinstance(opt, dict) else opt).strip()
            return "—"
        if part == "tf":
            stmts = list(q.get("statements", []) or [])
            if not stmts:
                return _t("export.exam.tf_true_short", lang, "Đ") if bool(q.get("correct_answer")) else _t("export.exam.tf_false_short", lang, "S")
            marks = []
            for i, s in enumerate(stmts):
                marks.append("%s) %s" % (chr(97 + i), _t("export.exam.tf_true_short", lang, "Đ") if bool(s.get("correct")) else _t("export.exam.tf_false_short", lang, "S")))
            return "  ".join(marks)
        if part == "matching":
            pairs = list(q.get("pairs", []) or [])
            return "; ".join("%d → %s" % (i + 1, chr(97 + i)) for i in range(len(pairs)))
        # essay / short
        answers = list(q.get("answers", []) or [])
        lines = [str(a).strip() for a in answers if str(a).strip()]
        if not lines:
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
        p = cell.paragraphs[0]
        if center:
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run(str(text or ""))
        run.bold = bold
        run.italic = italic

    def _merge_cells(self, table, row, c0, c1):
        try:
            table.rows[row].cells[c0].merge(table.rows[row].cells[c1])
        except Exception:
            pass

    def _add_question_image(self, doc, q):
        """Chèn ảnh của câu hỏi (data URI hoặc đường dẫn) nếu có."""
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
                    doc.add_picture(io.BytesIO(data), width=None)
                    doc.paragraphs[-1].alignment = 1
                except Exception:
                    pass
                break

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
