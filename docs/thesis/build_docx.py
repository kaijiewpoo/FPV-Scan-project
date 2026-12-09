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

def fld(par, instr, result="1"):
    for t, txt in (("begin", None), (None, instr), ("separate", None), ("text", result), ("end", None)):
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

# ---------- ส่วนนำ (ลำดับตามคู่มือ: ปกใน ไทย/อังกฤษ, หน้าอนุมัติ ไทย/อังกฤษ, บทคัดย่อ ไทย/อังกฤษ, กิตติกรรมประกาศ, สารบัญ, สารบัญตาราง, สารบัญภาพ) ----------
# ปกนอก (ปกแข็ง) และใบรองปกไม่อยู่ในไฟล์นี้
for nm, sz in (("TblCaption", 16), ("FigCaption", 16)):
    stl = st.add_style(nm, 1); stl.base_style = st["Normal"]; setfont(stl, sz)
st["TblCaption"].paragraph_format.keep_with_next = True
st["FigCaption"].paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER

def pbreak():
    doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)

def abstract_parts():
    md = (HERE.parent / "abstract.md").read_text(encoding="utf-8")
    body = md.split("<b>บทคัดย่อ</b></p>")[1].split("<p align=\"right\">")[0]
    paras = [x.strip() for x in body.strip().split("\n\n") if x.strip()]
    meta = [l for l in md.splitlines() if l.startswith("| ") and "---" not in l and l.strip() != "| | |"]
    return meta, paras

# ส่วน 1: ปกใน/หน้าอนุมัติ (4 หน้า นับเลข ก-ง แต่ไม่แสดงเลข)
margins(doc.sections[0]); unlink(doc.sections[0]); pgnum(doc.sections[0], "thaiLetters", 1)
TH_TITLE = "เครื่องรับพกพาต้นแบบสำหรับตรวจจับสัญญาณวิดีโอโดรน FPV แบบอนาล็อก"
EN_TITLE = "FPV-SCAN: A Handheld Prototype for Passive Detection of Analog FPV Drone Video Signals"
center("", before=48)
center(TH_TITLE, 16, True, after=60)
center("[ชื่อ-นามสกุล]", 16, after=60)
center("ปริญญานิพนธ์นี้เป็นส่วนหนึ่งของการศึกษาตามหลักสูตร [ชื่อหลักสูตร]", 16)
center("สาขาวิชา [สาขาวิชา]  ภาควิชา [ภาควิชา]", 16)
center("วิทยาลัยเทคโนโลยีอุตสาหกรรม", 16)
center("มหาวิทยาลัยเทคโนโลยีพระจอมเกล้าพระนครเหนือ", 16)
center("พ.ศ. [____]", 16)
center("(ร่างบทที่ 1–5 ยังไม่ผ่านการตรวจจากอาจารย์ที่ปรึกษา)", 14, before=40)
pbreak()
center("", before=48)
center(EN_TITLE, 16, True, after=60)
center("[Full name]", 16, after=60)
center("A project submitted in partial fulfillment of the requirements for [degree name]", 16)
center("[Program], [Department]", 16)
center("College of Industrial Technology", 16)
center("King Mongkut's University of Technology North Bangkok", 16)
center("[Academic year, C.E.]", 16)
center("[English title and wording must be checked against the college's official English cover form]", 14, before=40)
pbreak()
center("[หน้าอนุมัติ (ไทย)]", 16, True, before=120, after=12)
center("ให้ใช้แบบฟอร์มหน้าอนุมัติทางการของวิทยาลัยแทนหน้านี้ ผมไม่มีแบบฟอร์มจริง จึงไม่ได้สร้างข้อความอนุมัติหรือรายชื่อกรรมการ", 14)
pbreak()
center("[Approval page (English)]", 16, True, before=120, after=12)
center("Replace this page with the college's official approval form.", 14)

# ส่วน 2: บทคัดย่อ เป็นต้นไป (เลขหน้าไทย เริ่มที่ จ. ตามคู่มือ)
s = doc.add_section(WD_SECTION.NEW_PAGE); margins(s); unlink(s); pgnum(s, "thaiLetters", 5)
for hf in (s.footer, s.first_page_footer):
    clear(hf); p = hf.paragraphs[0]; p.alignment = WD_ALIGN_PARAGRAPH.CENTER; fld(p, "PAGE")
meta, paras = abstract_parts()
center("บทคัดย่อ", 20, True, after=12)
for m in meta:
    cells = [c.strip() for c in m.strip().strip("|").split("|")]
    if len(cells) == 2 and cells[0]:
        para(f"{cells[0]} {cells[1]}", indent=False)
for x in paras:
    if x.startswith("คำสำคัญ"): para(x, indent=False)
    else: para(x)
pbreak()
center("Abstract", 20, True, after=12)
para("[ร่างภาษาอังกฤษโดย AI แปลจากบทคัดย่อภาษาไทย ต้องตรวจโดยผู้จัดทำและอาจารย์ก่อนใช้]", indent=False).runs[0].italic = True
EN_ABS = [
 "Analog FPV drones cost only about USD 400–500, yet they cause heavy losses. A Ukrainian field medic reported that 60–70% of the wounds treated came from FPV drones, and the United Nations recorded 3,030 civilian casualties from short-range drones between February 2022 and April 2025. Armored vehicles worth USD 2–5 million have been reported destroyed by drones costing a few hundred dollars. A verifiable figure for Ukrainian military casualties from drones was not found [add figure when a verifiable source is available]. Small drones fly fast and low and are hard to detect by eye or radar, leaving almost no time to take cover, while dedicated detectors start at roughly USD 1,000.",
 "This project develops a low-cost, receive-only handheld device for the 5.8 GHz band, at an estimated phase 1 cost of THB 1,500–2,800, to warn of nearby analog drones transmitting video. An ESP32 controls an RX5808 module over SPI, scans 40 channels in about 1.5 seconds per sweep, reads the RSSI, takes the median of all channels as the noise floor, and alerts through an OLED display, a buzzer and an LED when a channel exceeds the threshold for two consecutive sweeps.",
 "A Wokwi simulation confirmed that the alert logic, filtering, muting and alert release work as designed. The device has not yet been tested with real hardware and radio signals, so its accuracy and detection range are unknown, and it cannot yet be concluded that it reduces casualties. It does not support digital or fiber-optic drones, and the 1.2 and 3.3 GHz bands are left for future work.",
]
for x in EN_ABS: para(x)
para("Keywords: FPV drone, passive detection, RSSI, ESP32, RX5808", indent=False)
pbreak()
center("กิตติกรรมประกาศ", 20, True, after=12)
para("[ผู้จัดทำเขียนเอง ผมไม่ได้ร่างข้อความขอบคุณเพราะเป็นความรู้สึกส่วนตัว โดยทั่วไปกล่าวถึงอาจารย์ที่ปรึกษา ผู้ให้ความช่วยเหลือ และบุคคลในครอบครัว และระบุการใช้ AI ช่วยงานตามข้อกำหนดของวิทยาลัยถ้ามี ดู docs/ai-usage-log.md]")
pbreak()
center("สารบัญ", 20, True, after=12)
p = doc.add_paragraph(); fld(p, 'TOC \\o "1-2" \\h \\z \\u', "คลิกขวาที่นี่แล้วเลือก Update Field เพื่อสร้างสารบัญ")
pbreak()
center("สารบัญตาราง", 20, True, after=12)
p = doc.add_paragraph(); fld(p, 'TOC \\h \\z \\t "TblCaption,1"', "คลิกขวาที่นี่แล้วเลือก Update Field")
pbreak()
center("สารบัญภาพ", 20, True, after=12)
p = doc.add_paragraph(); fld(p, 'TOC \\h \\z \\t "FigCaption,1"', "คลิกขวาที่นี่แล้วเลือก Update Field")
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
            p = doc.add_paragraph(style="FigCaption" if ln.startswith("**ภาพที่") else "TblCaption"); inline(p, ln)
            i += 1; continue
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
