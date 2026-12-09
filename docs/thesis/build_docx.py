"""สร้างไฟล์ Word รวมบท 1-5 พร้อมปกและสารบัญ ตามรูปแบบ วท.อ. มจพ. (docs/kmutnb-format-guide.md)
ใช้: python docs/thesis/build_docx.py   -> docs/thesis/thesis-ch1-5.docx
หมายเหตุ: เปิดไฟล์ใน Word แล้วกด F9 / คลิกขวาที่สารบัญ > Update Field เพื่อให้เลขหน้าถูกต้อง"""
import re, pathlib
from docx import Document
from docx.shared import Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.enum.section import WD_SECTION
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

HERE = pathlib.Path(__file__).parent
FONT = "Angsana UPC"
doc = Document()

def setfont(style, size, bold=False):
    style.font.name = FONT; style.font.size = Pt(size); style.font.bold = bold
    rpr = style.element.get_or_add_rPr(); rf = rpr.find(qn("w:rFonts"))
    if rf is None: rf = OxmlElement("w:rFonts"); rpr.append(rf)
    for a in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"): rf.set(qn(a), FONT)
    from docx.shared import RGBColor
    style.font.color.rgb = RGBColor(0, 0, 0)

st = doc.styles
setfont(st["Normal"], 16)
st["Normal"].paragraph_format.space_after = Pt(0)
st["Normal"].paragraph_format.space_before = Pt(0)
setfont(st["Heading 1"], 20, True)
st["Heading 1"].paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
st["Heading 1"].paragraph_format.space_after = Pt(16)
setfont(st["Heading 2"], 16, True)
st["Heading 2"].paragraph_format.space_before = Pt(16)
st["Heading 2"].paragraph_format.keep_with_next = True

def margins(sec):
    sec.page_width, sec.page_height = Cm(21), Cm(29.7)
    sec.top_margin = Cm(3.81); sec.left_margin = Cm(3.81)
    sec.bottom_margin = Cm(2.54); sec.right_margin = Cm(2.54)
    sec.header_distance = Cm(2.54); sec.footer_distance = Cm(1.27)

def fld(par, instr):
    for t, txt in (("begin", None), (None, instr), ("separate", None), ("text", "1"), ("end", None)):
        r = par.add_run()
        if t == "text": r.text = txt
        elif t is None:
            e = OxmlElement("w:instrText"); e.set(qn("xml:space"), "preserve"); e.text = txt; r._r.append(e)
        else:
            e = OxmlElement("w:fldChar"); e.set(qn("w:fldCharType"), t); r._r.append(e)

def pgnum(sec, fmt=None, start=None):
    p = sec._sectPr; n = p.find(qn("w:pgNumType"))
    if n is None: n = OxmlElement("w:pgNumType"); p.append(n)
    if fmt: n.set(qn("w:fmt"), fmt)
    if start is not None: n.set(qn("w:start"), str(start))

def unlink(sec):
    sec.header.is_linked_to_previous = False; sec.footer.is_linked_to_previous = False
    sec.first_page_header.is_linked_to_previous = False; sec.first_page_footer.is_linked_to_previous = False

def clear(hf):
    for p in hf.paragraphs:
        for r in p.runs: r.text = ""

def center(text, size=16, bold=False, before=0, after=0):
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(before); p.paragraph_format.space_after = Pt(after)
    r = p.add_run(text); r.bold = bold; r.font.size = Pt(size); return p

def inline(par, text, bold_all=False):
    text = re.sub(r"\[([^\]]+)\]\((?!#)[^)]*\)", r"\1", text)      # [text](url) -> text
    text = text.replace("`", "")
    for part in re.split(r"(\*\*[^*]+\*\*)", text):
        if part.startswith("**") and part.endswith("**"):
            r = par.add_run(part[2:-2]); r.bold = True
        elif part:
            r = par.add_run(part); r.bold = bold_all

def para(text, indent=True):
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    if indent: p.paragraph_format.first_line_indent = Cm(1)
    inline(p, text); return p

def table(rows):
    t = doc.add_table(rows=len(rows), cols=len(rows[0])); t.style = "Table Grid"
    for i, row in enumerate(rows):
        for j, c in enumerate(row):
            cell = t.cell(i, j); cell.text = ""
            p = cell.paragraphs[0]; inline(p, c, bold_all=(i == 0))
            for r in p.runs: r.font.size = Pt(14)
    doc.add_paragraph()

# ---------- ปกใน ----------
margins(doc.sections[0]); unlink(doc.sections[0])
center("", before=48)
center("เครื่องรับพกพาต้นแบบสำหรับตรวจจับสัญญาณวิดีโอโดรน FPV แบบอนาล็อก", 16, True, after=60)
center("[ชื่อ-นามสกุล]", 16, after=60)
center("ปริญญานิพนธ์นี้เป็นส่วนหนึ่งของการศึกษาตามหลักสูตร [ชื่อหลักสูตร]", 16)
center("สาขาวิชา [สาขาวิชา]  ภาควิชา [ภาควิชา]", 16)
center("วิทยาลัยเทคโนโลยีอุตสาหกรรม", 16)
center("มหาวิทยาลัยเทคโนโลยีพระจอมเกล้าพระนครเหนือ", 16)
center("พ.ศ. [____]", 16)
center("(ร่างบทที่ 1–5 ยังไม่ผ่านการตรวจจากอาจารย์ที่ปรึกษา)", 14, before=40)

# ---------- สารบัญ ----------
s = doc.add_section(WD_SECTION.NEW_PAGE); margins(s); unlink(s); pgnum(s, "thaiLetters", 2)
for hf in (s.footer, s.first_page_footer):
    clear(hf); p = hf.paragraphs[0]; p.alignment = WD_ALIGN_PARAGRAPH.CENTER; fld(p, "PAGE")
center("สารบัญ", 20, True, after=12)
p = doc.add_paragraph(); fld(p, 'TOC \\o "1-2" \\h \\z \\u')
sets = doc.settings.element; u = OxmlElement("w:updateFields"); u.set(qn("w:val"), "true"); sets.append(u)

# ---------- บทที่ 1-3 ----------
def chapter(md, first):
    lines = md.splitlines(); i = 0; started = False
    while i < len(lines):
        ln = lines[i].rstrip()
        if ln.startswith("<!--"):
            while "-->" not in lines[i]: i += 1
            i += 1; continue
        if "<p align=\"center\">" in ln and "บทที่" in ln:
            nums = re.findall(r"<b>(.*?)</b>", ln); doc_title = " ".join(nums)
            sec = doc.add_section(WD_SECTION.NEW_PAGE); margins(sec); unlink(sec)
            sec.different_first_page_header_footer = True
            if first: pgnum(sec, "decimal", 1)
            clear(sec.header); hp = sec.header.paragraphs[0]; hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT; fld(hp, "PAGE")
            clear(sec.footer); clear(sec.first_page_header); clear(sec.first_page_footer)
            sec.top_margin = Cm(3.81)
            h = doc.add_paragraph(doc_title, style="Heading 1")
            h.paragraph_format.space_before = Pt(36)      # หน้าแรกของบท ห่างขอบบน ~5.08 ซม.
            first = False; i += 1; continue
        if ln.startswith("```"):
            i += 1
            while not lines[i].startswith("```"): i += 1
            para("[แทรกแผนภาพ/Flowchart เป็นภาพ ตามที่ระบุในหัวข้อ]", indent=False).runs[0].italic = True
            i += 1; continue
        if ln.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                if not all(re.fullmatch(r":?-+:?", c) for c in cells): rows.append(cells)
                i += 1
            table(rows); continue
        if ln.startswith("## "):
            doc.add_paragraph(ln[3:], style="Heading 2"); i += 1; continue
        if ln.strip() in ("", "---") or ln.startswith("<"): i += 1; continue
        if ln.startswith("- "):
            p = doc.add_paragraph(); p.paragraph_format.left_indent = Cm(1.5); p.paragraph_format.first_line_indent = Cm(-0.5)
            inline(p, "• " + ln[2:]); i += 1; continue
        if re.match(r"^\*\*(ตารางที่|ภาพที่)", ln):
            p = doc.add_paragraph(); inline(p, ln)
            if ln.startswith("**ภาพที่"): p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.keep_with_next = ln.startswith("**ตารางที่"); i += 1; continue
        if ln.startswith("## เอกสารอ้างอิง"): break
        para(ln, indent=not re.match(r"^(\d+\.\d|\[\d+\]|\d+\.\s)", ln)); i += 1

for f, first in (("chapter1.md", True), ("chapter2.md", False), ("chapter3.md", False), ("chapter4.md", False), ("chapter5.md", False)):
    md = (HERE / f).read_text(encoding="utf-8")
    # เอกสารอ้างอิงท้ายบทไปรวมท้ายเล่ม
    body = md.split("## เอกสารอ้างอิง")[0]
    chapter(body, first)

# เอกสารอ้างอิง (ท้ายเล่มรวมจากบท 1-2)
sec = doc.add_section(WD_SECTION.NEW_PAGE); margins(sec); unlink(sec); sec.different_first_page_header_footer = True
clear(sec.header); hp = sec.header.paragraphs[0]; hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT; fld(hp, "PAGE")
clear(sec.footer); clear(sec.first_page_header); clear(sec.first_page_footer)
doc.add_paragraph("เอกสารอ้างอิง", style="Heading 1")
para("[รวมรายการอ้างอิงของบทที่ 1–5 เรียงตามลำดับที่อ้างครั้งแรก ตามระบบตัวเลข [1], [2], … และเลือกรูปแบบรายการตามที่อาจารย์กำหนด "
     "บทที่ 1 และ 2 ใช้เลขอ้างอิงคนละชุด ต้องรวมและเรียงเลขใหม่ก่อนส่ง]", indent=False)
for f in ("chapter1.md", "chapter2.md"):
    md = (HERE / f).read_text(encoding="utf-8")
    part = md.split("## เอกสารอ้างอิง")[1]
    para(f"— จาก {f} —", indent=False)
    for ln in part.splitlines():
        if ln.startswith("[") and "]" in ln[:5]:
            p = doc.add_paragraph(); p.paragraph_format.left_indent = Cm(1.5); p.paragraph_format.first_line_indent = Cm(-1.5)
            inline(p, ln)

out = HERE / "thesis-ch1-5.docx"; doc.save(out); print("saved", out)
