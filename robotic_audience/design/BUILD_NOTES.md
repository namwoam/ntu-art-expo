> **Superseded in places.** This file documents the Blender art proposal. For
> anything you are going to cut, print or wire, use
> [`../fabrication/`](../fabrication/README.md) and the six corrections in
> [`CLAUDE.md`](../../CLAUDE.md). Points corrected below are marked inline.

# Fabrication and assembly notes

Use the brief's final §15 revisions and the main three-person scene. Installation coordinates are metres, Z up, podium at +Y and entrance at −Y. Printing coordinates and STL / 3MF files are millimetres.

| Assembly | Current geometry |
|---|---|
| Room | 3.000 × 3.000 × 3.000 m internal design envelope |
| Open corner | Former transparent L and all support posts/rails removed; left side X=−1.5, Y=−1.5…0 has a 1.5 m opening |
| Entrance | Entire −Y boundary, X=−1.5…1.5; nominal 3 m width, with no glass or perimeter frame |
| Other enclosure | Full +Y wall behind the podium, left +Y half, right wall and ceiling: white painted sheet exterior, charcoal interior; no concrete finish |
| A01, standing | (0, −1.04, 0), yaw +14°, shoulder axis **Z=1.35 m** (was 1.47) |
| A02, seated | (−0.61, −0.30, 0), yaw −11°, shoulder axis Z=1.04 m |
| B01, seated | (+0.61, −0.30, 0), yaw +7°, shoulder axis Z=1.04 m |
| Podium | Centre (−0.17, 1.045), operator side faces the participant at +Y |
| Shoulder axes | Local X=±0.248, Y=−0.070; one active rotation axis per shoulder |
| Upper / forearm | 300 / 300 mm; fixed inward elbow 55.758° |
| Wrist | Fixed reverse 55.758° alignment; gloves share a sagittal clap arc |
| Seated chair | 440 × 440 mm seat with 130 × 235 mm central front U recess for resting fingers |

The modified seats are robot supports, not visitor seating. Round and cover the U recess edges. Preserve the supporting chair frame and verify it against the actual salvaged chair before cutting.

## Shoulder module

1. Measure the purchased positional servo, its lug pattern, spline and shaft offset. The printable carrier now has a **45.4 × 24.9 mm** opening for the Feetech STS3215 (45.2 × 24.7 × 35). The old 41 × 21 opening fits a DS3218 only.
2. Clamp P01 to the 25 mm PVC shoulder bar and fit the servo using the lug slots. Use the supplied metal horn or a compatible metal horn; the servo spline is not printed.
3. **Corrected (defect 3):** fit **two** purchased 608 bearings on 44 mm centres in P02, straddling the arm hub, plus an 8 mm steel axle. The pair carries all arm bending. Drive the axle through the **P10A/B/C Oldham coupling**, never rigidly from the servo horn — a rigid coupling side-loads the gearbox, and print tolerance guarantees the misalignment that does it.
4. Clamp P03 to the axle, connect it to the metal horn adapter, and fasten the lightweight upper arm. Verify coaxial alignment without servo power before tightening.
5. Sandwich each elbow with two P04 splints. Mount P05 and P09 at the wrist and sew on padded cotton gloves. Mirror the fixed joints for the opposite side.
6. Route each cable with a service loop around its shoulder axis. Fit passive elastic counterbalance only after measuring the actual arm weight; preload is not determined by the render.

Control calibration uses `physical_elevation_deg = 2 * control - 90`. Right rest is 12 (−66°), left park is 6 (−78°). Clap open is R=54 / L=36, close is R=45.95 / L=44.05. Nominal digital palm clearance at close is approximately 0.066 mm; this indicates the intended contact pose, not a production tolerance. Adjust padding and calibration on one prototype before fitting all six servos.

## Standing support

Superseded for the physical build: A01 now uses a 700 × 600 mm 2020 base frame, twin 2020 uprights 160 mm apart with a diagonal brace, and a 15 kg ballast block. Computed overturn resistance is 42 N ≈ 4.3 kgf. These are concept dimensions; upright section thickness, joints, anchors and tipping margin require the fabricator's load design. A digitally heavy base is not a verified anti-tip assembly. Keep the support concealed within the gown and fix the local branch enclosure to the frame.

## Electrical installation

The central controller and purchased enclosed PSU occupy the podium service cavity. Check their real sizes, ventilation and access before fabricating the podium. The low floor cover routes cables from the right-side trunk to the podium. Local printed branch boxes attach to chairs or the standing frame; they are not freestanding floor props.

See [the circuit guide](../circuit/README.md) for the separate six-branch motor supply and low-current interface board. Keep mains equipment inside its purchased enclosure. The physical disconnect opens motor power and its auxiliary loop tells the firmware to disarm. Firmware detachment alone is not motor power isolation.

## Lighting and playback

The overhead three-sector light follows the three right shoulders in Blender. The resistance scene has separate red lighting and emissive materials. Physical fixtures need independent venue control and overhead rigging details. The visualization's haze is a rendering effect, not a requirement to use theatrical smoke.

The 360-frame, 30 fps scene demonstrates anticipation, staggered raising, holding, tremble, dropping and two claps. Blender head yaw is a visual action; the supplied six-servo firmware drives shoulders only. Identity recognition, speech generation and keyword classification run on the installation host, outside this hardware prototype.

See `validation/scene_geometry_audit.json` and `validation/motion_clearance.json` for measured digital bounds and sampled intersections. They do not certify site accessibility, continuous motion clearance, structural loading or electrical construction.
