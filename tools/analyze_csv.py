#!/usr/bin/env python3
"""วิเคราะห์ไฟล์ CSV จากพอร์ตอนุกรมของ FPV-SCAN แล้วสรุปเป็นตาราง Markdown สำหรับบทที่ 4

รูปแบบแถว (ไม่มีหัวตาราง) ตามเฟิร์มแวร์เฟส 1:
    millis, noise_floor, detected_MHz (0 = ไม่มีการแจ้งเตือน), rssi ช่อง A1..A8, B1..B8, E1..E8, F1..F8, R1..R8
detected_MHz ไม่ใช่ 0 หมายถึง "แจ้งเตือนอยู่" (ผ่านตัวกรอง 2 รอบแล้ว) และเป็นช่องที่แรงที่สุด

ตัวอย่าง:
    python tools/analyze_csv.py baseline.csv --no-tx
    python tools/analyze_csv.py run.csv --trials trials.csv --expect-mhz 5800

trials.csv (มีหัวตาราง):  distance_m,tx_on_ms,tx_off_ms
    tx_on_ms / tx_off_ms คือเวลาตามนาฬิกา millis ของเครื่อง ตอนเปิด/ปิดเครื่องส่ง
    (จดค่า millis จากบรรทัดล่าสุดใน CSV ขณะกดเปิด/ปิด)

ข้อจำกัด: ความละเอียดเวลาเท่ากับหนึ่งรอบสแกน (~1.5 วินาที) เพราะบันทึกหนึ่งแถวต่อรอบ
ไม่ใช่ตัวตัดสินว่า "ผ่านเกณฑ์" ผู้ใช้ต้องเทียบกับเกณฑ์ที่ตกลงกับอาจารย์เอง
"""
import argparse, csv, statistics, sys
from collections import Counter

BANDS = "ABEFR"
CHANNELS = 40
NAMES = [f"{b}{i}" for b in BANDS for i in range(1, 9)]
# ต้องตรงกับ firmware/phase1/include/config.h (มีเทสต์ตรวจ)
FREQ_MHZ = [
    5865, 5845, 5825, 5805, 5785, 5765, 5745, 5725,
    5733, 5752, 5771, 5790, 5809, 5828, 5847, 5866,
    5705, 5685, 5665, 5645, 5885, 5905, 5925, 5945,
    5740, 5760, 5780, 5800, 5820, 5840, 5860, 5880,
    5658, 5695, 5732, 5769, 5806, 5843, 5880, 5917,
]


def parse(lines, headers=None):
    """คืนรายการแถวที่เป็น CSV ถูกต้อง (43 ช่องเป็นจำนวนเต็ม) ข้ามบรรทัดอื่น เช่น ข้อความบูต
    บรรทัดขึ้นต้นด้วย # คือหัวบันทึกจากเฟิร์มแวร์ (เวอร์ชันและค่าเกณฑ์) ไม่นับเป็นบรรทัดที่ข้าม
    ถ้าส่ง headers เป็น list จะเก็บบรรทัดเหล่านั้นไว้ให้"""
    rows, skipped = [], 0
    for line in lines:
        line = line.strip()
        if not line:
            continue
        if line.startswith("#"):
            if headers is not None:
                headers.append(line.lstrip("# ").strip())
            continue
        parts = line.split(",")
        if len(parts) != 3 + CHANNELS:
            skipped += 1
            continue
        try:
            v = [int(p) for p in parts]
        except ValueError:
            skipped += 1
            continue
        rows.append({"ms": v[0], "floor": v[1], "det": v[2], "rssi": v[3:]})
    return rows, skipped


def sweep_period_ms(rows):
    d = [b["ms"] - a["ms"] for a, b in zip(rows, rows[1:]) if b["ms"] > a["ms"]]
    return statistics.median(d) if d else None


def baseline(rows):
    floors = [r["floor"] for r in rows]
    per = []
    for i in range(CHANNELS):
        xs = [r["rssi"][i] for r in rows]
        per.append({
            "name": NAMES[i], "mhz": FREQ_MHZ[i],
            "mean": statistics.fmean(xs), "std": statistics.pstdev(xs),
            "min": min(xs), "max": max(xs),
        })
    return {
        "floor_median": statistics.median(floors), "floor_min": min(floors), "floor_max": max(floors),
        "channels": per,
    }


def events(rows):
    """ช่วงที่แจ้งเตือนต่อเนื่อง: start_ms (แถวแรกที่ det != 0) ถึง end_ms (แถวแรกที่ det == 0)"""
    out, cur = [], None
    for r in rows:
        if r["det"] != 0 and cur is None:
            cur = {"start_ms": r["ms"], "mhz": [], "peak_delta": 0}
        if cur is not None:
            if r["det"] != 0:
                cur["mhz"].append(r["det"])
                idx = [i for i, f in enumerate(FREQ_MHZ) if f == r["det"]]
                if idx:
                    cur["peak_delta"] = max(cur["peak_delta"], max(r["rssi"][i] for i in idx) - r["floor"])
            else:
                cur["end_ms"] = r["ms"]
                out.append(cur)
                cur = None
    if cur is not None:
        cur["end_ms"] = rows[-1]["ms"]
        cur["open"] = True
        out.append(cur)
    for e in out:
        e["main_mhz"] = Counter(e["mhz"]).most_common(1)[0][0]
    return out


def read_trials(path):
    with open(path, newline="", encoding="utf-8") as f:
        return [{"distance": float(r["distance_m"]), "on": int(r["tx_on_ms"]), "off": int(r["tx_off_ms"])}
                for r in csv.DictReader(f)]


def evaluate_trials(evs, trials, expect_mhz=None, tol=25):
    res = []
    for t in trials:
        hit = None
        for e in evs:
            if t["on"] <= e["start_ms"] <= t["off"] and (expect_mhz is None or abs(e["main_mhz"] - expect_mhz) <= tol):
                hit = e
                break
        res.append({**t, "detected": hit is not None,
                    "response_s": (hit["start_ms"] - t["on"]) / 1000 if hit else None,
                    "mhz": hit["main_mhz"] if hit else None})
    return res


def md_table(head, rows):
    out = ["| " + " | ".join(head) + " |", "|" + "|".join("---" for _ in head) + "|"]
    out += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    return "\n".join(out)


def report(rows, skipped, evs, no_tx, trial_res, top, headers=()):
    L = []
    dur = (rows[-1]["ms"] - rows[0]["ms"]) / 1000 if len(rows) > 1 else 0
    per = sweep_period_ms(rows)
    L.append(f"# รายงานวิเคราะห์ CSV\n\n- จำนวนรอบสแกน: {len(rows)} (ข้ามบรรทัดที่อ่านไม่ได้ {skipped})")
    fw = [h for h in headers if h.startswith(("FPV-SCAN", "ON_MARGIN"))]
    if fw:
        L.append("- เงื่อนไขจากเฟิร์มแวร์: " + " · ".join(dict.fromkeys(fw)))
        if sum(h.startswith("FPV-SCAN") for h in fw) > 1:
            L.append("- **คำเตือน: พบหัวบันทึกมากกว่า 1 ครั้ง เครื่องอาจรีเซ็ตหรือเปลี่ยนเฟิร์มแวร์ระหว่างบันทึก ค่า millis จะเริ่มนับใหม่**")
    else:
        L.append("- ไม่พบหัวบันทึกเวอร์ชันเฟิร์มแวร์ (เฟิร์มแวร์ก่อน phase1-0.2 หรือเริ่มบันทึกหลังเปิดเครื่อง) ให้จดเวอร์ชันและค่าเกณฑ์เอง")
    L.append(f"- ระยะเวลาบันทึก: {dur:.1f} วินาที ({dur/3600:.3f} ชั่วโมง)")
    if per:
        L.append(f"- เวลาต่อรอบสแกน (มัธยฐาน): {per/1000:.3f} วินาที")
    b = baseline(rows)
    L.append(f"\n## ระดับ RSSI (ตารางที่ 4-2)\n\nระดับพื้น (มัธยฐานของ floor): {b['floor_median']} · ต่ำสุด {b['floor_min']} · สูงสุด {b['floor_max']}\n")
    noisy = sorted(b["channels"], key=lambda c: c["std"], reverse=True)[:top]
    L.append(f"ช่องที่แกว่งมากที่สุด {top} อันดับ (ส่วนเบี่ยงเบนมาตรฐานของ RSSI)\n")
    L.append(md_table(["ช่อง", "MHz", "เฉลี่ย", "SD", "ต่ำสุด", "สูงสุด"],
                      [[c["name"], c["mhz"], f"{c['mean']:.0f}", f"{c['std']:.1f}", c["min"], c["max"]] for c in noisy]))
    L.append(f"\n## การแจ้งเตือนที่พบ\n\nจำนวนช่วงที่แจ้งเตือน: {len(evs)}\n")
    if evs:
        L.append(md_table(["#", "เริ่ม (ms)", "นาน (s)", "ช่อง MHz", "ค่าสูงสุดเหนือพื้น"],
                          [[i + 1, e["start_ms"], f"{(e['end_ms']-e['start_ms'])/1000:.1f}", e["main_mhz"], e["peak_delta"]]
                           for i, e in enumerate(evs)]))
    if no_tx:
        hours = dur / 3600
        rate = f"{len(evs)/hours:.2f}" if hours > 0 else "คำนวณไม่ได้"
        L.append(f"\n## อัตราเตือนผิด (ตารางที่ 4-5) — โหมดไม่มีเครื่องส่ง\n\n"
                 f"แจ้งเตือน {len(evs)} ครั้ง ใน {hours:.3f} ชั่วโมง = **{rate} ครั้ง/ชั่วโมง**\n\n"
                 "ใช้ได้เมื่อไม่มีเครื่องส่งใกล้เครื่องตลอดการบันทึก (ควรบันทึกให้ยาวพอ ผลระยะสั้นไม่น่าเชื่อถือ)")
    if trial_res is not None:
        L.append("\n## ผลตามรอบทดสอบ (ตารางที่ 4-4, 4-6)\n")
        L.append(md_table(["ระยะ (ม.)", "ตรวจพบ", "ตอบสนอง (s)", "ช่อง MHz"],
                          [[r["distance"], "ใช่" if r["detected"] else "ไม่", "-" if r["response_s"] is None else f"{r['response_s']:.1f}",
                            r["mhz"] or "-"] for r in trial_res]))
        by = {}
        for r in trial_res:
            by.setdefault(r["distance"], []).append(r)
        L.append("\nอัตราตรวจพบตามระยะ\n")
        L.append(md_table(["ระยะ (ม.)", "ทดสอบ", "ตรวจพบ", "อัตรา (%)"],
                          [[d, len(v), sum(x["detected"] for x in v), f"{100*sum(x['detected'] for x in v)/len(v):.0f}"]
                           for d, v in sorted(by.items())]))
        rs = [r["response_s"] for r in trial_res if r["response_s"] is not None]
        if rs:
            L.append(f"\nเวลาตอบสนอง: เฉลี่ย {statistics.fmean(rs):.1f} s · สูงสุด {max(rs):.1f} s · ต่ำสุด {min(rs):.1f} s (n={len(rs)})")
        L.append("\nข้อควรระวัง: ความละเอียดเวลา ≈ หนึ่งรอบสแกน และ 'ตอบสนอง' รวมเวลารอตัวกรอง 2 รอบ")
    return "\n".join(L)


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")  # คอนโซล Windows ภาษาไทยใช้ cp874 พิมพ์สัญลักษณ์บางตัวไม่ได้
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("csv_file")
    ap.add_argument("--no-tx", action="store_true", help="ไฟล์นี้บันทึกตอนไม่มีเครื่องส่ง: คำนวณอัตราเตือนผิด")
    ap.add_argument("--trials", help="ไฟล์รอบทดสอบ distance_m,tx_on_ms,tx_off_ms")
    ap.add_argument("--expect-mhz", type=int, help="ความถี่ของ VTX ที่ใช้ทดสอบ (นับว่าตรวจพบเมื่อช่องที่เตือนอยู่ใกล้ค่านี้)")
    ap.add_argument("--tol", type=int, default=25, help="ความคลาดเคลื่อนช่อง MHz (ค่าเริ่มต้น 25 เพราะสัญญาณแรงล้นช่องข้างเคียง)")
    ap.add_argument("--top", type=int, default=5)
    a = ap.parse_args(argv)
    with open(a.csv_file, encoding="utf-8", errors="replace") as f:
        headers = []
        rows, skipped = parse(f, headers)
    if len(rows) < 2:
        sys.exit("อ่านแถวข้อมูลได้น้อยกว่า 2 แถว ตรวจรูปแบบไฟล์ (ต้องมี 43 ช่องต่อแถว)")
    evs = events(rows)
    tr = evaluate_trials(evs, read_trials(a.trials), a.expect_mhz, a.tol) if a.trials else None
    print(report(rows, skipped, evs, a.no_tx, tr, a.top, headers))


if __name__ == "__main__":
    main()
