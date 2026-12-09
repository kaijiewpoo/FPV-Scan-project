# เครื่องรับพกพาต้นแบบสำหรับตรวจจับสัญญาณวิดีโอโดรน FPV แบบอนาล็อก

**FPV-SCAN: A Handheld Prototype for Passive Detection of Analog FPV Drone Video Signals**

[ชื่อ-นามสกุล] · อาจารย์ที่ปรึกษา: [ชื่ออาจารย์] · [สังกัด]

**บทคัดย่อ** บทความนี้นำเสนอการออกแบบเครื่องรับพกพาแบบรับสัญญาณอย่างเดียวสำหรับตรวจจับโดรน FPV ที่ส่งวิดีโออนาล็อกในย่าน 5.8 GHz โดยใช้ไมโครคอนโทรลเลอร์ ESP32 ควบคุมโมดูลรับ RX5808 สแกนช่องสัญญาณและเทียบกับระดับสัญญาณรบกวนพื้นฐาน ผลการจำลองยืนยันตรรกะการตรวจจับและการแจ้งเตือน ทั้งนี้ยังไม่มีผลทดสอบกับฮาร์ดแวร์จริง

**คำสำคัญ:** โดรน FPV, การตรวจจับแบบพาสซีฟ, RSSI, ESP32

**Abstract** This paper presents a receive-only handheld prototype that detects analog FPV drone video signals at 5.8 GHz. Simulation verified the detection and alert logic; hardware testing has not been performed.

**Keywords:** FPV drone, passive detection, RSSI, ESP32

## 1. บทนำ

โดรน FPV ขนาดเล็กมีความเร็วสูงและบินในระดับต่ำ จึงสังเกตด้วยสายตาได้ยาก ในสงครามยูเครน โดรนชนิดนี้ถูกใช้อย่างแพร่หลาย โดยตัวเลขความสูญเสียส่วนใหญ่มาจากรายงานของหน่วยงานทางการและตรวจสอบอิสระได้จำกัด [1]–[3] โดรนอนาล็อกส่งภาพกลับไปยังผู้บังคับตลอดเวลา สัญญาณดังกล่าวจึงตรวจจับได้โดยไม่ต้องส่งคลื่นออกไป

## 2. วิธีดำเนินการวิจัย

ระบบใช้ ESP32 ควบคุมโมดูลรับ RX5808 ผ่านการสื่อสารแบบ SPI สแกน 40 ช่องมาตรฐานรอบละประมาณ 1.5 วินาที ใช้ค่ามัธยฐานของทุกช่องเป็นระดับสัญญาณรบกวนพื้นฐาน และแจ้งเตือนเมื่อช่องใดสูงกว่าเกณฑ์ติดต่อกัน 2 รอบ

## 3. ผลการวิจัย

การจำลองบน Wokwi แสดงการแจ้งเตือน การกรอง การปิดเสียง และการยกเลิกเตือนตามที่ออกแบบ ผลนี้ยืนยันตรรกะของโปรแกรมเท่านั้น มิใช่ผลการตรวจจับสัญญาณจริง

## 4. สรุป

ต้นแบบตรวจจับได้เฉพาะวิดีโออนาล็อก ไม่ครอบคลุมโดรนดิจิทัลและแบบใช้ไฟเบอร์ งานต่อไปคือทดสอบกับฮาร์ดแวร์จริง ปรับเกณฑ์ และขยายไปย่าน 1.2 และ 3.3 GHz ทั้งนี้ต้องตรวจสอบข้อกำหนดของ กสทช. ก่อนทดสอบ

## เอกสารอ้างอิง

[1] Ministry of Defence of Ukraine, "Russian casualties from drones: 302,000 in 2026," mod.gov.ua.
[2] Kyiv Independent, "Russian losses in Ukraine may have set a grim new record," kyivindependent.com.
[3] UN Human Rights Monitoring Mission in Ukraine, "Deadly drones: Civilians at risk from short-range drones in frontline areas of Ukraine, 24 February 2022 – 30 April 2025," ukraine.un.org.
