# Physical build · NT$10,000 mechatronics

Shop drawings, budget and CAD conventions for actually building the three robotic
audience members. This folder is **not** the Blender art proposal — that lives in
[`../`](../README.md) and stays unchanged. Where the two disagree, this folder wins
for anything you are going to cut, print or wire.

Read [`CLAUDE.md`](../../CLAUDE.md) first: it lists the six defects found in the
LLM-generated design and tells you not to follow `BUILD_NOTES.md` or
`bom_electrical.csv` literally. Everything here is built on that.

| Sheet | Covers |
|---|---|
| [1 · General arrangement](sheet1_general_arrangement.svg) | Standing and seated elevations, floor plan, hand/seat clearance |
| [2 · Arm mechanism](sheet2_arm_mechanism.svg) | Fold geometry, swing arc, control scale, counterbalance, assembly order |
| [3 · Frame and cut list](sheet3_frame_and_cutlist.svg) | 2020 frames, **saw-ready cut list**, standing stability |
| [4 · Electrical](sheet4_electrical.svg) | Power tree, half-duplex bus, pin map, commissioning order |

Regenerate and check them with:

```sh
python scripts/robotic_audience/build_fabrication_drawings.py
python scripts/robotic_audience/check_fabrication_drawings.py
```

The generator holds the geometry as constants and asserts the invariants before it
draws anything, so a bad edit fails loudly instead of producing a plausible wrong
drawing. The checker verifies every element lands on the canvas and that each sheet
still states the numbers the mechanism depends on.

## What changed from the art proposal

| | Art proposal | This build | Why |
|---|---|---|---|
| Standing shoulder | 1470 | **1350** | 1470 is a 180 cm subject; the seated 1040 was already 165 cm |
| Servo | DS3218-class PWM | **Feetech STS3215**, 12 V bus | 30 kg·cm, position feedback, and the clap duty needs the headroom |
| Carrier window | 41 × 21 | **45.4 × 24.9** | STS3215 is 45.2 × 24.7 × 35 and does not fit the old window |
| Shoulder bearing | one 608 | **two 608 + Oldham coupling** | a rigid axle side-loads the gearbox (defect 3) |
| Counterbalance | "elastic cord", no parameters | **k ≈ 173 N/m, a = b = 85** | mandatory, not optional (defect 1) |
| Spine | 25 mm PVC | **2020 extrusion** | PVC deflects ~14 mm under two horizontal arms (defect 5) |
| Arm bone | unspecified | **Ø16 × 1 aluminium tube** | keeps the arm at ~356 g so the spring and servo are sized sanely |
| Chair | 130 × 235 U recess | **P12 thigh platform at 571** | the recess was never reachable — the hand stops 121 mm above the seat (defect 4) |
| Controller | 1 × Mega + custom PCB | **3 × ATmega32U4**, one per robot | no PCB to fabricate, and the bus needs a free `Serial1` |

## Budget

[`bom_budget.csv`](bom_budget.csv) totals **NT$9,457**, leaving NT$543 against the
NT$10,000 budget. It assumes you already own the 2020 extrusion, the chairs, the
printer and the host laptop.

The servo line is 34% of the budget and the only real risk: NT$530 each assumes
USD 14.99 at 5+ quantity plus freight. **Confirm the landed price before committing.**
If it lands above about NT$620 each, cut in this order: the WS2812B lighting, then the
PVC decorative crossbar, then drop to PLA filament. Do not economise on the springs
or the bearings — those are load path.

## Build order

Do not buy six of anything until one shoulder works.

1. **Buy one servo.** Measure it against the 45.4 × 24.9 window and the lug pattern
   before printing a batch. The published envelope is not a substitute for calipers.
2. **Print one shoulder set** — P01, P02, P03, P10a/b/c — and check the 22.2 mm bearing
   pockets, the 8.2 mm axle clamp and the Oldham disc travel.
3. **Set the servo ID with only that servo on the bus.** Two servos sharing an ID collide
   and neither answers. Label each one physically.
4. **Bench the shoulder with no arm fitted.** Confirm the bus reads position back before
   anything can swing.
5. **Fit the arm, then the spring.** Measure the actual arm weight first; the 173 N/m
   figure comes from a 356 g arm with its centre of mass at 357 mm. If yours is heavier,
   rescale `k` so that `k·a·b = m·g·r` still holds.
6. **Only then run CLAP**, and put a finger on the servo case afterwards. CLAP is the
   thermal case, not the raise.

## What is not verified

Nothing here has been built. The drawings, the cut list and the budget are design
intent. In particular:

- **A01 will not resist a shove.** The computed overturn resistance is 41 N ≈ 4.2 kgf.
  That is a circulation problem, not a ballast problem — keep visitors 1.2 m clear or
  tether the frame. Do not leave it unattended near a crowd.
- Structural load, anchorage, conductor sizing, fault behaviour and enclosure ratings
  all need checking against the parts you actually buy.
- The counterbalance preload, glove contact angle, servo current and thermal duty must
  be measured on one prototype. No drawing can substitute for that.

## Sources

- [Feetech STS3215 product page](https://www.feetechrc.com/525603.html) — 45.2 × 24.7 × 35 mm, 30 kg·cm @ 12 V, 0.222 s/60°
- [Waveshare ST3215 wiki](https://www.waveshare.com/wiki/ST3215_Servo) — SCServo library, `Serial1` at 1 Mbps, half-duplex wiring
- [Feetech serial bus servo setup guide](https://www.hackster.io/ian-hong/feetech-serial-bus-servo-sts3215-setup-guide-fd16aa)
