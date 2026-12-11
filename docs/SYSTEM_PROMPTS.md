# System Design Prompts Archive

This archive preserves the direct prompts governing the sensing system. Spelling
and obvious grammatical errors have been corrected; requirements and intent are
otherwise retained. Operational terminal exchanges, repository-management
requests, and later excluded prompt classes are intentionally omitted.

## 1. Original system objective

Act as an RF engineer, embedded systems developer, and signal processing
researcher. Develop an original approach to detecting movement inside a lab
using two ESP32 devices. The goal is a new sensing concept, not a standard
Wi-Fi CSI motion detector repackaged with a different name.

Use established physics and actual hardware capabilities as the foundation, but
challenge conventional approaches. Explore active probing, role exchange,
supported transmission-parameter variation, and combinations of measurable
effects. Ask for exact ESP32 models, lab dimensions, and permitted additional
hardware before selecting a design.

Research existing ESP32 movement sensing methods and relevant research; identify
existing methods, limitations, and opportunities without claiming worldwide
novelty from a limited search. Develop at least five substantially different
concepts. For every concept, explain the physical effect, what the ESP32 can
observe, why motion changes it, failure modes, documented capability versus
assumption, and whether it survives feasibility review.

Reject concepts requiring inaccessible measurements, insufficient timing,
unavailable radio controls, or effects too weak to measure reliably. Select the
strongest defensible concept only after critique. Specify exactly what is new
and what is established.

Develop an implementable protocol and algorithm: device actions, sequence,
timing, calibration, processing, scoring, thresholds, interference recovery,
and communication-loss recovery. Include equations or pseudocode where useful.
Design the smallest decisive experiment, with expected observation, control,
success criterion, and falsification result. It must distinguish movement from
packet loss, drift, and interference.

Provide experimental firmware for both boards using verified APIs and a stated
ESP-IDF version, build/flash instructions, raw logging, and an empty-versus-
movement comparison. Identify uncompiled or untested code. After core evidence
supports the concept, add a local dashboard, configurable sensitivity,
connection health, recorded results, and only measured—not invented—accuracy.

## 2. Building-independent deployment requirement

Develop an original, physically defensible movement detection system using two
ESP32 devices that can be deployed and calibrated in different buildings. Treat
the lab as the first test site. Do not design around its dimensions or layout.

The core algorithm must not require building dimensions. It must adapt to room
size, layout, construction materials, placements, and optional placement
guidance. Establish coverage limits experimentally; do not claim that two nodes
cover a building without evidence.

Ask only for hardware information needed for feasibility, beginning with exact
ESP32 models and whether additional components are permitted. Do not let missing
building measurements prevent conceptual development.

Research official documentation and primary research. Separate a new name or
combination from a substantive technical contribution. For at least five
concepts, specify physical effect, actual observable, predicted static-versus-
motion difference, hardware/API support, interference and coverage limits,
original versus established parts, and a decisive falsification experiment.

Use rigorous critique. Do not invent capabilities, recover unmeasured
information with software, or conceal a blocking limitation. Select the
strongest testable candidate or state the smallest hardware change needed.

Develop local automatic baseline learning, noise estimation, sensitivity
scaling, guarded recalibration, and a separate sensing-quality indicator.
Sustained motion must not be silently absorbed into the baseline. Missing
evidence must be reported as unavailable sensing rather than no motion.

Start with raw capture and a simple established baseline. Keep exploratory and
held-out evaluation recordings separate. Test empty rooms, walking, small
motion, outside-area motion, fans, HVAC, doors, network traffic, connection
loss, multiple placements, and multiple buildings when available. Report only
measured detection rate, false alarms per hour, delay, and unavailable time.

## 3. Additional-hardware decision requirement

Treat two ESP32 devices as starting hardware, not an absolute restriction.
Determine whether they provide the physical measurements, sensitivity, timing
precision, and coverage required. When additional or different hardware is
necessary, select it and explain why.

For each recommended component, specify exact model, quantity, interface,
voltage requirements, approximate current price, purpose, and whether it is
essential or optional. Explain the capability it adds and why the ESP32 cannot
adequately supply it. Prefer the lowest-cost configuration that can demonstrate
the concept. Continue the wiring plan, firmware, algorithm, and validation
procedure around the selected configuration. Clearly identify purchases and
physical tests requiring user participation.

## 4. Experimental-hardware risk requirement

Push the ESP32 hardware to its practical limits. Treat the boards as expendable
research hardware: board loss alone must not eliminate a promising experiment.

Investigate documented capability first, then experimental configurations,
low-level access, custom firmware, and operation beyond manufacturer
specifications only when there is a concrete technical reason. Distinguish
supported operation, undocumented behavior, and deliberate operation outside
specification. Do not invent register functions or assume inaccessible
measurements can be unlocked. Published operating limits are not automatically
physical limits, but evidence is required before exceeding them. Distinguish
temporary instability from permanent damage.

For every potentially damaging experiment, document the hypothesis, capability
tested, sensing benefit, exact configuration, equipment, measurements, likely
failure mechanism, components at risk, staged stress procedure, success/failure
criteria, and stopping criteria. Preserve firmware, configuration, and logs
before stress. Protect people, batteries, mains wiring, connected computers,
unrelated equipment, and radio users with isolation, current limiting, and RF
containment where appropriate.

## 5. Active research directions and execution requirements

Treat each direction as a hypothesis, not an established capability:

1. Make walls, ceilings, furniture, and objects part of the sensor by examining
   changes in overall propagation rather than only the direct path.
2. Verify supported variation of channel, timing, packet length, modulation,
   bandwidth, and transmit power; test whether comparisons improve sensing.
3. Alternate transmit/receive roles and evaluate paired observations against
   gain changes, oscillator drift, radio differences, and interference.
4. Test CSI, RSSI, reception statistics, and any other genuinely accessible
   measurement individually and in combination; do not assume independence.
5. Compare adaptive next-probe selection with a fixed protocol under equal
   airtime and energy budgets.
6. Learn the local environment without dimensions and test normalized features
   for transfer across buildings.
7. Build a quality indicator that reports blind spots, weak links, and missing
   packets separately from motion.
8. Evaluate antenna orientation, polarization, spacing, switching, inexpensive
   antenna diversity, and compatibility before proposing wiring.
9. Evaluate a reference path, antenna, or sensor for separating drift and
   interference from environmental motion; state its assumptions and whether
   its benefit justifies its cost and complexity.
10. Consider hybrid sensing if RF is insufficient, comparing cost, coverage,
    placement, and limitations.
11. Identify the actual bottleneck before stressing hardware. Overclocking or
    electrical stress requires a measurable sensing rationale.
12. Change one factor at a time with controls for temperature, supply stability,
    traffic, and resets.

Maintain a capability table. Rank concepts by plausibility, benefit, effort,
cost, and speed of decisive testing. Preserve raw data. Remove features
individually to test their contribution. Keep an experiment log with
hypothesis, configuration, observation, conclusion, and next decision.
Establish milestones: hardware access, repeatable data, movement-related
effect, baseline improvement, and transfer to another environment. Every
milestone needs a concrete deliverable.

Only after the central hypothesis is supported by physical tests, develop
automatic startup, saved configuration, connection recovery, a local dashboard,
and timestamped event logs.

Define intended coverage explicitly. Adaptability does not mean two nodes cover
every room or floor; determine when additional nodes are necessary and propose
placement. Pursue originality in protocol, physical arrangement, adaptation, or
inference, but let experimental evidence decide.

## 6. Engineering-logbook requirement

Maintain a complete readable engineering logbook throughout the project,
updating it after every meaningful design decision, experiment, code change,
failure, or discovery. Include objective, constraints, accepted hardware risks,
inventory, wiring, research sources, capabilities, concepts, experiments,
firmware/algorithm development, findings, unresolved questions, and next
experiments.

Every experiment must have a unique ID, date/time, objective, testable
hypothesis, hardware, firmware/configuration, wiring, placement, environmental
conditions, settings, controls, predetermined criteria, measurements,
observations, damage, data/code/drawing references, interpretation,
limitations, alternatives, and next action. Distinguish proposed, attempted,
completed, and independently reproduced work. Never invent measurements.

Keep a current-status page at the beginning, preserve failed and superseded
work, correct prior conclusions by dated amendments, and place lengthy code and
raw data in supporting files.

## 7. Drawings and build-documentation requirement

Maintain schematics, wiring diagrams, technical drawings, printable build
sheets, and editable sources with the logbook. Provide revision-controlled
system diagrams, electrical schematics, wiring drawings with verified pin
assignments and voltage levels, dimensioned mechanical drawings, placement and
experiment diagrams, signal-processing flowcharts, and plots of actual data.

Every drawing needs a title, drawing number, revision, date, legend, and
associated experiment or hardware version. Mark preliminary work clearly. Do
not present a conceptual drawing as a verified schematic or fabrication-ready
document. Before marking a drawing ready to build, verify electrical
connections, voltages, dimensions, component orientation, and bill-of-material
agreement. Preserve prior revisions in the drawing register.
