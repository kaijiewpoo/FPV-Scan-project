// ตรรกะตรวจจับ ไม่ผูกกับ Arduino เพื่อให้ทดสอบบนคอมพิวเตอร์ได้
#pragma once
#include <algorithm>

// ค่ารีจิสเตอร์สังเคราะห์ความถี่ (0x01) ของ RTC6715 ในโมดูล RX5808
inline unsigned long rtc6715Register(int freqMhz) {
    const int tf = (freqMhz - 479) / 2;
    return (static_cast<unsigned long>(tf / 32) << 7) | (tf % 32);
}

template <int N>
class Detector {
public:
    Detector(int onMargin, int offMargin, int onSweeps, int offSweeps)
        : onMargin_(onMargin), offMargin_(offMargin),
          onSweeps_(onSweeps), offSweeps_(offSweeps) {}

    // ป้อนค่า RSSI ครบหนึ่งรอบสแกน
    // พื้นสัญญาณรบกวน = มัธยฐานของทุกช่อง จึงไม่ต้องคาลิเบรตตอนเปิดเครื่อง
    // ข้อจำกัด: ถ้าสัญญาณแรงกินเกินครึ่งของช่องทั้งหมด จะตรวจไม่พบ
    void update(const int (&rssi)[N]) {
        int sorted[N];
        std::copy(rssi, rssi + N, sorted);
        std::nth_element(sorted, sorted + N / 2, sorted + N);
        floor_ = sorted[N / 2];

        for (int i = 0; i < N; i++) {
            const int delta = rssi[i] - floor_;
            // count_ นับจำนวนรอบติดกันที่ค่าขัดกับสถานะปัจจุบัน
            const bool flip = active_[i] ? delta < offMargin_ : delta >= onMargin_;
            count_[i] = flip ? count_[i] + 1 : 0;
            if (count_[i] >= (active_[i] ? offSweeps_ : onSweeps_)) {
                active_[i] = !active_[i];
                count_[i] = 0;
            }
        }

        strongest_ = -1;
        for (int i = 0; i < N; i++)
            if (active_[i] && (strongest_ < 0 || rssi[i] > rssi[strongest_]))
                strongest_ = i;
    }

    bool active(int i) const { return active_[i]; }
    int strongest() const { return strongest_; }  // -1 = ไม่พบ
    int noiseFloor() const { return floor_; }

private:
    int onMargin_, offMargin_, onSweeps_, offSweeps_;
    int floor_ = 0, strongest_ = -1;
    int count_[N] = {};
    bool active_[N] = {};
};
