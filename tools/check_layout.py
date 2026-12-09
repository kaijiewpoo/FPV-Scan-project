"""ตรวจ PDF ของเล่ม (ส่งออกจาก Word) เทียบกับรูปแบบ วท.อ. มจพ.
ใช้: python tools/check_layout.py docs/thesis/thesis-ch1-5.pdf

ตรวจ: ฟอนต์ (ต้องเป็น Angsana เท่านั้น), ขนาดตัวอักษร, ขอบกระดาษ, เลขหน้า (ส่วนนำ ก ข ค… กลางล่าง,
เนื้อหาอารบิกขวาบนต่อเนื่อง ไม่มีเลขหน้าแรกของบท), ตำแหน่งชื่อบท (5.08 ซม.)
พิมพ์ "OK" หรือรายการปัญหา และคืนค่า exit code 1 ถ้ามีปัญหา"""
import sys, re, collections
import pymupdf

CM = 72 / 2.54
TOL = 0.15 * CM                       # ยอมคลาดเคลื่อน 1.5 มม.
THAI_LETTERS = "กขคงจฉชซฌญฎฏฐฑฒณดตถทธนบปผฝพฟภมยรลวศษสหฬอฮ"

sys.stdout.reconfigure(encoding="utf-8")     # คอนโซล Windows ภาษาไทย (cp874) พิมพ์ → ≥ ไม่ได้
doc = pymupdf.open(sys.argv[1])
problems, notes, fonts, sizes = [], [], collections.Counter(), collections.Counter()
SYMBOLS = set("→←−≈≥≤×÷±°Ω■•✓")   # ไม่มีในฟอนต์ Angsana Word จึงใช้ฟอนต์อื่นแทน: รายงานเป็นข้อสังเกต


def spans(pg):
    for b in pg.get_text("dict")["blocks"]:
        for l in b.get("lines", []):
            for s in l["spans"]:
                if s["text"].strip(): yield s


arabic_expected, chapter_pages = None, []
for i, pg in enumerate(doc):
    W, H = pg.rect.width, pg.rect.height
    ss = list(spans(pg))
    for s in ss:
        fonts[s["font"]] += len(s["text"]); sizes[round(s["size"], 1)] += len(s["text"])
        if not s["font"].lower().startswith("angsana"):
            if set(s["text"].strip()) <= SYMBOLS:
                notes.append(f"หน้า {i+1}: สัญลักษณ์ '{s['text'].strip()}' ใช้ฟอนต์ {s['font']}"); continue
            problems.append(f"หน้า {i+1}: ฟอนต์ {s['font']} ในข้อความ '{s['text'][:20]}'")
    # แยกเลขหน้า: ข้อความสั้นในแถบหัว/ท้ายกระดาษ
    head = [s for s in ss if s["bbox"][3] < 3.81 * CM - 0.3 * CM]
    foot = [s for s in ss if s["bbox"][1] > H - 2.54 * CM]
    body = [s for s in ss if s not in head and s not in foot]
    for s in body:
        x0, y0, x1, y1 = s["bbox"]
        if x0 < 3.81 * CM - TOL or x1 > W - 2.54 * CM + TOL:
            problems.append(f"หน้า {i+1}: ข้อความล้นขอบซ้าย/ขวา '{s['text'][:20]}' x={x0/CM:.2f}-{x1/CM:.2f} ซม.")
    # บรรทัดที่ตัวอักษรถูกยืดห่าง (Thai Distributed เมื่อหาจุดตัดคำไม่ได้): มีช่วงอักษรไทยตัวเดียวหลายช่วงในบรรทัด
    #   PDF จาก Word แยกตัวอักษรที่ยืดเป็นชิ้นละตัว จึงนับชิ้นข้อความไทยตัวเดียวที่อยู่ระดับเดียวกัน (y ใกล้กัน)
    #   (หัวตารางที่เป็นอักษรเดียว เช่น A B E F R อยู่ห่างกันมาก จึงนับเฉพาะคู่ที่ห่างกันไม่เกิน 1.2 ซม.)
    rows = collections.defaultdict(list)
    for b in pg.get_text("dict")["blocks"]:
        for l in b.get("lines", []):
            for s in l["spans"]:
                t = s["text"].strip()
                if len(t) == 1 and t.isalpha(): rows[round(s["bbox"][3] / 3)].append(s["bbox"][0])
    for y, xs in rows.items():
        xs.sort(); n = sum(1 for a, b in zip(xs, xs[1:]) if b - a < 1.2 * CM)
        if n >= 3: problems.append(f"หน้า {i+1}: บรรทัดตัวอักษรยืดห่างที่ {y*3/CM:.1f} ซม. จากขอบบน ({n} ตัวแยก)")
    num_head = "".join(s["text"].strip() for s in head)
    num_foot = "".join(s["text"].strip() for s in foot)
    if num_head.isdigit():
        n = int(num_head); x1 = max(s["bbox"][2] for s in head)
        if abs((W - x1) - 2.54 * CM) > 0.3 * CM:
            problems.append(f"หน้า {i+1}: เลขหน้าไม่ชิดขอบขวา 2.54 ซม. (ห่าง {(W-x1)/CM:.2f})")
        if arabic_expected is not None and n != arabic_expected:
            problems.append(f"หน้า {i+1}: เลขหน้า {n} ควรเป็น {arabic_expected}")
        arabic_expected = n + 1
    elif not num_foot:
        # หน้าแรกของบท: ไม่มีเลขหน้า ตรวจตำแหน่งชื่อบท (บทที่ 1 เริ่มเลข 1)
        top = min((s for s in body), key=lambda s: s["bbox"][1], default=None)
        if arabic_expected is None and top is not None and top["text"].strip().startswith("บทที่") \
                and round(top["size"]) == 20:
            arabic_expected = 1
        if arabic_expected is None: continue
        if top is not None and round(top["size"]) == 20:
            chapter_pages.append((i + 1, top["text"].strip(), arabic_expected))
            # ตำแหน่งเส้นฐานบรรทัดแรก ~ ขอบ 5.08 ซม. + ความสูงบรรทัด
            if not (4.6 * CM < top["bbox"][1] < 6.2 * CM):
                problems.append(f"หน้า {i+1}: ชื่อบทเริ่มที่ {top['bbox'][1]/CM:.2f} ซม. จากขอบบน (ควรใกล้ 5.08)")
        arabic_expected += 1
    if num_foot and arabic_expected is None:
        if len(num_foot) != 1 or num_foot not in THAI_LETTERS:
            problems.append(f"หน้า {i+1}: เลขหน้าส่วนนำ '{num_foot}' ไม่ใช่ตัวอักษรไทยตัวเดียว")
        cx = sum((s["bbox"][0] + s["bbox"][2]) / 2 for s in foot) / len(foot)
        if abs(cx - (3.81 * CM + (W - 2.54 * CM)) / 2) > 0.3 * CM:      # กลางพื้นที่พิมพ์
            problems.append(f"หน้า {i+1}: เลขหน้าส่วนนำไม่อยู่กลาง")
    if num_head and not num_head.isdigit():
        problems.append(f"หน้า {i+1}: ข้อความในแถบหัวกระดาษ '{num_head[:30]}'")

print(f"จำนวนหน้า {len(doc)}")
print("ฟอนต์:", dict(fonts.most_common()))
print("ขนาด (pt):", dict(sizes.most_common()))
print("หน้าแรกของบท (หน้า PDF, ชื่อ, เลขหน้า):")
for c in chapter_pages: print("  ", c)
if notes:
    print(f"\nข้อสังเกต {len(notes)} รายการ (สัญลักษณ์ที่ฟอนต์ Angsana ไม่มี):"); [print(" -", n) for n in notes[:15]]
if problems:
    print(f"\nพบ {len(problems)} ปัญหา:"); [print(" -", p) for p in problems[:60]]
    sys.exit(1)
print("OK")
