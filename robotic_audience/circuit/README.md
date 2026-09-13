# Native KiCad electronics

Open [interface_board.kicad_pro](interface_board.kicad_pro) and [the routed PCB](interface_board.kicad_pcb) for the interface board. Open [robotic_audience.kicad_pro](robotic_audience.kicad_pro) and [the harness schematic](robotic_audience.kicad_sch) for system wiring. Project-local symbol/footprint libraries and STEP models are included.

The 100 × 66 mm, two-layer board carries eight low-current PWM signals, microphone wiring, the STOP auxiliary loop and an ARM button. **Six channels are active for three robots; two are spare. Motor power does not pass through this PCB.** JOUT is an eight-pin signal-only header; it is not a bank of three-pin servo power connectors.

The [oblique](render_pcb_kicad_3d.png) and [top](render_pcb_kicad_top.png) images were rendered by KiCad 10.0.6. [Routing SVG](pcb_routing_kicad.svg) and [schematic PDF](wiring_schematic_kicad.pdf) are native KiCad exports. The board passed DRC with zero violations and zero unconnected items; the harness passed ERC with zero violations. Reports are in `../validation/`. These checks establish digital connectivity, not fabricated hardware performance.

| Robot / arm | Mega pin | JCTRL pin | JOUT pin | Harness connector |
|---|---:|---:|---:|---|
| A01 right | D2 | 1 | 1 | J1 pin 3 |
| A01 left | D3 | 3 | 2 | J2 pin 3 |
| A02 right | D4 | 5 | 3 | J3 pin 3 |
| A02 left | D5 | 7 | 4 | J4 pin 3 |
| B01 right | D6 | 9 | 5 | J5 pin 3 |
| B01 left | D7 | 11 | 6 | J6 pin 3 |
| Spare right / left | D8 / D9 | 13 / 15 | 7 / 8 | Unused in primary layout |

JCTRL pins 2/4 are GND, 6 is USB-derived logic 5 V, 8 is D22 STOP_NC, 10 is D23 ARM_N, 12 is A0 MIC_OUT; 14/16 are unconnected. JMIC is GND / 5 V / OUT. JSTOP accepts a dry RUN-closed auxiliary contact and ground. JARM accepts a normally open button and ground. Verify pin 1 and connector orientation against the native board before making cables.

Each external servo connector is 1=GND, 2=fused 6 V, 3=PWM. The board's R1–R6 are the same six 1 kΩ signal resistors shown in the harness; do not install a second set in series. R7/R8 serve the spare channels. Board CLOG1/CLOG2 are separate 100 nF / 10 µF logic bypass capacitors; the harness C1–C12 are local motor bypass components.

## Power and integration

Use the [electrical BOM](bom_electrical.csv), [servo map](servo_pin_map.csv) and [wire list](wiring_harness.csv). The design basis is six 2.2 A nominal stall loads (13.2 A total), with a regulated 6 V / 25 A supply, a covered 25 A main fuse, a maintained ≥30 A DC load-break disconnect and individual T3 A branch fuses. Actual purchased servo current, fuse behavior and cable voltage drop must be measured together. The BOM's servo is a **270° positional** DS3218-class unit, not a continuous-rotation servo.

Run dedicated paired motor supply/return wiring to the PSU star. Branches are specified as 18 AWG with a maximum 4.5 m one-way length; shorten where possible and validate loaded voltage at the far connector. Give PWM a nearby reference ground. USB powers Mega logic; never connect the motor 6 V rail to the board's 5 V or VIN.

The disconnect must interrupt motor power independently of the MCU. Its mechanically linked RUN-closed auxiliary contact goes to D22; opening the loop also detaches PWM. A small low-current mushroom switch cannot directly switch the full motor bus. ARM requires a held local button plus an explicit host command and stored channel calibration.

The four-robot comparison uses all eight PCB channels. The six-robot comparison needs twelve channels and an additional interface/harness; the supplied eight-channel board alone is insufficient. Red/orange artwork lighting uses a separate venue lighting controller.

Sources used for the design basis: [DS3218 manufacturer datasheet](https://www.dsservo.com/d_file/DS3218%20datasheet.pdf), [Mega documentation](https://docs.arduino.cc/hardware/mega-2560), [Arduino servo power guidance](https://support.arduino.cc/hc/en-us/articles/360017053760-Troubleshoot-servo-motors), [MAX4466 module](https://www.adafruit.com/product/1063). Generic KiCad component models retain their attribution and library license in [models/NOTICE.md](models/NOTICE.md).
