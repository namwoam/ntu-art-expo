# CLAUDE.md

Guidance for Claude Code when working in this repository.

## Two separate projects live here — do not mix them up

| | AFTERIMAGE (older) | 未來校友演講 · Robotic audience (current) |
|---|---|---|
| Location | repo root | `robotic_audience/` |
| Room | **2.8 × 2.4 × 2.8 m** (this is what `spec.txt` describes) | **3.000 × 3.000 × 3.000 m** |
| Scene | `AFTERIMAGE_Exhibition.blend` | `robotic_audience/robotic_audience_installation.blend` |
| Builders | `scripts/*.py` | `scripts/robotic_audience/*.py` |

`spec.txt` belongs to AFTERIMAGE only. It is **not** a conflicting spec for the robotic audience — that mistake has been made before. Unless told otherwise, "the project" means the robotic audience.

## Source of truth

`robotic_audience_blender_design_brief.md` (Traditional Chinese) is authoritative, **and its §15 revision list overrides anything earlier in the same document that conflicts**. Several §15 items reverse the original text — e.g. §3.3 says the left arm is fixed to the lap, but §15 item 7 supersedes it with two powered shoulders per robot and real clapping. Always read §15 before trusting an earlier section.

## Layout

```
robotic_audience/
  design/BUILD_NOTES.md      fabrication + assembly, geometry table
  arduino/                   Mega 2560 firmware (robotic_audience.ino + MotionCore.h)
  circuit/                   native KiCad: interface board + harness schematic, BOM
  printing/                  9 printable parts, STL + 3MF + editable .blend
  validation/                JSON reports from the audit scripts
scripts/robotic_audience/    Blender builders, auditors, renderers, encoders
```

## Commands

READMEs use macOS Blender paths; on Windows substitute your `blender.exe`. Run from the repo root.

```sh
# Rebuild the installation scene from source (REPLACES the .blend — copy manual edits out first)
blender --background --factory-startup --python scripts/robotic_audience/build_scene.py

# Stills / animation / participant-POV animation
blender --background robotic_audience/robotic_audience_installation.blend --python scripts/robotic_audience/render_final_stills.py
blender --background robotic_audience/robotic_audience_installation.blend --python scripts/robotic_audience/render_animation.py
blender --background robotic_audience/robotic_audience_installation.blend --python scripts/robotic_audience/render_animation_pov.py
python3 scripts/robotic_audience/encode_animation_pov.py

# Firmware
arduino-cli compile --fqbn arduino:avr:mega --output-dir robotic_audience/arduino/compiled robotic_audience/arduino/robotic_audience

# Host console (needs pyserial); --dry-run works without hardware
python3 robotic_audience/arduino/host_console.py --dry-run
```

Behavioural firmware tests: `scripts/robotic_audience/test_motion.cpp` (all layouts, timing, limits, 140 clap-interruption cases).

Blender 5.2 or newer. Every builder must run in a **fresh** Blender process.

## Invariants

These constants are duplicated across the Blender scene, the firmware and the printed parts. Changing one without the others silently breaks clapping.

| Quantity | Value | Where |
|---|---|---|
| Shoulder axes | local X = ±0.248 m, Y = −0.070 m | `BUILD_NOTES.md` |
| Shoulder height | **1.35 m standing** (corrected from 1.47), 1.04 m seated | `fabrication/sheet1` |
| Upper / forearm | 300 / 300 mm | `BUILD_NOTES.md` |
| Fixed elbow | 55.758° inward = `asin(248/300)` | brief §15.7 |
| Wrist arc radius | 0.468808 m, both wrists on **X = 0** | brief §15.7 |
| Control → elevation | `elevation = 2 * control − 90`, control clamped 5…85 → ±80° | `MotionCore.h` |
| Rest / clap poses | R=12 L=6 rest; open R=54 L=36; close R=45.95 L=44.05 | `MotionCore.h` |

Rotation is about local X, so **rotating the arm never changes its X coordinate** — both palms sit permanently on the centreline and the whole arm can be modelled as a 2D linkage in YZ plus a constant X offset.

## Conventions

- Blender datablocks use UPPER_SNAKE_CASE; never leave `Cube.001`-style defaults.
- Units: **metres** for installation coordinates (Z up, podium at +Y, entrance at −Y); **millimetres** for printing and STL/3MF. STL carries no units — import as mm.
- Commit messages are Conventional Commits (`feat(scope):`, `chore(delivery):`).
- Builders regenerate their outputs. Generated `.blend`, renders, STL/3MF and `validation/*.json` are committed artefacts — rebuilding overwrites them.

## Status: nothing has been physically built

All validation is digital. DRC/ERC pass, the firmware compiles, geometry audits pass — but no PCB has been fabricated, no firmware uploaded, and no arm assembled. `validation/*.json` certifies mesh topology and connectivity, **not** structural load, thermal duty, accessibility or electrical construction. Do not describe these reports as hardware verification.

## Mechatronics: decisions and known defects (2026-09)

Implementation planning for the physical build found several defects in the LLM-generated design. **Do not follow `BUILD_NOTES.md` or `bom_electrical.csv` literally on these points.**

Decisions: 6 axes (3 robots × 2 arms, real clapping); **Feetech STS3215** 12 V bus servo replacing the DS3218-class PWM servo in the BOM; direct drive first with a GT2 belt reduction as a later upgrade; arm bone in 16 × 1 mm aluminium tube; **2020 extrusion for all vertical spines** (25 mm PVC only for the shoulder crossbar and visible decorative structure). Budget NT$10,000, mechatronics only. One-evening exhibition run.

Known defects in the committed design:

1. **No torque basis.** The sizing case is `CLAP`, not the raise — during `MotionCore.h` `CLAP` both arms sit near horizontal (+2°…+18°) for ~2.3 s at maximum gravity moment, whereas `HOLD` at +80° is nearly unloaded. A 356 g arm with COM at 357 mm needs ≈14.7 kg·cm sustained; the BOM's DS3218 (≈18 kg·cm @ 6 V) would run at 82% stall. A cos θ-proportional counterbalance spring (anchor directly above the shoulder axis, k ≈ 173 N/m) is required, not optional — the brief's §3.4 elastic cord was never given parameters.
2. **Commanded motion exceeds any affordable servo.** `MotionCore.h:100` asks for 117° in 0.3 s (0.154 s/60°); DS3218 is 0.16 and STS3215 is 0.222 s/60° no-load. **Fixed, but 36 frames was not enough** — at 36 the middle segment still commands 0.231 s/60°, i.e. 96% of *no-load* speed from a loaded arm, and the segment split matters as much as the total. `RAISE` is now **46 frames with a flattened split**; the peak is 0.465 s/60°. Note `ANTICIPATE` dips the arm 2.5 control units first, so the real travel is 149°, not 144°. Check with `scripts/robotic_audience/check_raise_profile.py`.
3. **Rigid shoulder axle destroys the gearbox.** `BUILD_NOTES.md` steps 3–4 rigidly couple servo horn, 8 mm axle and 608 bearing; print tolerance guarantees misalignment and side-loads the gearbox. Fix: straddle the arm hub with **two** 608 bearings and insert a printed Oldham coupling to the servo, so the servo carries torque only.
4. **The chair's U recess is unreachable.** `BUILD_NOTES.md` specifies a 130 × 235 mm front recess "for resting fingers", but the hand bottoms out at Z = 1040 − 468.8 = 571 mm against a 450 mm seat — 121 mm short, at any elevation. Add an EVA thigh platform at Z ≈ 570 and reuse the recess for cable egress.
5. **25 mm PVC spine is too flexible.** Both arms at horizontal apply ≈2.5 N·m; a 590 mm PVC spine deflects ≈16 mm and visibly wobbles during clapping. Hence 2020 for spines.
6. **A01 anti-tip is overstated.** A free-standing robot on a 700 × 600 mm base at ~19 kg resists only ≈42 N (independently recomputed). The standing shoulder is now **1.35 m**, not 1.47 — 1.47 implies a 180 cm subject while the seated 1.04 m already matched 165 cm. `BUILD_NOTES.md` already disclaims that its ballast plate is not a verified anti-tip assembly — treat it as a circulation-design problem, not a ballast problem.
