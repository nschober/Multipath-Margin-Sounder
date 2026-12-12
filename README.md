# Link-margin motion experiment

ESP-IDF 5.4.2 firmware for the two identified ESP32-D0WD-V3 boards. This is
not CSI: Node A repeatedly probes Node B through a 4x4 grid of ESP-NOW PHY
rates and TX-power limits. Node B logs decoded-frame condition, sequence,
RSSI, and noise floor; Node A logs send requests and MAC delivery callbacks.

Build Node A, then Node B. Stop the cyberdeck service while flashing because it
owns both serial ports:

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
that it restarted. This repository session cannot flash the boards: its
sandbox does not expose `/dev/ttyUSB0` or `/dev/ttyUSB1`. The operator must run
the commands above on the Raspberry Pi host that owns those devices.

Both Revision B role-specific images compile and link cleanly with ESP-IDF
5.4.2; no firmware has been flashed or validated on physical hardware. Log five
minutes empty, five minutes with a person crossing the link once per 20 seconds,
and five minutes empty again. The hypothesis fails for a placement when its
profile-pattern changes cannot separate movement from both empty intervals and
an interference-only control.
