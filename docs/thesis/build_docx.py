"""สร้างไฟล์ Word รวมบท 1-5 + เอกสารอ้างอิง + ภาคผนวก ตามรูปแบบ วท.อ. มจพ. (docs/kmutnb-format-guide.md)
ใช้:  python docs/thesis/build_docx.py            -> docs/thesis/thesis-ch1-5.docx
แล้ว: powershell -File tools/docx_to_pdf.ps1 docs/thesis/thesis-ch1-5.docx docs/thesis/thesis-ch1-5.pdf
      (เปิดผ่าน Word เพื่ออัปเดตสารบัญ/เลขหน้า และส่งออก PDF)
      python tools/check_layout.py docs/thesis/thesis-ch1-5.pdf   (ตรวจฟอนต์ ขนาด ขอบ เลขหน้า)

รูปแบบที่ใช้ (ตามคู่มือ วท.อ.):
  ฟอนต์ไทย AngsanaUPC 16 pt, อังกฤษ Angsana New 16 pt, ชื่อบท 20 pt ตัวหนา, หัวข้อสำคัญ 16 pt ตัวหนา
  ขอบ บน 3.81 (หน้าแรกของบท 5.08) ซ้าย 3.81 ล่าง 2.54 ขวา 2.54 ซม.
  เลขหน้าส่วนนำ ก ข ค… กลางล่าง 1.27 ซม. (ปกใน/หน้าอนุมัติไม่แสดงเลข บทคัดย่อเริ่ม จ)
  เลขหน้าเนื้อหา อารบิกมุมขวาบน ไม่แสดงเลขหน้าแรกของบท นับต่อเนื่องทั้งเล่ม
  ตาราง: ชื่ออยู่เหนือตาราง ชิดซ้าย ตัวอักษรในตาราง 14 pt หัวตารางซ้ำเมื่อข้ามหน้า
  ภาพ: ชื่ออยู่ใต้ภาพ กลางหน้า
หมายเหตุ: ฟอนต์ใน Windows ชื่อ "AngsanaUPC" (ไม่มีเว้นวรรค) ถ้าสะกดผิด Word จะแทนด้วยฟอนต์อื่นโดยไม่เตือน"""
import re, pathlib
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.enum.section import WD_SECTION
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

HERE = pathlib.Path(__file__).parent
TH, EN = "AngsanaUPC", "Angsana New"
JUSTIFY = WD_ALIGN_PARAGRAPH.THAI_JUSTIFY          # Thai Distributed: ไม่เกิดช่องว่างยาวแบบ justify ปกติ
TEXT_W = 21 - 3.81 - 2.54                           # ความกว้างพื้นที่พิมพ์ (ซม.)
doc = Document()


# ---------- ฟอนต์: ต้องตั้งทั้งชุดอักษรละติน (ascii/hAnsi) และชุดอักษรซับซ้อน (cs = ไทย) ----------
def fonts_el(rpr, size=None, bold=None, italic=None):
    rf = rpr.find(qn("w:rFonts"))
    if rf is None:
        rf = OxmlElement("w:rFonts"); rpr.insert(0, rf)
    for a in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"):
        if rf.get(qn(a)) is not None: del rf.attrib[qn(a)]
    for a in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"): rf.set(qn(a), TH)   # ค่าตั้งต้นทุกช่องเป็น AngsanaUPC
    def onoff(tag, val):
        for t in (tag, tag + "Cs"):
            e = rpr.find(qn(t))
            if e is not None: rpr.remove(e)
            if val is not None:
                e = OxmlElement(t)
                if not val: e.set(qn("w:val"), "0")
                rpr.append(e)
    if bold is not None: onoff("w:b", bold)
    if italic is not None: onoff("w:i", italic)
    if size is not None:
        for t in ("w:sz", "w:szCs"):
            e = rpr.find(qn(t))
            if e is None: e = OxmlElement(t); rpr.append(e)
            e.set(qn("w:val"), str(int(size * 2)))


def style_font(style, size, bold=False):
    rpr = style.element.get_or_add_rPr()
    fonts_el(rpr, size, bold, False)
    style.font.color.rgb = RGBColor(0, 0, 0)
    c = rpr.find(qn("w:color"))
    for a in ("w:themeColor", "w:themeShade", "w:themeTint"):
        if c is not None and c.get(qn(a)) is not None: del c.attrib[qn(a)]


# ---------- ตัดคำไทย ----------
# Word บนเครื่องที่ไม่มีพจนานุกรมไทยของ Office จะไม่ตัดบรรทัดกลางข้อความไทย (ถือทั้งช่วงที่ไม่มีเว้นวรรคเป็นคำเดียว)
# ทำให้ Thai Distributed ยืดตัวอักษรห่าง จึงแทรก zero-width space (U+200B) ระหว่างคำ โดยใช้ ICU ที่มากับ Windows 10/11
ZWSP = "​"
NO_LINE_START = set("ะัาำๅ") | {chr(c) for c in range(0x0E34, 0x0E3B)} | {chr(c) for c in range(0x0E47, 0x0E4F)}
NO_LINE_END = {chr(c) for c in range(0x0E40, 0x0E45)}          # สระหน้า เ แ โ ใ ไ
try:
    import ctypes
    _icu = ctypes.CDLL("icu.dll")
    _icu.ubrk_open.restype = ctypes.c_void_p
    _icu.ubrk_open.argtypes = [ctypes.c_int, ctypes.c_char_p, ctypes.c_wchar_p, ctypes.c_int32, ctypes.POINTER(ctypes.c_int)]
    _icu.ubrk_first.argtypes = _icu.ubrk_next.argtypes = _icu.ubrk_close.argtypes = [ctypes.c_void_p]
    _icu.ubrk_first.restype = _icu.ubrk_next.restype = ctypes.c_int32
except (OSError, AttributeError):
    _icu = None
    print("คำเตือน: ไม่พบ icu.dll จะไม่แทรกจุดตัดคำไทย ข้อความไทยอาจยืดห่างในบางบรรทัด")


def thai_wrap(s):
    if _icu is None or len(s) < 4: return s
    buf = ctypes.create_unicode_buffer(s)            # ต้องเก็บ buffer ไว้ตลอดการใช้ ICU (ICU อ้างหน่วยความจำเดิม)
    err = ctypes.c_int(0)
    bi = _icu.ubrk_open(1, b"th", buf, len(s), ctypes.byref(err))      # 1 = UBRK_WORD
    if err.value > 0: return s
    cuts, prev = [], _icu.ubrk_first(bi)
    while True:
        n = _icu.ubrk_next(bi)
        if n == -1 or n >= len(s): break
        cuts.append(n)
    _icu.ubrk_close(bi)
    out, last = [], 0
    for n in cuts:
        a, b = s[n - 1], s[n]
        if a == " " or b == " " or b in NO_LINE_START or a in NO_LINE_END: continue
        out.append(s[last:n]); last = n
    out.append(s[last:])
    return ZWSP.join(out)


THAI_RUN = re.compile(r"[฀-๿]+(?:[  ]+[฀-๿]+)*|[^฀-๿]+")


def run(par, text, size=None, bold=None, italic=None):
    """แยกข้อความเป็นช่วงอักษรไทย/ไม่ใช่ไทย: Word ใช้ฟอนต์ช่อง ascii/hAnsi กับอักษรไทยด้วย
    จึงต้องกำหนดเองทีละช่วง ไทย = AngsanaUPC, อังกฤษ/ตัวเลข = Angsana New (ตามคู่มือ)"""
    last = None
    for seg in THAI_RUN.findall(text) or [""]:
        if re.match(r"[฀-๿]", seg): seg = thai_wrap(seg)
        r = par.add_run(seg); rpr = r._r.get_or_add_rPr(); fonts_el(rpr, size, bold, italic)
        rf = rpr.find(qn("w:rFonts"))
        if re.match(r"[฀-๿]", seg): rf.set(qn("w:hint"), "cs")
        else:
            for a in ("w:ascii", "w:hAnsi"): rf.set(qn(a), EN)
        last = r
    return last


# ค่าเริ่มต้นของเอกสาร (docDefaults): ใช้กับทุกสไตล์ที่ Word สร้างเอง เช่น TOC 1, TOC 2
rpr_default = doc.styles.element.find(qn("w:docDefaults")).find(qn("w:rPrDefault")).find(qn("w:rPr"))
fonts_el(rpr_default, 16)
lang = rpr_default.find(qn("w:lang"))
if lang is None: lang = OxmlElement("w:lang"); rpr_default.append(lang)
lang.set(qn("w:val"), "en-US"); lang.set(qn("w:bidi"), "th-TH")     # ตัดคำไทยด้วยพจนานุกรมไทยของ Word

st = doc.styles
style_font(st["Normal"], 16)
pf = st["Normal"].paragraph_format
pf.space_after = Pt(0); pf.space_before = Pt(0); pf.line_spacing = 1.0
style_font(st["Heading 1"], 20, True)
h1 = st["Heading 1"].paragraph_format
h1.alignment = WD_ALIGN_PARAGRAPH.CENTER; h1.space_before = Pt(0); h1.space_after = Pt(0); h1.keep_with_next = True
style_font(st["Heading 2"], 16, True)
h2 = st["Heading 2"].paragraph_format
h2.space_before = Pt(16); h2.space_after = Pt(0); h2.keep_with_next = True   # เว้น 1 บรรทัดก่อนหัวข้อสำคัญ
for nm in ("TblCaption", "FigCaption"):
    s_ = st.add_style(nm, 1); s_.base_style = st["Normal"]; style_font(s_, 16)
st["TblCaption"].paragraph_format.keep_with_next = True
st["TblCaption"].paragraph_format.space_before = Pt(8)
st["FigCaption"].paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
st["FigCaption"].paragraph_format.space_after = Pt(8)


# ---------- ส่วน (section) และเลขหน้า ----------
def margins(sec):
    sec.page_width, sec.page_height = Cm(21), Cm(29.7)
    sec.top_margin = Cm(3.81); sec.left_margin = Cm(3.81)
    sec.bottom_margin = Cm(2.54); sec.right_margin = Cm(2.54)
    sec.header_distance = Cm(2.54); sec.footer_distance = Cm(1.27)


def pgnum(sec, fmt, start=None):
    """python-docx คัดลอก pgNumType ของส่วนก่อนหน้ามาด้วย จึงต้องลบ start ทิ้งเมื่อไม่ต้องการเริ่มนับใหม่"""
    p = sec._sectPr; n = p.find(qn("w:pgNumType"))
    if n is None: n = OxmlElement("w:pgNumType"); p.append(n)
    n.set(qn("w:fmt"), fmt)
    if start is None:
        if n.get(qn("w:start")) is not None: del n.attrib[qn("w:start")]
    else:
        n.set(qn("w:start"), str(start))


def fld(par, instr, result="1", size=None):
    for t, txt in (("begin", None), (None, instr), ("separate", None), ("text", result), ("end", None)):
        r = par.add_run(); fonts_el(r._r.get_or_add_rPr(), size)
        if t == "text": r.text = txt
        elif t is None:
            e = OxmlElement("w:instrText"); e.set(qn("xml:space"), "preserve"); e.text = txt; r._r.append(e)
        else:
            e = OxmlElement("w:fldChar"); e.set(qn("w:fldCharType"), t); r._r.append(e)


def clear(hf):
    for p in hf.paragraphs:
        for r in list(p.runs): r._r.getparent().remove(r._r)


def new_section(kind, start=None, first=False):
    """kind: 'blank' ไม่มีเลขหน้า, 'front' ก ข ค กลางล่าง, 'body' อารบิกขวาบน (ไม่แสดงหน้าแรกของบท)"""
    sec = doc.sections[0] if first else doc.add_section(WD_SECTION.NEW_PAGE)
    margins(sec)
    for hf in (sec.header, sec.footer, sec.first_page_header, sec.first_page_footer):
        hf.is_linked_to_previous = False; clear(hf)
    sec.different_first_page_header_footer = (kind == "body")
    if kind in ("blank", "front"): pgnum(sec, "thaiLetters", start)
    else: pgnum(sec, "decimal", start)
    if kind == "front":
        p = sec.footer.paragraphs[0]; p.alignment = WD_ALIGN_PARAGRAPH.CENTER; fld(p, "PAGE", "จ")
    if kind == "body":
        p = sec.header.paragraphs[0]; p.alignment = WD_ALIGN_PARAGRAPH.RIGHT; fld(p, "PAGE")
    return sec


# ---------- ย่อหน้า ----------
def center(text, size=16, bold=False, before=0, after=0, italic=None):
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(before); p.paragraph_format.space_after = Pt(after)
    run(p, text, size, bold, italic); return p


def inline(par, text, bold_all=False, size=None):
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", text)
    text = re.sub(r"\[([^\]]+)\]\((?!#)[^)]*\)", r"\1", text)      # [ข้อความ](url) -> ข้อความ
    text = text.replace("`", "").replace("<br>", " ")
    for part in re.split(r"(\*\*[^*]+\*\*)", text):
        if part.startswith("**") and part.endswith("**"): run(par, part[2:-2], size, True)
        elif part: run(par, part, size, bold_all or None)


def para(text, indent=True, align=JUSTIFY):
    p = doc.add_paragraph(); p.alignment = align
    if indent: p.paragraph_format.first_line_indent = Cm(1)
    inline(p, text); return p


def front_title(text):
    """ชื่อหน้าส่วนนำ (บทคัดย่อ สารบัญ ฯลฯ) 20 pt ตัวหนา กลางหน้า เว้น 1 บรรทัด"""
    return center(text, 20, True, after=16)


def page_break():
    p = doc.add_paragraph(); p.add_run().add_break(WD_BREAK.PAGE)


def table(rows):
    t = doc.add_table(rows=len(rows), cols=len(rows[0])); t.style = "Table Grid"
    t.alignment = 1                                  # กลางหน้า
    for i, row in enumerate(rows):
        for j, c in enumerate(row):
            cell = t.cell(i, j); p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER if i == 0 else WD_ALIGN_PARAGRAPH.LEFT
            inline(p, c, bold_all=(i == 0), size=14)
    trpr = t.rows[0]._tr.get_or_add_trPr()                # หัวตารางซ้ำบนหน้าถัดไป
    h = OxmlElement("w:tblHeader"); trpr.append(h)
    for r_ in t.rows:                                    # ไม่ให้แถวเดียวถูกตัดข้ามหน้า
        c = OxmlElement("w:cantSplit"); r_._tr.get_or_add_trPr().append(c)
    sp = doc.add_paragraph(); sp.paragraph_format.space_after = Pt(0)


def picture(path, max_w=TEXT_W - 1.0, max_h=15.5):
    import struct
    data = path.read_bytes(); w, h = struct.unpack(">II", data[16:24])   # ขนาดจาก PNG header
    width = min(max_w, max_h * w / h)
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.keep_with_next = True; p.paragraph_format.space_before = Pt(8)
    p.add_run().add_picture(str(path), width=Cm(width))


def caption(ln):
    """**ตารางที่ 3-1  ชื่อ** ข้อความต่อท้าย -> ป้ายตัวหนา + ชื่อ, ข้อความต่อท้ายที่ไม่ใช่เลขอ้างอิงคืนไปเป็นหมายเหตุ"""
    m = re.match(r"^\*\*((?:ตารางที่|ภาพที่) [\dก-ฮ]+-\d+)\s+(.*?)\*\*\s*(.*)$", ln)
    label, title, tail = m[1], m[2], m[3]
    cites = re.match(r"^((?:\[\d+\](?:,\s*)?)+)\s*(.*)$", tail)
    if cites: title += " " + cites[1].strip(); tail = cites[2]
    p = doc.add_paragraph(style="FigCaption" if label.startswith("ภาพ") else "TblCaption")
    run(p, label, bold=True); run(p, "  " + title)
    return tail.strip()


# ================= ส่วนนำ =================
# ปกนอก (ปกแข็ง) และใบรองปกไม่อยู่ในไฟล์นี้ (ทำที่ร้านเข้าเล่มตามแบบของวิทยาลัย)
TH_TITLE = "เครื่องรับพกพาต้นแบบสำหรับตรวจจับสัญญาณวิดีโอโดรน FPV แบบอนาล็อก"
EN_TITLE = "FPV-SCAN: A Handheld Prototype for Passive Detection of Analog FPV Drone Video Signals"

# ส่วน 1: ปกใน ไทย/อังกฤษ และหน้าอนุมัติ ไทย/อังกฤษ = ก–ง (นับแต่ไม่แสดงเลข)
new_section("blank", 1, first=True)
center(TH_TITLE, 20, True, before=48, after=120)
center("[ชื่อ-นามสกุล]", 16, after=160)
for t in ("ปริญญานิพนธ์นี้เป็นส่วนหนึ่งของการศึกษาตามหลักสูตร [ชื่อหลักสูตร]", "สาขาวิชา [สาขาวิชา]  ภาควิชา [ภาควิชา]",
          "วิทยาลัยเทคโนโลยีอุตสาหกรรม", "มหาวิทยาลัยเทคโนโลยีพระจอมเกล้าพระนครเหนือ", "ปีการศึกษา [____]",
          "ลิขสิทธิ์ของมหาวิทยาลัยเทคโนโลยีพระจอมเกล้าพระนครเหนือ"):
    center(t)
center("[ร่าง: ข้อความบนปกในต้องตรวจกับแบบฟอร์มทางการของวิทยาลัย]", 14, before=40, italic=True)
page_break()
center(EN_TITLE, 20, True, before=48, after=120)
center("[Full name]", 16, after=160)
for t in ("A Project Submitted in Partial Fulfillment of the Requirements for the [Degree name]",
          "Program in [Program]  Department of [Department]", "College of Industrial Technology",
          "King Mongkut's University of Technology North Bangkok", "Academic Year [____]",
          "Copyright of King Mongkut's University of Technology North Bangkok"):
    center(t)
center("[Draft: check wording against the college's official English inner-cover form]", 14, before=40, italic=True)
page_break()
center("[หน้าอนุมัติ (ไทย)]", 16, True, before=120, after=16)
center("ให้ใช้แบบฟอร์มหน้าอนุมัติทางการของวิทยาลัยแทนหน้านี้ (ไม่ได้สร้างข้อความอนุมัติหรือรายชื่อกรรมการ)", 14)
page_break()
center("[Approval page (English)]", 16, True, before=120, after=16)
center("Replace this page with the college's official approval form.", 14)

# ส่วน 2: บทคัดย่อ เป็นต้นไป เลขหน้าเริ่มที่ จ
new_section("front", 5)


def abstract_parts():
    md = (HERE.parent / "abstract.md").read_text(encoding="utf-8")
    body = md.split("<b>บทคัดย่อ</b></p>")[1].split("<p align=\"right\">")[0]
    paras = [x.strip() for x in body.strip().split("\n\n") if x.strip()]
    meta = [l for l in md.splitlines() if l.startswith("| ") and "---" not in l and l.strip() != "| | |"]
    return meta, paras


def en_abstract():
    md = (HERE.parent / "abstract-en.md").read_text(encoding="utf-8")
    body = md.split("**Abstract**")[1].split("**Keywords:**")[0]
    body = re.sub(r"\*\*\[\d [^\]]*\]\*\*\s*", "", body)
    return [x.strip() for x in body.strip().split("\n\n") if x.strip()]


meta, paras = abstract_parts()
front_title("บทคัดย่อ")
for m in meta:
    cells = [c.strip() for c in m.strip().strip("|").split("|")]
    if len(cells) == 2 and cells[0]: para(f"{cells[0]} {cells[1]}", indent=False, align=WD_ALIGN_PARAGRAPH.LEFT)
doc.add_paragraph()
for x in paras:
    if x.startswith("คำสำคัญ"): doc.add_paragraph(); para(x, indent=False, align=WD_ALIGN_PARAGRAPH.LEFT)
    else: para(x)
page_break()
front_title("Abstract")
p = para("[Draft translated by AI from the Thai abstract; must be checked by the author and advisor]", indent=False)
for r in p.runs: fonts_el(r._r.get_or_add_rPr(), italic=True)
for x in en_abstract(): para(x, align=WD_ALIGN_PARAGRAPH.JUSTIFY)
doc.add_paragraph()
para("Keywords: FPV drone, passive detection, RSSI, ESP32, RX5808", indent=False, align=WD_ALIGN_PARAGRAPH.LEFT)
page_break()
front_title("กิตติกรรมประกาศ")
para("[ผู้จัดทำเขียนเอง โดยทั่วไปกล่าวถึงอาจารย์ที่ปรึกษา ผู้ให้ความช่วยเหลือ และครอบครัว และระบุการใช้ AI ช่วยงานตามข้อกำหนดของวิทยาลัย (ดู docs/ai-usage-log.md)]")
page_break()
front_title("สารบัญ")
p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.RIGHT; run(p, "หน้า", bold=True)
p = doc.add_paragraph(); fld(p, 'TOC \\o "1-2" \\h \\z \\u', "คลิกขวาแล้วเลือก Update Field")
page_break()
front_title("สารบัญตาราง")
p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.RIGHT; run(p, "หน้า", bold=True)
p = doc.add_paragraph(); fld(p, 'TOC \\h \\z \\t "TblCaption,1"', "คลิกขวาแล้วเลือก Update Field")
page_break()
front_title("สารบัญภาพ")
p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.RIGHT; run(p, "หน้า", bold=True)
p = doc.add_paragraph(); fld(p, 'TOC \\h \\z \\t "FigCaption,1"', "คลิกขวาแล้วเลือก Update Field")
u = OxmlElement("w:updateFields"); u.set(qn("w:val"), "true"); doc.settings.element.append(u)


# ================= เนื้อหา =================
def chapter_heading(line1, line2=None, start=None):
    """ชื่อบท: 'บทที่ N' บรรทัดแรก ชื่อบทบรรทัดที่สอง กลางหน้า 20 pt ตัวหนา เริ่มที่ 5.08 ซม. จากขอบบน
    ใช้ line break ในย่อหน้าเดียว สารบัญ (ไม่มีสวิตช์ \\x) จะแสดงเป็น 'บทที่ N ชื่อบท' บรรทัดเดียว"""
    new_section("body", start)
    h = doc.add_paragraph(style="Heading 1")
    h.paragraph_format.space_before = Pt(36)          # 3.81 ซม. + 36 pt (1.27 ซม.) = 5.08 ซม.
    r = run(h, line1)
    if line2:
        r.add_break(); run(h, line2)
    return h


def chapter(md, start=None):
    lines = md.splitlines(); i = 0; note = None
    while i < len(lines):
        ln = lines[i].rstrip()
        if ln.startswith("<!--"):
            while "-->" not in lines[i]: i += 1
            i += 1; continue
        if "<p align=\"center\">" in ln and ("บทที่" in ln or "ภาคผนวก" in ln):
            parts = re.findall(r"<b>(.*?)</b>", ln)
            chapter_heading(parts[0], parts[1] if len(parts) > 1 else None, start)
            start = None; i += 1
            continue
        if ln.startswith("```"):
            i += 1
            while not lines[i].startswith("```"): i += 1
            para("[แทรกภาพ]", indent=False).runs[0].italic = True
            i += 1; continue
        if ln.startswith("!["):
            m = re.match(r"!\[[^\]]*\]\(([^)]+)\)", ln); picture(HERE / m[1]); i += 1; continue
        if ln.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                if not all(re.fullmatch(r":?-+:?", c) for c in cells): rows.append(cells)
                i += 1
            table(rows)
            if note: para("หมายเหตุ: " + note, indent=False); note = None
            continue
        if ln.startswith("## "):
            inline(doc.add_paragraph(style="Heading 2"), ln[3:]); i += 1; continue
        if ln.strip() in ("", "---") or ln.startswith("<"): i += 1; continue
        if ln.startswith("- "):
            p = doc.add_paragraph(); p.alignment = JUSTIFY
            p.paragraph_format.left_indent = Cm(1.5); p.paragraph_format.first_line_indent = Cm(-0.5)
            inline(p, "•  " + ln[2:]); i += 1; continue
        if re.match(r"^\*\*(ตารางที่|ภาพที่) [\dก-ฮ]+-\d+", ln):
            tail = caption(ln)
            if tail:
                if ln.startswith("**ตาราง"): note = tail
                else: para("หมายเหตุ: " + tail, indent=False)
            i += 1; continue
        plain = ln.replace("**", "")
        para(ln, indent=not re.match(r"^(\d+\.\d|\[\d+\]|\d+\.\s|\(\d+\)|ก\)|[ก-ฮ]\.\s)", plain)); i += 1


CHAPTERS = ("chapter1.md", "chapter2.md", "chapter3.md", "chapter4.md", "chapter5.md")
for k, f in enumerate(CHAPTERS):
    md = (HERE / f).read_text(encoding="utf-8")
    chapter(md.split("## เอกสารอ้างอิง")[0], start=1 if k == 0 else None)

# ================= เอกสารอ้างอิง (รวมจากบท 1–2 เรียงตามเลข) =================
chapter_heading("เอกสารอ้างอิง")
doc.add_paragraph()
refs = {}
for f in CHAPTERS:
    md = (HERE / f).read_text(encoding="utf-8")
    if "## เอกสารอ้างอิง" not in md: continue
    for ln in md.split("## เอกสารอ้างอิง")[1].splitlines():
        m = re.match(r"\[(\d+)\] ", ln)
        if m:
            n = int(m[1])
            if n in refs and refs[n] != ln: raise SystemExit(f"เลขอ้างอิง [{n}] ซ้ำแต่ข้อความต่างกัน")
            refs[n] = ln
missing = [n for n in range(1, max(refs) + 1) if n not in refs]
if missing: raise SystemExit(f"เลขอ้างอิงขาด: {missing}")
for n in sorted(refs):
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.left_indent = Cm(1.5); p.paragraph_format.first_line_indent = Cm(-1.5)
    inline(p, refs[n])

# ================= ภาคผนวก =================
app = HERE / "appendix.md"
if app.exists():
    chapter_heading("ภาคผนวก")
    for part in re.split(r"(?=<p align=\"center\"><b>ภาคผนวก )", app.read_text(encoding="utf-8")):
        if part.strip().startswith("<p align"): chapter(part)

out = HERE / "thesis-ch1-5.docx"; doc.save(out); print("saved", out)
