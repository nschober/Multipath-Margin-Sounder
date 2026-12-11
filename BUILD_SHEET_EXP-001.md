# Build Sheet — EXP-001 raw link-margin capture

Revision A, 2026-12-11. Preliminary. This sheet is not a coverage guarantee.

## Materials

| Quantity | Item | Requirement |
|---:|---|---|
| 2 | Existing ESP32-D0WD-V3 boards | H-01 and H-02; USB-connected |
| 2 | USB data cables | Existing CP2102 ports; do not use charge-only cables |
| 1 | Raspberry Pi host | ESP-IDF 5.4.2 installed |
| 2 | Stable nonmetallic supports | Keep board orientation fixed within a trial |

No GPIO-to-GPIO wiring exists in revision A. Do not connect ESP32 GPIO pins to
each other. The only host connection is each board's normal USB cable.

## Before flashing

1. Save any existing firmware/logs that must be retained.
2. Stop the service that owns both serial ports:
   sudo systemctl stop verdant-radar-web.service
3. Confirm both ports are free:
   sudo fuser -v /dev/ttyUSB0 /dev/ttyUSB1
4. Record board orientation, approximate separation, height, channel, and
   nearby moving objects in the EXP-001 manifest. These are experimental
   metadata, not inputs to the algorithm.

## Flash and capture

1. Build Node A with sdkconfig.node_a.defaults and flash ttyUSB0.
2. Build Node B with sdkconfig.node_b.defaults and flash ttyUSB1.
3. Capture both UART streams into separate timestamped files.
4. Run the empty, moving, empty, and interference-control trials without
   moving the boards.
5. Restore the cyberdeck service after capture:
   sudo systemctl start verdant-radar-web.service

## Stop conditions

Stop immediately for hot boards, unstable USB power, repeated resets, corrupted
serial output, unexpected RF interference complaints, or loss of control of
the test area. These are quality/safety failures, not negative movement data.
