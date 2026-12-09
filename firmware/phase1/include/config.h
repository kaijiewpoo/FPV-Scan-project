#pragma once
#include <stdint.h>

// เวอร์ชันเฟิร์มแวร์ พิมพ์ใน Serial ตอนเปิดเครื่อง เพื่อบันทึกเงื่อนไขการทดสอบ (เปลี่ยนทุกครั้งที่แก้ค่าเกณฑ์)
constexpr char FW_VERSION[] = "phase1-0.2";

// ---- ขาต่อ ----
constexpr int PIN_RX_DATA = 27;  // RX5808 CH1
constexpr int PIN_RX_SS   = 25;  // RX5808 CH2
constexpr int PIN_RX_CLK  = 26;  // RX5808 CH3
constexpr int PIN_RSSI    = 34;  // ADC1, input only
constexpr int PIN_BUZZER  = 32;  // active buzzer ผ่านทรานซิสเตอร์
constexpr int PIN_LED     = 33;
constexpr int PIN_MUTE    = 13;  // ปุ่มลง GND
constexpr int PIN_SDA     = 21;
constexpr int PIN_SCL     = 22;

// ---- การสแกน ----
constexpr int SETTLE_MS    = 35;  // รอ RSSI นิ่งหลังเปลี่ยนความถี่
constexpr int RSSI_SAMPLES = 8;

// ---- เกณฑ์ตรวจจับ (ค่า ADC 0-4095) ค่าเริ่มต้นเป็นค่าเดา ต้องปรับกับของจริง ----
constexpr int ON_MARGIN  = 250;  // สูงกว่าพื้นสัญญาณรบกวนเท่านี้ ถือว่าพบ
constexpr int OFF_MARGIN = 150;  // ต่ำกว่านี้ ถือว่าหาย
constexpr int ON_SWEEPS  = 2;    // ต้องพบติดกันกี่รอบจึงแจ้งเตือน
constexpr int OFF_SWEEPS = 3;    // ต้องหายติดกันกี่รอบจึงเลิกแจ้งเตือน

// ---- ช่องมาตรฐาน 5.8 GHz (MHz) ----
constexpr int CHANNELS = 40;
constexpr char BAND_NAMES[] = "ABEFR";
constexpr uint16_t FREQ_MHZ[CHANNELS] = {
    5865, 5845, 5825, 5805, 5785, 5765, 5745, 5725,  // A
    5733, 5752, 5771, 5790, 5809, 5828, 5847, 5866,  // B
    5705, 5685, 5665, 5645, 5885, 5905, 5925, 5945,  // E
    5740, 5760, 5780, 5800, 5820, 5840, 5860, 5880,  // F
    5658, 5695, 5732, 5769, 5806, 5843, 5880, 5917,  // R
};
