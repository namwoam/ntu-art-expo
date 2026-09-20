# Printable prototype parts

> **The STL, 3MF, `.blend` and `print_manifest.json` in this folder are STALE.**
> They were exported from the previous DS3218 / single-bearing mechanism.
> `scripts/robotic_audience/build_print_parts.py` has since been rewritten for the
> STS3215, the twin-bearing straddle and the Oldham coupling, but **it has not been
> run** — the machine it was edited on had no Blender install. Regenerate before
> printing anything:
>
> ```sh
> blender --background --factory-startup --python scripts/robotic_audience/build_print_parts.py
> ```
>
> A Blender-free dry run confirms the part definitions execute and that ids,
> quantities and notes are consistent, but says nothing about the geometry:
>
> ```sh
> python scripts/robotic_audience/check_print_parts_dryrun.py
> ```

Open [the native print model](robotic_audience_print_parts.blend) once it is
regenerated. `SCENE_PRINT_OVERVIEW_MM` separates the parts for inspection;
`SCENE_PRINT_PARTS_MM` keeps editable Boolean solids at their functional origins.
**Import as millimetres** — 3MF stores units, STL does not.

| Part | Per robot | For three | Function |
|---|---:|---:|---|
| P01 | 2 | 6 | 2020 crossbar clamp + STS3215 carrier |
| P02 | 2 | 6 | Twin 608 straddle housing |
| P03 | 2 | 6 | Axle clamp + Ø16 tube socket |
| P04 | 4 | 12 | Fixed 55.758° elbow splints |
| P05 | 2 | 6 | Glove wrist socket |
| P06 | 3 | 9 | 2020 cable clips |
| P07 | 1 | 3 | Board enclosure |
| P08 | 1 | 3 | Enclosure lid |
| P09 | 2 | 6 | Fixed reverse wrist bracket |
| P10A/B/C | 2 each | 6 each | Oldham coupling: servo hub, floating disc, axle hub |
| P11 | 2 | 6 | Counterbalance spring hook |
| P12 | 2 | 6 | Thigh platform bracket (seated robots) |

**87 pieces for three robots.**

## What changed and why

Three of the six defects in [`CLAUDE.md`](../../CLAUDE.md) land here:

- **Defect 3 — the shoulder axle destroyed the gearbox.** The old P02 held one 608
  and rigidly coupled the servo horn, the axle and the bearing. Print tolerance
  guarantees misalignment, and the gearbox absorbs it. Now two 608s on 44 mm
  centres straddle P03 and carry all bending, and the new **P10A/B/C Oldham
  coupling** is the only path from servo to axle — so the servo transmits torque
  and nothing else.
- **Defect 1 — the counterbalance had no parameters.** **P11** is new. It saddles a
  2020 anchor post 85 mm above the shoulder axis and takes the spring eye.
- **Defect 4 — the chair recess was unreachable.** **P12** is new. The hand bottoms
  out 121 mm above the seat at any elevation, so the platform comes up to meet it
  instead of the seat being cut away.

Also: the P01 servo window is now **45.4 × 24.9** for the STS3215 (45.2 × 24.7 × 35).
The old 41 × 21 window physically cannot take this servo. Arm interfaces changed
from rectangular sockets to **Ø16.2 bores** for aluminium tube, and P01/P06 clamp
2020 rather than 25 mm PVC.

## Printing

Start with PETG, 0.2 mm layers, five perimeters, 40% gyroid, flat as exported.
These are starting settings, not verified strength ratings.

**Print one shoulder set first** — P01, P02, P03, P10A/B/C — and check the
45.4 × 24.9 servo window against the real servo, the 22.2 mm bearing pockets, the
8.2 mm axle clamp, and that the Oldham disc floats without falling out. Only then
print the batch.

Purchased hardware: six STS3215 servos with metal horns, **twelve** 608 bearings,
six 8 mm steel axles, six extension springs, M3/M4 fasteners, cable glands and EVA
padding. Do not print load-bearing axles or servo splines.

See [assembly notes](../design/BUILD_NOTES.md) and, for the current geometry,
[fabrication sheet 2](../fabrication/sheet2_arm_mechanism.svg).

## Not yet verified

Printed strength, fatigue, bearing fit, servo fit, Oldham float, spring preload and
operating temperature all remain to be measured on a physical prototype.
