# Link-margin motion experiment

ESP-IDF 5.4.2 firmware for the two identified ESP32-D0WD-V3 boards. This is
not CSI: Node A repeatedly probes Node B through a 4x4 grid of ESP-NOW PHY
rates and TX-power limits. Node B logs decoded-frame condition, sequence,
RSSI, and noise floor; Node A logs send requests and MAC delivery callbacks.

Build Node A, then Node B (stop the cyberdeck service while flashing because
it owns both ports):

~~~sh
sudo systemctl stop verdant-radar-web.service
source /home/kali/esp/esp-idf-v5.4.2/export.sh
cd /home/kali/esp32-link-margin-motion
idf.py -B build-a -D SDKCONFIG=sdkconfig.node_a -D SDKCONFIG_DEFAULTS='sdkconfig.defaults;sdkconfig.node_a.defaults' build
idf.py -B build-a -p /dev/ttyUSB0 flash monitor
~~~

Exit monitor with Ctrl-], then:

~~~sh
idf.py -B build-b -D SDKCONFIG=sdkconfig.node_b -D SDKCONFIG_DEFAULTS='sdkconfig.defaults;sdkconfig.node_b.defaults' build
idf.py -B build-b -p /dev/ttyUSB1 flash monitor
sudo systemctl start verdant-radar-web.service
sudo systemctl is-active --quiet verdant-radar-web.service && echo "hub running"
~~~

Always run the final two commands after exiting Node B's monitor, including if
one flash fails. They return the serial ports to the cyberdeck hub and verify
that it restarted.

Both role-specific images compile and link cleanly with ESP-IDF 5.4.2. A
15-second physical bring-up capture produced 412 matching ESP-NOW TX/RX records
with zero send errors. That proves the link and logging path only; it is not a
movement-sensing result.

## Repeatable EXP-001 capture

`tools/capture_exp001.sh` stops the hub, captures both UARTs at 115200 baud for
one labeled interval, records provenance, and restarts/verifies the hub even
if the capture is interrupted. It requires passwordless `sudo` for the existing
service controls. Start each run only after the specified condition is true:

~~~sh
cd /home/kali/esp32-link-margin-motion
./tools/capture_exp001.sh empty-train 300
./tools/capture_exp001.sh moving-held-out 300
./tools/capture_exp001.sh empty-held-out 300
./tools/capture_exp001.sh traffic-control 300
~~~

For `empty-train` and `empty-held-out`, keep people and moving machinery out of
the intended sensing area. During `moving-held-out`, one person crosses the
same planned path once every 20 seconds and records the crossing times. During
`traffic-control`, keep the area empty while generating ordinary Wi-Fi traffic.
Do not tune thresholds using the held-out runs. Raw recordings remain local
under `data/EXP-001/` and are intentionally excluded from Git.
