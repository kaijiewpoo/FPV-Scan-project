"""วาดภาพประกอบเล่มเป็น PNG 300 dpi ด้วยฟอนต์ AngsanaUPC ของ Windows (ไม่ต้องติดตั้งไลบรารีเพิ่มนอกจาก pymupdf)
ใช้: python tools/make_figures.py   -> docs/thesis/figures/fig3-2.png, fig3-3.png, fig3-5.png

ข้อมูลในภาพมาจากไฟล์จริงของโครงงาน:
  ภาพที่ 3-2 แผนภาพบล็อก      <- docs/thesis/chapter3.md (mermaid เดิม)
  ภาพที่ 3-3 การต่อวงจร       <- firmware/phase1/include/config.h (ขา) และ hardware/BOM-phase1.md (ค่าอุปกรณ์)
  ภาพที่ 3-5 ขั้นตอนเฟิร์มแวร์   <- docs/thesis/chapter3.md (mermaid เดิม) และ config.h (ค่าพารามิเตอร์)
ตรวจกับ config.h อัตโนมัติ: ถ้าขาหรือพารามิเตอร์ใน config.h เปลี่ยน สคริปต์จะหยุดและแจ้ง"""
import re, struct, pathlib, tempfile, sys
import pymupdf

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "thesis" / "figures"
TTC = pathlib.Path("C:/Windows/Fonts/angsana.ttc")
FACE_REGULAR, FACE_BOLD = 4, 5        # ลำดับในไฟล์ angsana.ttc: 4 = AngsanaUPC, 5 = AngsanaUPC Bold


# ---------- ตรวจค่าจาก config.h ให้ภาพตรงกับเฟิร์มแวร์ ----------
cfg = (ROOT / "firmware/phase1/include/config.h").read_text(encoding="utf-8")
def c(name):
    m = re.search(rf"constexpr\s+int\s+{name}\s*=\s*(\d+)", cfg)
    if not m: sys.exit(f"ไม่พบ {name} ใน config.h")
    return int(m[1])
PIN = {k: c(k) for k in ("PIN_RX_DATA", "PIN_RX_SS", "PIN_RX_CLK", "PIN_RSSI", "PIN_BUZZER",
                          "PIN_LED", "PIN_MUTE", "PIN_SDA", "PIN_SCL")}
SETTLE, CH, ON_S, OFF_S = c("SETTLE_MS"), c("CHANNELS"), c("ON_SWEEPS"), c("OFF_SWEEPS")


# ---------- แยกฟอนต์จาก .ttc (ไฟล์ฟอนต์ระบบ ไม่เก็บลง repo) ----------
def extract_face(index):
    data = TTC.read_bytes()
    n = struct.unpack(">I", data[8:12])[0]
    off = struct.unpack(f">{n}I", data[12:12 + 4 * n])[index]
    nt = struct.unpack(">H", data[off + 4:off + 6])[0]
    recs = [struct.unpack(">4sIII", data[off + 12 + 16 * i:off + 28 + 16 * i]) for i in range(nt)]
    head, body, pos, table = bytearray(data[off:off + 12]), bytearray(), 12 + 16 * nt, []
    for tag, cs, o, l in recs:
        table.append(struct.pack(">4sIII", tag, cs, pos + len(body), l))
        body += data[o:o + l] + b"\0" * ((-l) % 4)
    return bytes(head + b"".join(table) + body)

tmp = pathlib.Path(tempfile.mkdtemp())
(tmp / "r.ttf").write_bytes(extract_face(FACE_REGULAR))
(tmp / "b.ttf").write_bytes(extract_face(FACE_BOLD))
ARCH = pymupdf.Archive(str(tmp))
CSS = ("@font-face{font-family:A;src:url(r.ttf);} @font-face{font-family:A;src:url(b.ttf);font-weight:bold;}"
       "*{font-family:A;text-align:center;line-height:1.0;}")

BLACK, GREY, WHITE = (0, 0, 0), (0.93, 0.93, 0.93), (1, 1, 1)


def text(pg, rect, s, size=16, bold=False, align="center"):
    """ใส่ข้อความไทยกึ่งกลางกล่อง (HarfBuzz จัดสระ/วรรณยุกต์) ลดขนาดเองถ้าไม่พอดี"""
    r = pymupdf.Rect(rect)
    html = f'<div style="font-size:{size}px;text-align:{align};{"font-weight:bold;" if bold else ""}">{s}</div>'
    # วัดความสูงจริงก่อนเพื่อจัดกึ่งกลางแนวตั้ง
    probe = pymupdf.open(); pp = probe.new_page(width=r.width, height=2000)
    spare, scale = pp.insert_htmlbox(pymupdf.Rect(0, 0, r.width, 2000), html, css=CSS, archive=ARCH)
    h = 2000 - spare if scale == 1 else r.height
    y0 = r.y0 + max(0, (r.height - h) / 2)
    pg.insert_htmlbox(pymupdf.Rect(r.x0, y0, r.x1, r.y1), html, css=CSS, archive=ARCH, scale_low=0.5)


def box(pg, rect, label, size=16, bold=False, fill=WHITE, shape="rect"):
    r = pymupdf.Rect(rect)
    if shape == "diamond":
        pts = [(r.x0 + r.width / 2, r.y0), (r.x1, r.y0 + r.height / 2),
               (r.x0 + r.width / 2, r.y1), (r.x0, r.y0 + r.height / 2), (r.x0 + r.width / 2, r.y0)]
        pg.draw_polyline(pts, color=BLACK, fill=fill, width=1)
        text(pg, (r.x0 + r.width * 0.18, r.y0 + 4, r.x1 - r.width * 0.18, r.y1 - 4), label, size, bold)
    elif shape == "round":
        pg.draw_rect(r, color=BLACK, fill=fill, width=1, radius=0.5)
        text(pg, (r.x0 + 6, r.y0 + 2, r.x1 - 6, r.y1 - 2), label, size, bold)
    else:
        pg.draw_rect(r, color=BLACK, fill=fill, width=1)
        text(pg, (r.x0 + 4, r.y0 + 2, r.x1 - 4, r.y1 - 2), label, size, bold)
    return r


def arrow(pg, pts, label=None, lpos=None, size=14, head=True):
    pts = [pymupdf.Point(p) for p in pts]
    pg.draw_polyline(pts, color=BLACK, width=1)
    if head:
        a, b = pts[-2], pts[-1]; v = (b - a); L = abs(v) or 1; u = v / L; n = pymupdf.Point(-u.y, u.x)
        p1, p2 = b - u * 7 + n * 3.5, b - u * 7 - n * 3.5
        pg.draw_polyline([p1, b, p2, p1], color=BLACK, fill=BLACK, width=1)
    if label:
        x, y = lpos
        text(pg, (x - 70, y - 10, x + 70, y + 12), label, size)


def save(pg, doc, name):
    OUT.mkdir(parents=True, exist_ok=True)
    pg.get_pixmap(dpi=300).save(OUT / name)
    doc.close(); print("saved", OUT / name)


# ---------- ภาพที่ 3-2 แผนภาพบล็อก ----------
def fig_block():
    doc = pymupdf.open(); W, H = 420, 210; pg = doc.new_page(width=W, height=H)
    ant = box(pg, (10, 30, 100, 70), "เสาอากาศ 5.8 GHz")
    rx = box(pg, (140, 30, 230, 70), "<b>RX5808</b><br>โมดูลรับ", fill=GREY)
    esp = box(pg, (140, 120, 230, 175), "<b>ESP32</b><br>ควบคุมและประมวลผล", fill=GREY)
    oled = box(pg, (300, 10, 410, 45), "จอ OLED")
    buz = box(pg, (300, 60, 410, 95), "บัซเซอร์")
    led = box(pg, (300, 110, 410, 145), "ไฟ LED")
    btn = box(pg, (10, 130, 100, 165), "ปุ่มปิดเสียง")
    arrow(pg, [(ant.x1, 50), (rx.x0, 50)])
    arrow(pg, [(165, esp.y0), (165, rx.y1)], "SPI เลือกช่อง", (120, 95))
    arrow(pg, [(205, rx.y1), (205, esp.y0)], "RSSI", (226, 95))
    for t in (oled, buz, led):
        yy = (t.y0 + t.y1) / 2
        arrow(pg, [(esp.x1, 150), (265, 150), (265, yy), (t.x0, yy)])
    arrow(pg, [(btn.x1, 147), (esp.x0, 147)])
    save(pg, doc, "fig3-2.png")


# ---------- ภาพที่ 3-3 การต่อวงจร ----------
def fig_wiring():
    doc = pymupdf.open(); W, H = 460, 330; pg = doc.new_page(width=W, height=H)
    esp = pymupdf.Rect(170, 20, 290, 310)
    pg.draw_rect(esp, color=BLACK, fill=GREY, width=1.2)
    text(pg, (esp.x0, esp.y0 + 4, esp.x1, esp.y0 + 40), "<b>ESP32-WROOM-32<br>DevKitC</b>", 15)
    left = [("PIN_RX_DATA", "DATA (CH1)"), ("PIN_RX_SS", "SS (CH2)"), ("PIN_RX_CLK", "CLK (CH3)"), ("PIN_RSSI", "RSSI")]
    rx = box(pg, (15, 40, 105, 180), "", fill=WHITE)
    text(pg, (rx.x0, rx.y0 + 2, rx.x1, rx.y0 + 22), "<b>RX5808</b> (SPI)", 15)
    for i, (k, nm) in enumerate(left):
        y = 75 + i * 25
        text(pg, (rx.x0 + 2, y - 9, rx.x1 - 2, y + 9), nm, 13)
        pg.draw_line((rx.x1, y), (esp.x0, y), color=BLACK, width=1)
        text(pg, (esp.x0 + 3, y - 9, esp.x0 + 60, y + 9), f"GPIO {PIN[k]}", 13, align="left")
    text(pg, (rx.x0 + 2, 160, rx.x1 - 2, 178), "VCC / GND [ตรวจ]", 12)
    text(pg, (10, 185, 160, 230), "แรงดันไฟเลี้ยง RX5808 ใช้ตามเอกสารข้อมูล<br>ของรุ่นที่ได้จริง (ผู้ขายระบุไม่ตรงกัน)", 12)
    # ปุ่ม
    y = 270
    pg.draw_line((esp.x0, y), (110, y), color=BLACK, width=1)
    text(pg, (esp.x0 + 3, y - 9, esp.x0 + 60, y + 9), f"GPIO {PIN['PIN_MUTE']}", 13, align="left")
    pg.draw_line((110, y), (110, y - 10), color=BLACK); pg.draw_line((80, y - 10), (110, y - 10), color=BLACK)
    pg.draw_line((80, y), (80, y - 10), color=BLACK)
    pg.draw_line((80, y), (40, y), color=BLACK); pg.draw_line((40, y), (40, y + 15), color=BLACK)
    pg.draw_line((32, y + 15), (48, y + 15), color=BLACK, width=1.2)
    text(pg, (55, y + 2, 140, y + 22), "ปุ่มปิดเสียง (ลง GND)", 12)
    text(pg, (20, y + 16, 60, y + 32), "GND", 12)
    # ด้านขวา: OLED, LED, buzzer
    oled = box(pg, (360, 30, 450, 95), "", fill=WHITE)
    text(pg, (oled.x0, oled.y0 + 2, oled.x1, oled.y0 + 22), "<b>OLED SSD1306</b>", 14)
    text(pg, (oled.x0, oled.y0 + 20, oled.x1, oled.y0 + 36), "I2C ที่อยู่ 0x3C", 12)
    for i, (k, nm) in enumerate((("PIN_SDA", "SDA"), ("PIN_SCL", "SCL"))):
        y = 70 + i * 18
        pg.draw_line((esp.x1, y), (oled.x0, y), color=BLACK)
        text(pg, (esp.x1 - 62, y - 9, esp.x1 - 3, y + 9), f"GPIO {PIN[k]}", 13, align="right")
        text(pg, (oled.x0 + 3, y - 9, oled.x0 + 40, y + 9), nm, 12, align="left")
    # LED
    y = 130
    pg.draw_line((esp.x1, y), (310, y), color=BLACK)
    text(pg, (esp.x1 - 62, y - 9, esp.x1 - 3, y + 9), f"GPIO {PIN['PIN_LED']}", 13, align="right")
    pg.draw_rect((310, y - 5, 340, y + 5), color=BLACK, width=1)
    text(pg, (300, y - 24, 350, y - 6), "330 Ω", 12)
    pg.draw_line((340, y), (370, y), color=BLACK)
    pg.draw_polyline([(370, y - 7), (370, y + 7), (384, y), (370, y - 7)], color=BLACK, fill=WHITE, width=1)
    pg.draw_line((384, y - 7), (384, y + 7), color=BLACK)
    pg.draw_line((384, y), (420, y), color=BLACK); pg.draw_line((420, y), (420, y + 12), color=BLACK)
    pg.draw_line((412, y + 12), (428, y + 12), color=BLACK, width=1.2)
    text(pg, (360, y - 26, 400, y - 8), "LED", 12); text(pg, (428, y + 4, 458, y + 20), "GND", 12)
    # บัซเซอร์ผ่าน NPN
    y = 245
    pg.draw_line((esp.x1, y), (310, y), color=BLACK)
    text(pg, (esp.x1 - 62, y - 9, esp.x1 - 3, y + 9), f"GPIO {PIN['PIN_BUZZER']}", 13, align="right")
    pg.draw_rect((310, y - 5, 340, y + 5), color=BLACK, width=1)
    text(pg, (300, y - 24, 350, y - 6), "1 kΩ", 12)
    pg.draw_line((340, y), (365, y), color=BLACK)
    pg.draw_circle((377, y), 13, color=BLACK, width=1)
    pg.draw_line((370, y - 8), (370, y + 8), color=BLACK, width=1.4)
    pg.draw_line((365, y), (370, y), color=BLACK)
    pg.draw_line((370, y - 3), (382, y - 11), color=BLACK); pg.draw_line((370, y + 3), (382, y + 11), color=BLACK)
    text(pg, (330, y + 12, 400, y + 30), "NPN (2N2222)", 12)
    pg.draw_line((382, y + 11), (382, y + 45), color=BLACK)
    pg.draw_line((374, y + 45), (390, y + 45), color=BLACK, width=1.2)
    text(pg, (385, y + 36, 430, y + 52), "GND", 12)
    pg.draw_line((382, y - 11), (382, y - 30), color=BLACK)
    bz = box(pg, (395, y - 45, 450, y - 15), "บัซเซอร์", 13)
    pg.draw_line((382, y - 30), (bz.x0, y - 30), color=BLACK)
    text(pg, (380, y - 66, 458, y - 50), "+V ตามรุ่น [ตรวจ]", 12)
    pg.draw_line((422, bz.y0), (422, y - 48), color=BLACK)
    text(pg, (10, 300, 165, 322), "ต่อ GND ร่วมกันทุกอุปกรณ์", 13, bold=True, align="left")
    save(pg, doc, "fig3-3.png")


# ---------- ภาพที่ 3-5 ขั้นตอนเฟิร์มแวร์ ----------
def fig_flow():
    doc = pymupdf.open(); W, H = 430, 570; pg = doc.new_page(width=W, height=H)
    cx = 150; bw = 190
    def at(y, h=30, w=bw, x=cx): return (x - w / 2, y, x + w / 2, y + h)
    s = box(pg, at(10, 28, 130), "เริ่มรอบสแกน", shape="round")
    t = box(pg, at(60), "จูน RX5808 ไปช่องถัดไปผ่าน SPI")
    w = box(pg, at(110), f"รอให้สัญญาณนิ่ง {SETTLE} ms")
    r = box(pg, at(160), "อ่านค่า RSSI จาก ADC")
    n = box(pg, at(208, 50, 150), f"ครบ {CH} ช่อง?", shape="diamond")
    f = box(pg, at(280), "หามัธยฐานเป็นระดับพื้น")
    d = box(pg, at(330, 56, 190), "มีช่องสูงกว่าพื้นเกิน ON?", shape="diamond")
    cnt = box(pg, (20, 410, 140, 440), "นับรอบที่เกินเกณฑ์")
    q = box(pg, (180, 410, 320, 440), "นับรอบที่ต่ำกว่า OFF")
    a = box(pg, (20, 455, 140, 505), f"เกิน ≥ {ON_S} รอบติด?", 15, shape="diamond")
    z = box(pg, (180, 455, 320, 505), f"ต่ำกว่า ≥ {OFF_S} รอบติด?", 15, shape="diamond")
    x = box(pg, (22, 520, 138, 548), "แจ้งเตือนช่องที่แรงสุด", 15)
    yv = box(pg, (180, 520, 320, 548), "ยกเลิกการแจ้งเตือน", 15)
    for top, bot in ((s, t), (t, w), (w, r), (r, n), (f, d)):
        arrow(pg, [(cx, top.y1), (cx, bot.y0)])
    my = (n.y0 + n.y1) / 2
    arrow(pg, [(cx, n.y1), (cx, f.y0)], "ครบ", (cx + 18, n.y1 + 10))
    arrow(pg, [(n.x0, my), (30, my), (30, 75), (t.x0, 75)], "ไม่ครบ", (52, my - 12))
    dm = (d.y0 + d.y1) / 2
    arrow(pg, [(cx, d.y1), (cx, 398), (80, 398), (80, cnt.y0)], "ใช่", (cx + 14, d.y1 + 6))
    arrow(pg, [(d.x1, dm), (250, dm), (250, q.y0)], "ไม่ใช่", (268, dm - 12))
    arrow(pg, [(80, cnt.y1), (80, a.y0)]); arrow(pg, [(250, q.y1), (250, z.y0)])
    arrow(pg, [(80, a.y1), (80, x.y0)], "ใช่", (92, 512))
    arrow(pg, [(250, z.y1), (250, yv.y0)], "ใช่", (262, 512))
    RX, BY = 400, 562                       # เส้นกลับไปเริ่มรอบ: ล่างสุดแล้วขึ้นด้านขวา
    am, zm = (a.y0 + a.y1) / 2, (z.y0 + z.y1) / 2
    pg.draw_polyline([(a.x0, am), (8, am), (8, BY)], color=BLACK, width=1)
    text(pg, (0, am - 20, 30, am - 4), "ไม่", 14)
    pg.draw_line((80, x.y1), (80, BY), color=BLACK); pg.draw_line((250, yv.y1), (250, BY), color=BLACK)
    pg.draw_polyline([(z.x1, zm), (RX, zm)], color=BLACK, width=1)
    text(pg, (330, zm - 20, 370, zm - 4), "ไม่", 14)
    arrow(pg, [(8, BY), (RX, BY), (RX, 24), (s.x1, 24)])
    text(pg, (RX - 62, 250, RX - 4, 300), "กลับไป<br>เริ่มรอบ<br>ถัดไป", 14)
    save(pg, doc, "fig3-5.png")


# ---------- ภาพที่ 3-1 แผนภูมิขั้นตอนการทำปริญญานิพนธ์ (จาก proposal-form-1-2.md ข้อ 10) ----------
def fig_steps():
    doc = pymupdf.open(); W, H = 330, 545; pg = doc.new_page(width=W, height=H)
    cx, bw, bh, gap = 150, 220, 30, 16
    steps = ["ศึกษาทฤษฎี", "ออกแบบระบบและเลือกอุปกรณ์", "เขียนเฟิร์มแวร์ และจำลองบน Wokwi",
             "สั่งอุปกรณ์ และประกอบวงจรจริง", "ตรวจ SPI กับ RX5808 อ่าน RSSI จริง",
             "ปรับเกณฑ์ตรวจจับ", "ทดสอบตามตัวชี้วัด"]
    y, rects = 10, []
    for i, sname in enumerate(steps):
        rects.append(box(pg, (cx - bw / 2, y, cx + bw / 2, y + bh), sname,
                         shape="round" if i == 0 else "rect"))
        y += bh + gap
    dec = box(pg, (cx - 70, y, cx + 70, y + 50), "ผ่านเกณฑ์?", shape="diamond"); y += 50 + gap + 6
    rest = ["เสาอากาศ กล่อง ขยายย่าน", "วิเคราะห์ผล สรุป", "จัดทำรูปเล่ม สอบป้องกัน"]
    for i, sname in enumerate(rest):
        rects.append(box(pg, (cx - bw / 2, y, cx + bw / 2, y + bh), sname,
                         shape="round" if i == len(rest) - 1 else "rect"))
        y += bh + gap
    chain = rects[:7] + [dec] + rects[7:]
    for a_, b_ in zip(chain, chain[1:]):
        arrow(pg, [(cx, a_.y1), (cx, b_.y0)])
    text(pg, (cx + 6, dec.y1, cx + 60, dec.y1 + 16), "ผ่าน", 14)
    tune = rects[5]; my = (dec.y0 + dec.y1) / 2; XR = 300
    arrow(pg, [(dec.x1, my), (XR, my), (XR, (tune.y0 + tune.y1) / 2), (tune.x1, (tune.y0 + tune.y1) / 2)])
    text(pg, (dec.x1, my - 20, XR - 4, my - 2), "ไม่ผ่าน", 14)
    save(pg, doc, "fig3-1.png")


fig_steps(); fig_block(); fig_wiring(); fig_flow()
