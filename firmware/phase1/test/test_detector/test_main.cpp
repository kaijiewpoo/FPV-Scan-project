#include <unity.h>
#include "detector.h"

void setUp() {}
void tearDown() {}

static void test_register() {
    TEST_ASSERT_EQUAL_HEX32(0x2A05, rtc6715Register(5865));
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

int main() {
    UNITY_BEGIN();
    RUN_TEST(test_register);
    RUN_TEST(test_needs_consecutive_sweeps_and_releases);
    return UNITY_END();
}
