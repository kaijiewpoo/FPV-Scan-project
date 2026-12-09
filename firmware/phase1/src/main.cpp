// FPV-SCAN เฟส 1: สแกน RSSI ย่าน 5.8 GHz ด้วย RX5808 (รับอย่างเดียว)
#include <Arduino.h>
#include <Wire.h>
#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>
#include "config.h"
#include "detector.h"

static Adafruit_SSD1306 oled(128, 64, &Wire, -1);
static bool oledOk = false;
static Detector<CHANNELS> detector(ON_MARGIN, OFF_MARGIN, ON_SWEEPS, OFF_SWEEPS);
static int rssi[CHANNELS];
static bool muted = false;

#ifdef SIMULATE
// โหมดจำลอง (ไม่มี RX5808): potentiometer ที่ PIN_RSSI แทนความแรงสัญญาณที่ช่อง F4
// ช่องอื่นเป็นสัญญาณรบกวนสุ่ม
constexpr int SIM_FREQ_MHZ = 5800;
static int simFreq = 0;
#endif

static void sendBit(bool b) {
    digitalWrite(PIN_RX_DATA, b);
    delayMicroseconds(1);
    digitalWrite(PIN_RX_CLK, HIGH);
    delayMicroseconds(1);
    digitalWrite(PIN_RX_CLK, LOW);
    delayMicroseconds(1);
}

// เฟรม 25 บิต ส่ง LSB ก่อน: ที่อยู่ 4 บิต, บิตเขียน 1, ข้อมูล 20 บิต
static void tune(int freqMhz) {
#ifdef SIMULATE
    simFreq = freqMhz;
#endif
    const uint32_t data = rtc6715Register(freqMhz);
    digitalWrite(PIN_RX_SS, LOW);
    for (int i = 0; i < 4; i++) sendBit((0x01 >> i) & 1);
    sendBit(true);
    for (int i = 0; i < 20; i++) sendBit((data >> i) & 1);
    digitalWrite(PIN_RX_SS, HIGH);
}

static int readRssi() {
#ifdef SIMULATE
    const int noise = 500 + random(-30, 31);
    return simFreq == SIM_FREQ_MHZ ? max(noise, (int)analogRead(PIN_RSSI)) : noise;
#endif
    long sum = 0;
    for (int i = 0; i < RSSI_SAMPLES; i++) sum += analogRead(PIN_RSSI);
    return sum / RSSI_SAMPLES;
}

// กดปุ่มเพื่อปิด/เปิดเสียง (เรียกบ่อย ๆ ระหว่างสแกน)
static void pollMute() {
    static bool last = HIGH;
    static uint32_t changed = 0;
    const bool now = digitalRead(PIN_MUTE);
    if (now != last && millis() - changed > 50) {
        changed = millis();
        last = now;
        if (now == LOW) muted = !muted;
    }
}

// ไฟกะพริบและเสียงบี๊บเป็นจังหวะเมื่อพบสัญญาณ
static void updateAlarm() {
    const bool pulse = detector.strongest() >= 0 && (millis() % 400) < 150;
    digitalWrite(PIN_LED, pulse);
#ifdef SIMULATE
    // บัซเซอร์ของ Wokwi ต้องป้อนความถี่จึงมีเสียง
    static bool sounding = false;
    if ((pulse && !muted) != sounding) {
        sounding = !sounding;
        if (sounding) tone(PIN_BUZZER, 2000);
        else noTone(PIN_BUZZER);
    }
#else
    digitalWrite(PIN_BUZZER, pulse && !muted);
#endif
}

static void draw() {
    if (!oledOk) return;
    oled.clearDisplay();
    oled.setCursor(0, 0);
    const int s = detector.strongest();
    if (s < 0) {
        oled.print(F("5.8G scanning"));
    } else {
        oled.printf("ALERT %c%d %uMHz", BAND_NAMES[s / 8], s % 8 + 1, FREQ_MHZ[s]);
    }
    oled.setCursor(0, 10);
    oled.printf("floor %d%s", detector.noiseFloor(), muted ? "  MUTE" : "");

    // กราฟแท่ง 40 ช่อง เรียงตาม A B E F R ช่องที่แจ้งเตือนมีจุดด้านบน
    for (int i = 0; i < CHANNELS; i++) {
        const int h = constrain(rssi[i] * 40 / 4095, 1, 40);
        const int x = i * 3 + 4;
        oled.fillRect(x, 64 - h, 2, h, SSD1306_WHITE);
        if (detector.active(i)) oled.fillRect(x, 20, 2, 2, SSD1306_WHITE);
    }
    oled.display();
}

void setup() {
    Serial.begin(115200);
    pinMode(PIN_RX_DATA, OUTPUT);
    pinMode(PIN_RX_CLK, OUTPUT);
    pinMode(PIN_RX_SS, OUTPUT);
    digitalWrite(PIN_RX_SS, HIGH);
    digitalWrite(PIN_RX_CLK, LOW);
    pinMode(PIN_BUZZER, OUTPUT);
    pinMode(PIN_LED, OUTPUT);
    pinMode(PIN_MUTE, INPUT_PULLUP);
    analogReadResolution(12);

    Wire.begin(PIN_SDA, PIN_SCL);
    oledOk = oled.begin(SSD1306_SWITCHCAPVCC, 0x3C);
    if (oledOk) oled.setTextColor(SSD1306_WHITE);
    else Serial.println("# OLED not found, running without display");

    // ทดสอบตอนเปิดเครื่อง: ไฟ LED และบัซเซอร์ติด 300 ms เพื่อตรวจการต่อสายโดยไม่ต้องมีสัญญาณ
    digitalWrite(PIN_LED, HIGH);
#ifndef SIMULATE
    digitalWrite(PIN_BUZZER, HIGH);
#endif
    delay(300);
    digitalWrite(PIN_LED, LOW);
#ifndef SIMULATE
    digitalWrite(PIN_BUZZER, LOW);
#endif

    // บรรทัดขึ้นต้นด้วย # เป็นหัวบันทึก ไม่ใช่ข้อมูล (tools/analyze_csv.py ข้ามให้)
    Serial.printf("# FPV-SCAN %s build %s %s\n", FW_VERSION, __DATE__, __TIME__);
    Serial.printf("# ON_MARGIN=%d OFF_MARGIN=%d ON_SWEEPS=%d OFF_SWEEPS=%d SETTLE_MS=%d RSSI_SAMPLES=%d\n",
                  ON_MARGIN, OFF_MARGIN, ON_SWEEPS, OFF_SWEEPS, SETTLE_MS, RSSI_SAMPLES);
}

void loop() {
    for (int i = 0; i < CHANNELS; i++) {
        tune(FREQ_MHZ[i]);
        const uint32_t start = millis();
        while (millis() - start < SETTLE_MS) {
            pollMute();
            updateAlarm();
            delay(1);
        }
        rssi[i] = readRssi();
    }
    detector.update(rssi);
    draw();

    // บันทึก CSV: เวลา, พื้นรบกวน, ความถี่ที่พบ (0 = ไม่พบ), RSSI 40 ช่อง
    const int s = detector.strongest();
    Serial.printf("%lu,%d,%u", millis(), detector.noiseFloor(), s < 0 ? 0 : FREQ_MHZ[s]);
    for (int i = 0; i < CHANNELS; i++) Serial.printf(",%d", rssi[i]);
    Serial.println();
}
