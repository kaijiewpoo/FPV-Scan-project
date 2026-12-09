<!-- English abstract for review. Draft by AI, translated from docs/abstract.md. [ ] = to be filled/checked.
     Format of the official English abstract page (header fields, wording) must follow the college's template. -->

| | |
|---|---|
| Name | : [Full name] |
| Project title | : FPV-SCAN: A Handheld Prototype for Passive Detection of Analog FPV Drone Video Signals |
| Program | : [Program], [University] |
| Advisor | : [Advisor's name] |
| Academic year | : [Year, C.E.] |

**Abstract**

**[1 Problem and impact]** Analog FPV drones cost only about USD 400–500, yet they cause heavy losses. A Ukrainian field medic reported that 60–70% of the wounds treated came from FPV drones, and the United Nations recorded 3,030 civilian casualties from short-range drones between February 2022 and April 2025. Armored vehicles worth USD 2–5 million have been reported destroyed by drones costing a few hundred dollars. A verifiable figure for Ukrainian military casualties from drones was not found [add figure only when a verifiable source is available]. Small drones fly fast and low and are hard to detect by eye or radar, leaving almost no time to take cover, while dedicated detectors start at roughly USD 1,000.

**[2 Solution and method]** This project develops a low-cost, receive-only handheld device for the 5.8 GHz band, at an estimated phase 1 cost of THB 1,500–2,800, to warn of nearby analog drones transmitting video. An ESP32 controls an RX5808 module over SPI, scans 40 channels in about 1.5 seconds per sweep, reads the RSSI, takes the median of all channels as the noise floor, and alerts through an OLED display, a buzzer and an LED when a channel exceeds the threshold for two consecutive sweeps.

**[3 Results]** A Wokwi simulation confirmed that the alert logic, filtering, muting and alert release work as designed. The device has not yet been tested with real hardware and radio signals, so its accuracy and detection range are unknown.

**[4 Not done / limitations]** It cannot yet be concluded that the device reduces casualties. It detects signal strength only, so it cannot tell FPV transmitters from other devices in the same band, such as 5 GHz Wi-Fi. It does not support digital or fiber-optic drones, and the 1.2 and 3.3 GHz bands are left for future work.

**Keywords:** FPV drone, passive detection, RSSI, ESP32, RX5808

---

## Notes for the reviewer (not part of the abstract)

**Status:** draft; not yet checked by the author or advisor. Labels [1]–[4] are for review only and must be removed from the final page.

**Differences from the Thai abstract** (`docs/abstract.md`)
- Adds the Wi-Fi/same-band limitation (added to chapters 1, 3, 5 after the Thai abstract was written). Decide whether the Thai version should include it too, so both stay equivalent.
- Section [4] is separated out for review; the Thai text keeps results and limitations in one paragraph.

**Length:** the English abstract body is about 284 words (counted with a script, excluding the [1]–[4] labels and the keywords line). Check the college's word limit; the Thai version was written for ≤300 words.

**Facts to verify before use** (same sources as chapter 1, references [1]–[7])
| Claim | Source | Status |
|---|---|---|
| USD 400–500 per drone | Defence Blog, TechRadar | verified from articles at the time; re-check |
| 60–70% of wounds | one medic quoted by The Telegraph | single source, one person's account |
| 3,030 civilian casualties | UN HRMMU report | verify the figure against the report |
| USD 2–5 million vehicles vs. a few-hundred-dollar drone | Kyiv Post | single outlet |
| detectors from ~USD 1,000 | Blue Bird listing | re-check price on the date cited |
| THB 1,500–2,800 | `hardware/BOM-phase1.md` | estimate, not confirmed with sellers |

**Terminology used (keep consistent in the thesis)**
| Thai | English |
|---|---|
| เครื่องรับแบบพาสซีฟ | receive-only (passive) receiver |
| ระดับสัญญาณรบกวนพื้นฐาน / ระดับพื้น | noise floor |
| มัธยฐาน | median |
| เกณฑ์ / ฮิสเทอรีซิส | threshold / hysteresis |
| รอบสแกน | sweep |
| การแจ้งเตือนผิด | false alarm |

**Style choices to confirm:** past tense for what was done, present tense for what the device does; "USD" and "THB" written out; no first person.
