# Portable Link-Margin Motion Sensing — Engineering Logbook

## Current status — 2026-12-11

| Item | Status | Evidence / limitation |
|---|---|---|
| USB and ESP ROM access | demonstrated | Experiment HW-001. |
| Board identities | demonstrated | Two ESP32-D0WD-V3 revision 3.1 devices. Carrier-board and antenna models remain unknown. |
| Core physical hypothesis | proposed; baseline captured | Motion may alter a rate/power-indexed link-margin fingerprint. No movement data exists yet. |
| Firmware | both role-specific images built | ESP-IDF 5.4.2. No physical flash or hardware validation. |
| Portable deployment | design requirement | Local calibration; no room dimensions are inputs. Coverage is unmeasured. |
| Physical experiments | setup link verified; movement test not started | EXP-001 boot/probe check shows matched packet records, not motion performance. |
| Hub restoration | required after every flash session | Restart and verify `verdant-radar-web.service` after closing serial monitors. |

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

### 2026-12-13 — RESEARCH-002 Cardputer CSI baseline review

Status: source reviewed; not built, flashed, or validated by this project.
The user-provided `nschober/Cardputer-CSI-Human-Detector` repository targets an
M5Stack Cardputer ADV (ESP32-S3), not H-01/H-02. Its PlatformIO configuration
sets `RADAR_FAKE=0` and `RADAR_CSI=1`; its source enables the ESP Wi-Fi CSI
callback and computes a 50-frame variance of mean CSI amplitude plus a
mean-sine phase proxy. It normalizes those quantities with adaptive asymmetric
min/max estimates and forms a 60/40 amplitude/phase motion score.

This is useful as an established CSI ablation baseline and as an example of
on-device calibration/health UI. It does not validate its own performance: no
recorded data, detection statistics, placement controls, or held-out evaluation
were found in the repository. Its display's apparent range/bearing is not a
physical localization measurement; the source itself fixes bearing because a
single sensor has no directional data. It cannot run unchanged on the two
identified ESP32-D0WD-V3 boards because it depends on Cardputer/M5 hardware and
ESP32-S3 Arduino setup. No code was copied into this project.

Decision: retain the two-node link-margin experiment as the primary hypothesis.
If its held-out movement test fails or does not beat a simple RSSI baseline,
acquire or repurpose an ESP32-S3/Cardputer only to run a controlled CSI
comparison under the same empty/movement/traffic protocol. Do not infer an
advance from its user interface or adaptive threshold alone.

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

#### EXP-001-A — Firmware boot and raw-link capture

Status: completed once, not independently reproduced. Date/time: 2026-12-12
04:42 EST. Objective: establish that the flashed Node A transmitter and Node B
receiver exchange the defined raw records before any movement trial. Hypothesis:
if both role-specific images booted and the ESP-NOW configuration matches, every
accepted Node A probe should have a same-condition, same-sequence Node B record.

Hardware/placement: H-01 on `/dev/ttyUSB0`, H-02 on `/dev/ttyUSB1`; placement,
antenna geometry, and environmental state were not recorded and are therefore
not controlled. Firmware: Revision B, locally built with ESP-IDF 5.4.2. The
hub service was stopped using `sudo systemctl stop verdant-radar-web.service`,
both UARTs were configured at 115200 baud/raw mode, and 15 seconds of each
stream were captured with `cat`; the hub was then restarted and confirmed
active. An initial `serial.tools.miniterm` attempt failed before serial I/O
because this noninteractive session has no terminal ioctl; those failure logs
are preserved beside the successful raw capture.

Predetermined setup success criterion: at least one complete 12-attempt
condition with callback `ok + fail = 12` and one matching receiver record.
Measured result: 412 unique Node A TX records, 412 unique Node B RX records,
412 matched `(condition, sequence)` pairs, zero unmatched records, and zero
non-`ESP_OK` TX requests. The analysis parsed 35 complete conditions, each
reported `GOOD`; example condition 40 had PDR 1.0, median RSSI -77 dBm, median
noise floor -96 dBm, callback 12/0. The analysis has no empty-training window,
so it correctly produced no threshold or motion score.

Supporting files (local, intentionally ignored by Git because they are site
recordings): `data/EXP-001/boot-check-20261212T0442EST/raw-serial/node-a.log`,
`node-b.log`, `manifest.json`, and `analysis/windows.csv`. Interpretation: the
protocol, UART logging, ESP-NOW delivery callback, and receive metadata work
for this instantaneous placement. This neither establishes motion sensitivity
nor coverage, and it cannot rule out stale/biased metadata. Next action:
perform the scripted empty/movement/empty and traffic-control recordings with
placement, paths, and timestamps recorded before interpreting a motion score.

#### EXP-001-B — Capture-runner smoke test

Status: completed once. Date/time: 2026-12-12 04:47 EST. Objective: verify the
repeatable capture runner can hand UART ownership from the hub to raw capture
and back. Configuration: `tools/capture_exp001.sh runner-smoke 5`, with no
motion/empty condition asserted. Success criterion: nonempty records from both
ports and `verdant-radar-web.service` active when the command returns. Result:
the script saved `runner-smoke-20261212T094738Z`, captured 5,606 Node A bytes
and 4,788 Node B bytes (158 Node A record lines and 134 Node B RX lines), then
confirmed the hub active. This validates the capture mechanism only. The raw
files are local under `data/EXP-001/runner-smoke-20261212T094738Z/` and remain
excluded from Git. Next action is the human-controlled campaign described in
the README.

#### EXP-001-C — Empty baseline, interrupted

Status: attempted, incomplete; excluded from calibration and evaluation.
Date/time: 2026-12-13, started 20:01 UTC. Objective: collect the planned
five-minute `empty-train` recording after the operator declared the area empty.
Configuration: `./tools/capture_exp001.sh empty-train 300`. The capture was
stopped early because the hub needed to be restarted. The runner's cleanup
restored `verdant-radar-web.service`, which was checked active afterwards.

Observed raw interval: 3,286 Node A TX rows and 3,286 Node B RX rows, spanning
119.589 seconds by each device's local timestamps. The logs are preserved at
`data/EXP-001/empty-train-20261213T200104Z/`. No quality, threshold, or motion
calculation was made from this truncated run. Next action: start a new complete
300-second empty baseline only when the operator can leave the hub paused for
the entire interval.

#### EXP-001-D — Empty training baseline, complete

Status: completed once; not independently reproduced. Date/time: 2026-12-13
15:04–15:09 EST (20:04–20:09 UTC). Objective: collect the predeclared
five-minute empty-room calibration recording. The operator declared the area
empty before `./tools/capture_exp001.sh empty-train 300` began. No placement,
HVAC, door, or background-traffic conditions were recorded; this limits the
result to this initial environment.

Measured transport result: Node A produced 8,125 TX rows over 299.961 seconds,
all marked `ESP_OK`. Node B produced 8,124 matching `(condition, sequence)` RX
rows over 299.813 seconds; one TX had no corresponding RX row. Receiver RSSI
spanned -60 to -38 dBm and noise-floor metadata was -97 dBm throughout. The
offline analyzer found 677 GOOD complete condition records (PDR 1.0 for each)
and one incomplete edge condition; the edge condition is unavailable and must
not influence calibration. Raw data, manifest, and analysis are local at
`data/EXP-001/empty-train-20261213T200419Z/`.

The analyzer's in-sample exploratory score was 0 median and 5.6569 at its
99th percentile. This is a calibration artifact, not a validated threshold:
it was derived from the training recording and has not been evaluated against
held-out empty or movement data. Next decisive experiment: a held-out,
time-annotated movement recording using the fixed firmware/configuration and
no threshold changes.

#### HW-002 — Pre-movement equipment readiness check

Status: completed once. Date/time: 2026-12-14 22:42 EST (2026-12-15 03:42 UTC).
Objective: verify host service, USB interfaces, flashed firmware, and packet
exchange before the held-out movement run. Non-disruptive checks found
`verdant-radar-web.service` active, listening on TCP 8765, and owning two
present CP2102 USB-UART interfaces at `/dev/ttyUSB0` and `/dev/ttyUSB1`.

A ten-second `./tools/capture_exp001.sh readiness-check 10` then briefly
released the ports and recorded 272 unique Node A TX records, all `ESP_OK`, and
272 unique Node B RX records; all 272 `(condition, sequence)` keys matched.
The hub was restored and verified active afterwards. Raw readiness data is
local at `data/EXP-001/readiness-check-20261215T034224Z/`. This demonstrates
equipment and link readiness, not movement sensing or coverage.

#### EXP-001-E — Held-out movement run, interpretation pending control

Status: completed capture; motion claim not supported yet. Date/time: 2026-12-14
22:48–22:53 EST (2026-12-15 03:48–03:53 UTC). Objective: record a held-out
five-minute movement interval after the operator was asked to cross the planned
path about every 20 seconds. Firmware, channel, profile grid, and analysis
configuration were unchanged from the empty training run. Exact crossing times
were not recorded, so per-crossing detection rate and delay cannot be measured.

Measured transport result: 8,249 Node A TX rows and 8,249 Node B RX rows over
299.96 seconds; all keys matched and all sends were `ESP_OK`. RSSI spanned -69
to -50 dBm and noise-floor metadata was -96 dBm. Raw data is local at
`data/EXP-001/moving-held-out-20261215T034833Z/`.

`tools/compare_exp001.py` was added and syntax-checked to compute
condition-level features against a baseline-only, leave-one-out 99th-percentile
threshold. The empty baseline threshold was 1.0; 687/687 usable conditions in
this run exceeded it (median score 4.031, maximum 4.153). This is evidence of
a whole-link distribution shift, not evidence that each excursion was caused
by a person. Because the runs were separated in time and an empty held-out
control has not yet been captured, plausible explanations include movement,
antenna/placement change, channel/interference change, or radio drift.

Decision: do not report detection performance and do not tune the threshold.
Next decisive experiment: capture an immediate five-minute `empty-held-out`
control with the same placement. If it also exceeds the frozen baseline nearly
continuously, the current absolute link-margin score fails the drift-resistance
requirement and must be revised before further movement claims.

#### EXP-001-F — Held-out empty drift control

Status: completed; rejects Version 1 absolute-score interpretation. Date/time:
2026-12-14 23:04–23:09 EST (2026-12-15 04:04–04:09 UTC). Objective: determine
whether the all-above-threshold result in EXP-001-E was specific to commanded
movement. The operator declared the area empty; the capture used
`./tools/capture_exp001.sh empty-held-out 300` with unchanged hardware and
firmware.

Measured transport result: 8,184 TX and 8,184 RX rows over 299.88 seconds,
zero non-`ESP_OK` sends, and receiver RSSI -71 to -50 dBm. The frozen
baseline-only comparison produced 682/682 usable empty-control conditions
above the same 1.0 threshold, with median score 4.031 and maximum 4.153:
effectively the same result as the movement run (687/687 above; median 4.031;
maximum 4.153). Raw data and output are local at
`data/EXP-001/empty-held-out-20261215T040428Z/`.

An exploratory common-mode-cancelled RSSI surface diagnostic was preserved in
`tools/explore_surface_shape.py` and syntax-checked. It subtracts each complete
16-profile sweep's median RSSI before comparison. Scores were: baseline p99
0.538; movement median/p99 0.861/1.035; empty control median/p99 0.786/1.035.
The empty control remains too similar to movement to support discrimination.

Conclusion: the one-way Version 1 protocol is operational but fails the
required drift-resistance test. It must not be represented as a motion detector
or used to generate events. The next protocol revision must add interleaved
bidirectional observations and an explicit common-mode reference/quality
measurement; a fresh calibration and held-out controls will be required after
the revision.

### 2026-12-14 — FW-002 reciprocal protocol revision

Status: implemented and compiled; physical flash/bring-up pending. Revision C
replaces the one-way probe frame with a typed frame. Node A is now the
coordinator: for each rate/power sample it sends an `AB` probe and waits up to
120 ms for a matching `BA` reply. Node B queues valid probes outside the Wi-Fi
callback, applies the requested supported rate/power in a task, and returns the
same condition/sequence as a reply. Both directions log RSSI/noise metadata;
the coordinator logs reply count and timeout count per condition.

This does not create independent sensors or a calibrated reciprocal channel:
the measurements remain sequential and share one propagation environment. It
does make timing/direction disagreement observable, allowing a later quality
gate to reject decisions when a one-direction-only change is more plausibly
radio state or interference. Both ESP-IDF 5.4.2 images completed clean builds:
`build-reciprocal-a/link_margin_motion.bin` (0xb4110 bytes) and
`build-reciprocal-b/link_margin_motion.bin` (0xb3ff0 bytes), each fitting the
1 MiB application partition with 30% free. The deprecated public global
ESP-NOW rate API warning remains; no undocumented radio control is used.

Amendment, 2026-12-14: `idf.py flash` attempted an unnecessary CMake
regeneration and failed before writing either board because the old generated
role sdkconfig omitted `CONFIG_ESP_REV_MIN_FULL`. The already-built binaries
were instead flashed with the ESP-IDF Python environment's `esptool` command,
using the exact bootloader, partition-table, flash mode, frequency, size, and
addresses printed by the successful builds. Hash verification succeeded for
both Node A and Node B. This was a build-tool configuration issue, not a board
or serial failure.

#### EXP-002-A — Reciprocal protocol bring-up

Status: completed once; setup proof only. Date/time: 2026-12-14 23:31 EST
(2026-12-15 04:31 UTC). Objective: verify the freshly flashed reciprocal
protocol before recalibration. Configuration: `./tools/capture_exp001.sh
reciprocal-bringup 15`; it stopped the hub, captured both raw UART streams for
15 seconds, then restored and verified the hub active.

Result: 478 coordinator `TX,AB` records, 478 coordinator `RX,BA` records, 478
responder `RX,AB` records, and 478 responder `TX,BA` records. The sampled
condition/sequence keys match in both directions. A representative exchange
had the A transmit at 13,210,155 us and its B→A reception at 13,214,335 us,
roughly 4.18 ms later; this includes queueing and radio turnaround and is not a
range measurement. Raw files are local at
`data/EXP-001/reciprocal-bringup-20261215T043101Z/`. This validates protocol
operation, not drift rejection or movement sensing. Next action: add a
direction-aware V2 analysis path, then capture a new empty baseline.

### 2026-12-14 — AN-002 reciprocal direction-aware parser

Status: implemented and tested on EXP-002-A, not a motion evaluator. The new
`tools/analyze_reciprocal_v2.py` joins the four records for each
`(condition, sequence)`: A's `TX,AB`, B's `RX,AB`, B's `TX,BA`, and A's
`RX,BA`. It writes forward/reverse PDR, each direction's RSSI median/MAD,
common-mode RSSI, directional asymmetry, noise, and a bidirectional quality
gate. It does not label movement or emit a motion decision.

Python compilation and a run against EXP-002-A succeeded: 40 observed
conditions, all GOOD, mean A→B PDR 1.0, and mean B→A PDR 1.0. Example profile
condition 35 measured A→B RSSI -50 dBm, B→A RSSI -51 dBm, and asymmetry +1 dB.
These values are raw observability facts, not calibrated path loss or proof of
reciprocity. Next action: collect a fresh Revision C empty-training recording
before defining a baseline for common-mode or asymmetry features.

### 2026-12-16 — HUB-001 reciprocal telemetry configuration and USB outage

Status: hub parser configuration completed; V2 baseline blocked by missing
physical USB devices. A scheduled `v2-empty-train` capture did not open either
UART and produced no experiment data: `/dev/ttyUSB0` was absent at startup,
then a 30-second re-enumeration check confirmed both `/dev/ttyUSB0` and
`/dev/ttyUSB1` absent. `lsusb` showed no ESP32 CP2102 bridge. This is a
physical USB/power/cable/hub state, not a firmware or sampling result.

At the user's request, the Verdant hub at `/home/kali/verdant-cyberdeck` was
configured to parse reciprocal-v2 `TX,AB/BA` and `RX,AB/BA` rows as link-health
telemetry. It retains forward/reverse counts and receive RSSI/noise, labels the
dashboard state as uncalibrated reciprocal telemetry, and does not convert it
to CSI or a motion score. Python syntax and representative-line parsing passed.
`verdant-radar-web.service` was restarted, confirmed active, and confirmed
listening on TCP 8765. Next action: reconnect/power both ESP32 USB data paths;
then rerun the V2 empty baseline without changing firmware or analysis.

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

Amendment, 2026-12-11: a clean, serialized ESP-IDF 5.4.2 build of Revision B
for Node A completed successfully. `build-node-a/link_margin_motion.bin` was
0xb4060 bytes and fit the configured 1 MiB application partition with 30%
free. The build emitted the documented deprecation warning for
`esp_wifi_config_espnow_rate`; no other firmware error was reported. This is a
build fact only, not a flash, boot, radio, or movement-sensing result.

Amendment, 2026-12-11: the initial Node B build correctly rejected Revision B:
the disabled `CONFIG_LM_ROLE_TX` boolean is omitted from the receiver
sdkconfig, while the source incorrectly referenced it unconditionally. The
firmware now supplies a receiver-safe default of zero and compiles the
transmitter-only rate/power tables only for Node A. A subsequent clean Node B
ESP-IDF 5.4.2 build succeeded. `build-node-b/link_margin_motion.bin` was
0xb3250 bytes, fitting the same 1 MiB application partition with 30% free.
This verifies both configured images compile and link; it does not verify a
flash, boot, radio exchange, or sensing claim.

Amendment, 2026-12-11: this engineering session does not have the host serial
device nodes `/dev/ttyUSB0` or `/dev/ttyUSB1`, even though the boards were
previously identified from the Raspberry Pi host. Therefore no physical flash
was attempted here. The reproducible flash procedure is in `README.md`; it
requires stopping `verdant-radar-web.service` before port access and restarting
then checking that service after both monitors are closed.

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
