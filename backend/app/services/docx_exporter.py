"""
Xuất Biên bản cuộc họp chuẩn thể thức văn bản hành chính Việt Nam (.docx)
Theo chuẩn Nghị định 30/2020/NĐ-CP — tự động thích nghi theo Hồ sơ Doanh nghiệp (Organization Profile).
"""
from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

from backend.app.core.config import EXPORTS_DIR


def _set_cell_shading(cell, fill_hex: str) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), fill_hex)
    tcPr.append(shd)


def _remove_table_borders(table) -> None:
    tblPr = table._tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for side in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = OxmlElement(f"w:{side}")
        el.set(qn("w:val"), "none")
        borders.append(el)
    tblPr.append(borders)


def _fmt_time(seconds: float) -> str:
    s = int(max(seconds, 0))
    mm, ss = divmod(s, 60)
    hh, mm = divmod(mm, 60)
    return f"{hh:02d}:{mm:02d}:{ss:02d}" if hh else f"{mm:02d}:{ss:02d}"


def export_meeting_minutes_docx(
    meeting_id: int,
    title: str,
    meeting_code: str,
    location: str,
    chairperson: str,
    secretary: str,
    participants: str,
    created_at: datetime,
    summary: Dict[str, Any],
    transcript: List[Dict[str, Any]],
    org_name: str = "DOANH NGHIỆP / TỔ CHỨC",
    parent_org: str = "",
    city_name: str = "Việt Nam",
    doc_prefix: str = "BB-HỌP",
    include_transcript: bool = True,
) -> Path:
    """Tạo file Word (.docx) chuẩn hành chính Việt Nam theo Hồ sơ Doanh nghiệp."""
    doc = Document()

    for section in doc.sections:
        section.page_width = Cm(21.0)
        section.page_height = Cm(29.7)
        section.top_margin = Cm(2.0)
        section.bottom_margin = Cm(2.0)
        section.left_margin = Cm(3.0)
        section.right_margin = Cm(2.0)

        footer = section.footer
        fp = footer.paragraphs[0]
        fp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        fr = fp.add_run(
            f"Tài liệu nội bộ {org_name} - Tạo bởi MeetOps AI | Ngày xuất: {datetime.now().strftime('%d/%m/%Y %H:%M')}"
        )
        fr.font.name = "Times New Roman"
        fr.font.size = Pt(9)
        fr.font.italic = True
        fr.font.color.rgb = RGBColor(100, 116, 139)

    normal_style = doc.styles["Normal"]
    normal_style.font.name = "Times New Roman"
    normal_style.font.size = Pt(13)

    # --- QUỐC HIỆU & TIÊU NGỮ ---
    hdr_table = doc.add_table(rows=1, cols=2)
    hdr_table.alignment = WD_TABLE_ALIGNMENT.CENTER
    _remove_table_borders(hdr_table)

    c_left, c_right = hdr_table.rows[0].cells
    p_left = c_left.paragraphs[0]
    p_left.alignment = WD_ALIGN_PARAGRAPH.CENTER
    if parent_org.strip():
        r1 = p_left.add_run(f"{parent_org.strip().upper()}\n")
        r1.font.size = Pt(11)
    r2 = p_left.add_run(f"{(org_name or 'DOANH NGHIỆP').upper()}\n")
    r2.font.bold = True
    r2.font.size = Pt(11)
    r3 = p_left.add_run(f"Số: {meeting_code or f'{doc_prefix}-{meeting_id:03d}'}")
    r3.font.size = Pt(11)

    p_right = c_right.paragraphs[0]
    p_right.alignment = WD_ALIGN_PARAGRAPH.CENTER
    rr1 = p_right.add_run("CỘNG HÒA XÃ HỘI CHỦ NGHĨA VIỆT NAM\n")
    rr1.font.bold = True
    rr1.font.size = Pt(11)
    rr2 = p_right.add_run("Độc lập - Tự do - Hạnh phúc\n")
    rr2.font.bold = True
    rr2.font.underline = True
    rr2.font.size = Pt(12)
    rr3 = p_right.add_run(f"{city_name or 'Việt Nam'}, ngày {created_at.day:02d} tháng {created_at.month:02d} năm {created_at.year}")
    rr3.font.italic = True
    rr3.font.size = Pt(11)

    doc.add_paragraph()

    # --- TIÊU ĐỀ BIÊN BẢN ---
    p_title = doc.add_paragraph()
    p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    rt = p_title.add_run("BIÊN BẢN CUỘC HỌP\n")
    rt.font.bold = True
    rt.font.size = Pt(15)
    rt.font.color.rgb = RGBColor(15, 45, 92)
    rsub = p_title.add_run(title.upper())
    rsub.font.bold = True
    rsub.font.size = Pt(13)

    def _add_heading(text: str) -> None:
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(10)
        p.paragraph_format.space_after = Pt(4)
        r = p.add_run(text)
        r.font.bold = True
        r.font.size = Pt(13)
        r.font.color.rgb = RGBColor(15, 45, 92)

    _add_heading("I. THÔNG TIN CHUNG")
    meta_rows = [
        ("Thời gian:", created_at.strftime("%H:%M, ngày %d/%m/%Y")),
        ("Địa điểm:", location or "Phòng họp Trung tâm"),
        ("Chủ tọa:", chairperson or "Chủ tọa cuộc họp"),
        ("Thư ký:", secretary or "Thư ký cuộc họp"),
        ("Thành phần tham dự:", participants or "Các phòng ban / bộ phận liên quan"),
    ]
    for label, val in meta_rows:
        pm = doc.add_paragraph()
        pm.paragraph_format.space_after = Pt(2)
        rl = pm.add_run(f"• {label} ")
        rl.font.bold = True
        pm.add_run(val)

    _add_heading("II. TÓM TẮT DIỄN BIẾN CHÍNH")
    exec_sum = summary.get("executive_summary") or "Chưa có nội dung tóm tắt."
    p_sum = doc.add_paragraph(exec_sum)
    p_sum.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY

    for idx, topic in enumerate(summary.get("topics") or [], start=1):
        pt = doc.add_paragraph()
        pt.paragraph_format.space_before = Pt(4)
        rt_title = pt.add_run(f"{idx}. {topic.get('title', 'Chuyên đề')}: ")
        rt_title.font.bold = True
        pt.add_run(topic.get("summary", ""))

    _add_heading("III. KẾT LUẬN VÀ CHỈ ĐẠO CỦA CHỦ TỌA")
    conclusions = summary.get("conclusions") or []
    if conclusions:
        for idx, c in enumerate(conclusions, start=1):
            pc = doc.add_paragraph(f"{idx}. {c}")
            pc.paragraph_format.space_after = Pt(3)
            pc.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    else:
        doc.add_paragraph("Chưa ghi nhận kết luận cụ thể.")

    _add_heading("IV. BẢNG PHÂN CÔNG ĐẦU VIỆC (ACTION ITEMS)")
    actions = summary.get("action_items") or []
    act_table = doc.add_table(rows=1, cols=5)
    act_table.style = "Table Grid"
    act_table.alignment = WD_TABLE_ALIGNMENT.CENTER

    headers = ["STT", "Người / Bộ phận phụ trách", "Nội dung công việc", "Thời hạn", "Ưu tiên"]
    col_widths = [Cm(1.2), Cm(3.8), Cm(6.8), Cm(2.4), Cm(1.8)]
    hdr_cells = act_table.rows[0].cells
    for i, text in enumerate(headers):
        hdr_cells[i].width = col_widths[i]
        _set_cell_shading(hdr_cells[i], "0F2D5C")
        p = hdr_cells[i].paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run(text)
        r.font.bold = True
        r.font.size = Pt(11)
        r.font.color.rgb = RGBColor(255, 255, 255)

    if actions:
        for idx, item in enumerate(actions, start=1):
            row_cells = act_table.add_row().cells
            vals = [
                str(idx),
                str(item.get("assignee", "")),
                str(item.get("task", "")),
                str(item.get("deadline", "")),
                str(item.get("priority", "Trung bình")),
            ]
            for i, val in enumerate(vals):
                row_cells[i].width = col_widths[i]
                p = row_cells[i].paragraphs[0]
                if i in (0, 3, 4):
                    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                r = p.add_run(val)
                r.font.size = Pt(11)
    else:
        row_cells = act_table.add_row().cells
        row_cells[2].paragraphs[0].add_run("Không có đầu việc phát sinh.")

    # --- KHUNG CHỮ KÝ ---
    doc.add_paragraph()
    sig_table = doc.add_table(rows=1, cols=2)
    sig_table.alignment = WD_TABLE_ALIGNMENT.CENTER
    _remove_table_borders(sig_table)

    sc_left, sc_right = sig_table.rows[0].cells
    pl = sc_left.paragraphs[0]
    pl.alignment = WD_ALIGN_PARAGRAPH.CENTER
    rl1 = pl.add_run("THƯ KÝ CUỘC HỌP\n")
    rl1.font.bold = True
    rl2 = pl.add_run("(Ký và ghi rõ họ tên)\n\n\n\n")
    rl2.font.italic = True
    rl2.font.size = Pt(11)
    rl3 = pl.add_run(secretary or "")
    rl3.font.bold = True

    pr = sc_right.paragraphs[0]
    pr.alignment = WD_ALIGN_PARAGRAPH.CENTER
    rr_s1 = pr.add_run("CHỦ TỌA CUỘC HỌP\n")
    rr_s1.font.bold = True
    rr_s2 = pr.add_run("(Ký và ghi rõ họ tên)\n\n\n\n")
    rr_s2.font.italic = True
    rr_s2.font.size = Pt(11)
    rr_s3 = pr.add_run(chairperson or "")
    rr_s3.font.bold = True

    if include_transcript and transcript:
        doc.add_page_break()
        _add_heading("PHỤ LỤC: NỘI DUNG CHUYỂN ĐỔI GIỌNG NÓI CHI TIẾT (TRANSCRIPT)")
        for seg in transcript:
            p = doc.add_paragraph()
            p.paragraph_format.space_after = Pt(4)
            ts = f"[{_fmt_time(seg.get('start', 0))} - {_fmt_time(seg.get('end', 0))}] "
            r_ts = p.add_run(ts)
            r_ts.font.size = Pt(10)
            r_ts.font.color.rgb = RGBColor(100, 116, 139)
            r_spk = p.add_run(f"{seg.get('speaker', 'Speaker')}: ")
            r_spk.font.bold = True
            r_spk.font.size = Pt(11)
            r_txt = p.add_run(seg.get("text", ""))
            r_txt.font.size = Pt(11)

    safe_code = "".join(c if c.isalnum() or c in "-_" else "_" for c in (meeting_code or f"BienBan_{meeting_id}"))
    out_path = EXPORTS_DIR / f"BienBan_{safe_code}_{meeting_id}.docx"
    doc.save(str(out_path))
    return out_path
