# Portable Link-Margin Motion Sensing — Engineering Logbook

## Current status — 2026-12-11

| Item | Status | Evidence / limitation |
|---|---|---|
| USB and ESP ROM access | demonstrated | Experiment HW-001. |
| Board identities | demonstrated | Two ESP32-D0WD-V3 revision 3.1 devices. Carrier-board and antenna models remain unknown. |
| Core physical hypothesis | proposed | Motion may alter a rate/power-indexed link-margin fingerprint. No movement data exists yet. |
| Firmware | implemented; compilation underway | Source targets ESP-IDF 5.4.2. No hardware validation. |
| Portable deployment | design requirement | Local calibration; no room dimensions are inputs. Coverage is unmeasured. |
| Physical experiments | not started | Operator must flash boards and preserve serial recordings. |

## Drawing register

| Drawing | Rev. | Status | Source |
|---|---:|---|---|
| DWG-001 System and sensing paths | A | Preliminary, not coverage or electrical claim | drawings/DWG-001-system.svg |
| DWG-002 Signal-processing flow | A | Preliminary algorithm | drawings/DWG-002-processing.svg |

## 1. Objective, constraints, and hardware risk

Develop a portable, device-free movement sensor that discovers whether two
ESP32 boards can yield repeatable evidence in different buildings. The first
prototype deliberately does not use conventional CSI. It controls ESP-NOW PHY
rate and transmit-power margin, then records delivery outcome, receive RSSI,
and noise-floor metadata.

Designated ESP32 boards may be damaged by justified experiments. No test may
unnecessarily endanger people, batteries, mains-connected equipment, computers,
or other radio users. Stress tests require a hypothesis, staged settings,
preserved firmware/logs, suitable current limiting or RF containment, and
explicit stopping criteria.

## 2. Hardware inventory

| ID | Item | Observed identity | Port / first role | Status |
|---|---|---|---|---|
| H-01 | Node A | ESP32-D0WD-V3 rev. 3.1, MAC 4c:c3:82:28:3a:40 | ttyUSB0; initial transmitter | demonstrated |
| H-02 | Node B | ESP32-D0WD-V3 rev. 3.1, MAC 4c:c3:82:15:79:5c | ttyUSB1; initial receiver/logger | demonstrated |
| H-03 | Host | Kali Raspberry Pi | USB serial capture | demonstrated |

Only USB connection is known. Supply voltage/current, carrier-board revision,
antenna type, headers, and GPIO availability require inspection. No external
wiring is used in hardware revision A.

## 3. Capability table

| Measurement or control | Access method | Documentation | Hardware | Project verification |
|---|---|---|---|---|
| ESP-NOW send + delivery callback | esp_now_send and callback | supported IDF API | 2 ESP32 | source only |
| Receive RSSI/noise | ESP-NOW receive metadata | supported IDF API | 2 ESP32 | source only |
| PHY rate | esp_wifi_config_espnow_rate | supported, deprecated in favor of per-peer API | 2 ESP32 | source only |
| TX-power cap | esp_wifi_set_max_tx_power | supported; 0.25 dBm units | 2 ESP32 | source only |
| Fixed Wi-Fi channel | esp_wifi_set_channel | supported | 2 ESP32 | source only |
| CSI | ESP-IDF CSI callback | established method | 2 ESP32 | not in first test |
| Raw I/Q, retry count, calibrated SNR | no stable public API | unavailable | external RF hardware | rejected input |
| Delay-resolved CIR | unavailable on ESP32 Wi-Fi | unavailable | UWB required | conditional upgrade |

## 4. Concepts and decision record

| ID | Concept | Physical basis / available observable | Decision |
|---|---|---|---|
| C-01 | Fixed RSSI variance | Multipath changes RSSI; ESP32 reports RSSI | baseline only; gain/interference sensitive |
| C-02 | Wi-Fi CSI dynamics | Subcarrier channel estimates change | established comparison; not claimed contribution |
| C-03 | FTM/round-trip timing | Time of flight | reject: object is not active responder; insufficient path resolution |
| C-04 | BLE hop RSSI | Frequency-dependent multipath | reject: no controlled per-packet hop measurement |
| C-05 | Multi-channel RSSI sweep | Frequency diversity | later ablation; retuning cost and conventional observable |
| C-06 | Reciprocal link-margin surface | Motion shifts decode margin by rate/power; delivery, RSSI, noise are measured | selected initial hypothesis |
| C-07 | UWB CIR | Delay-resolved complex channel | conditional upgrade if C-06 fails |

C-06 is not renamed RSSI. Its proposed contribution is a controlled,
rate/power-indexed measurement vector, quality gating, bidirectional extension,
and adaptive next-probe selection. Rate control, RSSI, and packet delivery are
each established. Worldwide novelty is not claimed.

Conditional upgrade: two Qorvo DWM3001CDK boards, one per node, are the minimum
path-resolved alternative. Qorvo documents accumulator CIR access for the
DW3000/DW3110 family. Current observed single-unit price: USD 29.50, accessed
2026-12-11. They are not purchased, wired, or essential until C-06 is tested.

## 5. Experimental record

### HW-001 — Device enumeration and ROM identification

Status: completed once and reproducible. Date/time: 2026-12-11 13:45 EST.
Objective: identify both devices before firmware changes. Configuration:
cyberdeck serial service stopped temporarily; ESP-IDF 5.4.2 esptool chip probe
queried each CP2102 port. Result: identities recorded under H-01/H-02. No
damage observed; service restored active. Limitation: SoC identity does not
identify carrier board or antenna. Raw terminal transcript is in the project
conversation; no raw file was captured. Next action: EXP-001.

### EXP-001 — Rate/power surface, empty/moving/control

Status: proposed, not attempted. Hypothesis: a person crossing a useful
propagation path causes profile-pattern change beyond empty-room variation,
whereas interference has a distinguishable quality signature.

Firmware: main/link_margin_motion.c. Procedure: preserve firmware and build
log; record five minutes empty; five minutes with one scripted crossing per
20 seconds; five minutes empty; interference/traffic control without a person.
Hold placement and USB power constant in each run. Save raw logs in
data/EXP-001 with UTC trial manifest.

Predetermined support gate: held-out moving windows exceed the 99th percentile
of both empty windows using a profile-vector statistic, at least 80 percent of
scripted crossings are detected, and no more than one false alarm occurs in
the two five-minute empty recordings. Rejection: no separation from
empty/interference, or quality unavailable in over 20 percent of windows.
These are gates, not measured performance.

## 6. Firmware and algorithm record

Revision A firmware selects fixed channel 6, four rates (1, 11, 6, 24 Mbps)
and four documented TX power caps (2, 8, 13, 18 dBm). Node A sends 12 packets
per condition. Node B emits raw sequence/RSSI/noise rows. A one-way test proves
the basic observable before role alternation, adaptive probing, dashboard, or
saved configuration are added.

## 7. Findings, blockers, and next action

Known: ESP ROM communication works. Unknown: antenna geometry, RF coverage,
surface stability, and whether reverse direction/CSI/UWB add independent
evidence. The immediate decisive task is a clean serialized build, then EXP-001
raw capture. No movement performance claim has been made.

### 2026-12-11 — AN-001 offline analysis scaffold

Status: completed; syntax checked, not run on physical data. The standard-
library tool tools/analyze_logs.py joins Node A TX and Node B RX records by
condition/sequence, so inter-board clock synchronization is not assumed. It
outputs per-condition packet delivery ratio, RSSI median/MAD, noise median,
quality status, and exploratory robust scores. Its manifest example separates
empty-training, held-out movement, and held-out empty windows. Python syntax
and command help completed successfully; no measurement result exists.

## Chronological amendments

### 2026-12-11 — FW-001 build attempt

Status: attempted, not completed. The first parallel ESP-IDF build stopped
while archiving an unrelated ESP-IDF library, with no diagnostic from the
archiver. Disk capacity was checked: 40 GB free and inode availability was not
the cause. A direct archive command against the same object succeeded. This
does not validate application compilation. A clean serialized Ninja rebuild was
started to separate a host build/concurrency issue from source errors. Preserve
the failed command output in build-verified/log before cleanup. Next action:
record the final serialized build result, including compiler diagnostics if any.

Amendment, 2026-12-11: the original Node-A configuration subsequently produced
an ELF and valid binary image under ESP-IDF 5.4.2. This confirms source/API
compatibility, not radio behavior. A review then found that UART output in the
Wi-Fi receive callback and multiple outstanding ESP-NOW sends were unsuitable
for a controlled experiment. Firmware revision B moves receive logging into a
FreeRTOS queue/logger task, validates source MAC, uses one outstanding send,
and expands the transmitted timestamp to 64 bits. Revision B has not completed
a clean build because repeated host Ninja runs show premature build-file
recovery after interrupted jobs; it must be compiled before flashing.

Amendment, 2026-12-11: Revision B main source was compiled directly with the
ESP-IDF 5.4.2 generated compile command and succeeded. The only diagnostic was
the expected deprecation warning for esp_wifi_config_espnow_rate. Full clean
link validation remains pending because the host Ninja build was repeatedly
interrupted; source-level compilation is not a substitute for a complete image.

### 2026-12-11 — SCM-001 source-control initialization

Status: completed locally; remote publication pending. A Git repository was
initialized with the firmware, logbook, build sheet, and editable SVG drawings.
Build products, sdkconfig state, and raw recordings are excluded by .gitignore.
This keeps personally or site-sensitive experiment data out of the initial
publication by default. The intended remote repository name is
esp32-link-margin-motion.

### 2026-12-11 — SCM-002 GitHub publication

Status: completed. Repository published as nschober/Multipath-Margin-Sounder.
Source, logbook, build sheet, and SVG drawings were uploaded. The initial
remote history was created through the GitHub contents API because this
workspace has no outbound Git transport. Local commit 92c4bad preserves the
same initial source snapshot but has different Git history; synchronize the
local clone from origin before making the next command-line push.
