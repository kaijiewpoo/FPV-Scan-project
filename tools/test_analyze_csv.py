"""เทสต์สำหรับ analyze_csv.py ด้วยข้อมูลสังเคราะห์ (ไม่ใช่ข้อมูลวัดจริง)  รัน: python -m unittest discover tools"""
import pathlib, re, sys, unittest
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import analyze_csv as A

F4 = A.NAMES.index("F4")  # 5800 MHz


def synth(n_sweeps, tx=None, period=1520, floor=500, start_ms=1000):
    """tx = (sweep_on, sweep_off, rssi_on, alert_from_sweep) ; alert เริ่มหลังพบ 2 รอบ"""
    lines = ["ets Jul 29 2019 boot", "# OLED not found, running without display",
             "# FPV-SCAN phase1-0.2 build Dec 10 2026 00:00:00",
             "# ON_MARGIN=250 OFF_MARGIN=150 ON_SWEEPS=2 OFF_SWEEPS=3 SETTLE_MS=35 RSSI_SAMPLES=8"]  # ข้อความอื่นปนมา
    for k in range(n_sweeps):
        r = [floor + (i % 5) for i in range(40)]
        det = 0
        if tx and tx[0] <= k < tx[1]:
            r[F4] = tx[2]
            if k >= tx[0] + 1:
                det = 5800
        lines.append(",".join(str(x) for x in [start_ms + k * period, floor, det] + r))
    return lines


class T(unittest.TestCase):
    def test_freq_table_matches_firmware(self):
        cfg = (pathlib.Path(__file__).parent.parent / "firmware/phase1/include/config.h").read_text(encoding="utf-8")
        body = cfg.split("FREQ_MHZ[CHANNELS] = {")[1].split("};")[0]
        self.assertEqual([int(x) for x in re.findall(r"\b\d{4}\b", body)], A.FREQ_MHZ)

    def test_parse_skips_noise(self):
        rows, skipped = A.parse(synth(5))
        self.assertEqual((len(rows), skipped), (5, 1))   # ข้อความบูต 1 บรรทัด; บรรทัด # ไม่นับว่าข้าม

    def test_firmware_header_in_report(self):
        headers = []
        rows, _ = A.parse(synth(5), headers)
        self.assertEqual(len(headers), 3)
        rep = A.report(rows, 1, A.events(rows), True, None, 3, headers)
        self.assertIn("FPV-SCAN phase1-0.2", rep)
        self.assertIn("ON_MARGIN=250", rep)
        self.assertNotIn("มากกว่า 1 ครั้ง", rep)
        rep2 = A.report(rows, 1, [], True, None, 3, headers * 2)
        self.assertIn("มากกว่า 1 ครั้ง", rep2)

    def test_period(self):
        rows, _ = A.parse(synth(10))
        self.assertEqual(A.sweep_period_ms(rows), 1520)

    def test_baseline_no_alert(self):
        rows, _ = A.parse(synth(20))
        self.assertEqual(A.events(rows), [])
        self.assertEqual(A.baseline(rows)["floor_median"], 500)

    def test_event_and_response(self):
        # เปิดเครื่องส่งที่รอบ 10 (ms = 1000+10*1520 = 16200) ปิดรอบ 20
        rows, _ = A.parse(synth(30, tx=(10, 20, 900)))
        ev = A.events(rows)
        self.assertEqual(len(ev), 1)
        self.assertEqual(ev[0]["main_mhz"], 5800)
        self.assertEqual(ev[0]["peak_delta"], 400)
        tr = A.evaluate_trials(ev, [{"distance": 10.0, "on": 16200, "off": 16200 + 10 * 1520}], 5800)
        self.assertTrue(tr[0]["detected"])
        self.assertAlmostEqual(tr[0]["response_s"], 1.52, places=2)  # เตือนหลังรอบที่ 2 ของสัญญาณ

    def test_missed_trial_and_wrong_channel(self):
        rows, _ = A.parse(synth(30, tx=(10, 20, 900)))
        ev = A.events(rows)
        miss = A.evaluate_trials(ev, [{"distance": 50.0, "on": 100, "off": 5000}], 5800)
        self.assertFalse(miss[0]["detected"])
        wrong = A.evaluate_trials(ev, [{"distance": 5.0, "on": 16200, "off": 30000}], 5645)
        self.assertFalse(wrong[0]["detected"])

    def test_open_event_at_end(self):
        rows, _ = A.parse(synth(12, tx=(10, 99, 900)))
        ev = A.events(rows)
        self.assertTrue(ev[0].get("open"))

    def test_report_runs(self):
        rows, sk = A.parse(synth(30, tx=(10, 20, 900)))
        txt = A.report(rows, sk, A.events(rows), True, None, 3)
        self.assertIn("ครั้ง/ชั่วโมง", txt)


if __name__ == "__main__":
    unittest.main()
