#include <unity.h>
#include "detector.h"

void setUp() {}
void tearDown() {}

static void test_register() {
    TEST_ASSERT_EQUAL_HEX32(0x2A05, rtc6715Register(5865));  // A1
    TEST_ASSERT_EQUAL_HEX32(0x2984, rtc6715Register(5800));  // F4
    TEST_ASSERT_EQUAL_HEX32(0x2817, rtc6715Register(5645));  // E4 (lowest)
    TEST_ASSERT_EQUAL_HEX32(0x2A8D, rtc6715Register(5945));  // E8 (highest)
}

static void test_needs_consecutive_sweeps_and_releases() {
    Detector<5> d(250, 150, 2, 3);
    const int quiet[5] = {500, 510, 490, 505, 495};
    const int hit[5] = {500, 510, 900, 505, 495};
    d.update(hit);
    TEST_ASSERT_EQUAL(-1, d.strongest());
    d.update(quiet);
    d.update(hit);
    TEST_ASSERT_EQUAL(-1, d.strongest());  // ไม่ติดกัน
    d.update(hit);
    TEST_ASSERT_EQUAL(2, d.strongest());
    d.update(quiet);
    d.update(quiet);
    TEST_ASSERT_TRUE(d.active(2));
    d.update(quiet);
    TEST_ASSERT_FALSE(d.active(2));
}

static void test_hysteresis_holds_between_off_and_on() {
    Detector<5> d(250, 150, 2, 3);
    const int hit[5]  = {500, 500, 800, 500, 500};  // delta = 300 (>= 250)
    const int mid[5]  = {500, 500, 700, 500, 500};  // delta = 200 (150 <= delta < 250)
    const int low[5]  = {500, 500, 600, 500, 500};  // delta = 100 (< 150)

    d.update(hit);
    d.update(hit);
    TEST_ASSERT_EQUAL(2, d.strongest());

    // อยู่ในช่วงฮิสเทอรีซิส (150..249): ต้องยังคงแจ้งเตือนแม้ผ่านหลายรอบ
    for (int i = 0; i < 5; i++) {
        d.update(mid);
        TEST_ASSERT_TRUE(d.active(2));
        TEST_ASSERT_EQUAL(2, d.strongest());
    }

    // ต่ำกว่า OFF_MARGIN 2 รอบแล้วย้อนกลับเข้าช่วงกลาง: ตัวนับยกเลิกต้องรีเซ็ต
    d.update(low);
    d.update(low);
    TEST_ASSERT_TRUE(d.active(2));
    d.update(mid);
    TEST_ASSERT_TRUE(d.active(2));
    d.update(low);
    d.update(low);
    TEST_ASSERT_TRUE(d.active(2));
    d.update(low);
    TEST_ASSERT_FALSE(d.active(2));
    TEST_ASSERT_EQUAL(-1, d.strongest());
}

static void test_strongest_picks_highest_active_and_falls_back() {
    Detector<5> d(250, 150, 2, 2);
    const int both[5]      = {500, 820, 950, 500, 500};
    const int ch1_only[5]  = {500, 820, 500, 500, 500};

    d.update(both);
    d.update(both);
    TEST_ASSERT_TRUE(d.active(1));
    TEST_ASSERT_TRUE(d.active(2));
    TEST_ASSERT_EQUAL(2, d.strongest());

    // ช่อง 2 หายไปครบ 2 รอบ แต่ช่อง 1 ยังอยู่: ต้องเปลี่ยนไปรายงานช่อง 1
    d.update(ch1_only);
    d.update(ch1_only);
    TEST_ASSERT_FALSE(d.active(2));
    TEST_ASSERT_TRUE(d.active(1));
    TEST_ASSERT_EQUAL(1, d.strongest());
}

static void test_40ch_median_floor_and_majority_limitation() {
    Detector<40> d(250, 150, 2, 3);
    int rssi[40];

    // สัญญาณแรง 3 ช่อง (น้อยกว่าครึ่ง): มัธยฐานยังอยู่ใกล้ 500 และตรวจจับได้
    for (int i = 0; i < 40; i++) rssi[i] = 500 + (i % 5);
    rssi[26] = 850;
    rssi[27] = 1100;  // F4 แรงสุด
    rssi[28] = 900;
    d.update(rssi);
    d.update(rssi);
    TEST_ASSERT_INT_WITHIN(10, 502, d.noiseFloor());
    TEST_ASSERT_EQUAL(27, d.strongest());

    // ข้อจำกัดที่ระบุในบทที่ 5: หากสัญญาณแรงกินเกินครึ่ง (>20 ช่อง) มัธยฐานจะยกตาม
    Detector<40> d2(250, 150, 2, 3);
    for (int i = 0; i < 40; i++) rssi[i] = (i < 25) ? 1000 : 500;
    d2.update(rssi);
    d2.update(rssi);
    TEST_ASSERT_EQUAL(1000, d2.noiseFloor());
    TEST_ASSERT_EQUAL(-1, d2.strongest());
}

static void test_no_false_alarm_under_baseline_noise() {
    Detector<40> d(250, 150, 2, 3);
    int rssi[40];
    for (int sweep = 0; sweep < 50; sweep++) {
        for (int i = 0; i < 40; i++) {
            // สัญญาณรบกวนแกว่ง ±100 รอบ 500 (delta สูงสุด < ON_MARGIN=250)
            rssi[i] = 500 + ((sweep * 37 + i * 17) % 201) - 100;
        }
        d.update(rssi);
        TEST_ASSERT_EQUAL(-1, d.strongest());
    }
}

int main() {
    UNITY_BEGIN();
    RUN_TEST(test_register);
    RUN_TEST(test_needs_consecutive_sweeps_and_releases);
    RUN_TEST(test_hysteresis_holds_between_off_and_on);
    RUN_TEST(test_strongest_picks_highest_active_and_falls_back);
    RUN_TEST(test_40ch_median_floor_and_majority_limitation);
    RUN_TEST(test_no_false_alarm_under_baseline_noise);
    return UNITY_END();
}
