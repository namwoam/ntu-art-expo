# SolidWorks conventions for this build

Modelling guidance only — no 3D files are supplied, by request. The point of this
document is that if you follow it, changing one number propagates correctly instead
of leaving you with a model that silently disagrees with the drawings.

## Drive everything from one layout sketch

Do not start by modelling a bracket. Start with a **3D layout sketch** in a top-level
assembly that fixes only these: the two shoulder axis points, the upper-arm length, the
forearm length, and the fold direction. Every part then mates to that sketch.

The reason is defect 3. The bearing housing, the arm hub and the servo carrier all have
to stay coaxial. If each is modelled independently to a remembered dimension, they will
not be, and you will only find out after printing.

## Put the invariants in Equations, not in dimensions

`Tools > Equations`, as global variables:

```
"L_upper"    = 300
"L_fore"     = 300
"X_shoulder" = 248
"fold"       = asin ( "X_shoulder" / "L_fore" )      ' 55.758 deg
"R_sagittal" = "L_upper" + "L_fore" * cos ( "fold" ) ' 468.808
"H_stand"    = 1350
"H_seat"     = 1040
```

`fold` must be **derived**, never typed as 55.758. It is not an independent choice: it
is whatever angle brings the wrist from X = ±248 to X = 0. If you ever change the
shoulder separation, the fold and the swing radius have to follow, and an equation does
that for you. These five values also appear in `CLAUDE.md`, in `MotionCore.h` and in the
printed parts — they are the things that silently break clapping when they drift.

## Build the frames as Weldments

Use `Insert > Weldments > Structural Member` with a custom 20 × 20 profile for the
extrusion, and a Ø16 × 1 tube profile for the arm bones.

The payoff is the **cut list**: a weldment generates it automatically, and you can drop
it straight into a drawing view. That is the same table as sheet 3, so the two cannot
drift apart. Modelling the frame as a pile of extruded boxes throws that away.

## Use Configurations for standing vs seated

The two robots differ only in spine length and what is under them. Make that a
configuration of one assembly driven by a design table, not two separate files. Three
robots, two configurations, one source of truth.

## Print clearances

Model the clearance in, rather than relying on the slicer:

| Feature | Nominal | Model as |
|---|---|---|
| 608 bearing pocket | Ø22.0 | **Ø22.2** |
| Ø8 axle bore | Ø8.0 | **Ø8.2** |
| Ø16 tube clamp | Ø16.0 | **Ø16.2** |
| STS3215 body window | 45.2 × 24.7 | **45.4 × 24.9** |
| Oldham disc slot | nominal | **+0.3 on width** |

These are starting allowances for PETG at 0.2 mm layers, not verified fits. Print one
of each and measure before committing to a batch — printer and filament both move these.

## Check the motion, not just the shape

Run an interference check and a Motion Study for three specific cases. Each has already
bitten this design once:

1. **Clap close.** The palms must meet through glove padding, not collide. The digital
   clearance at the close pose is 0.066 mm, which is a pose marker, not a tolerance.
2. **Raise to +78°.** The forearm must clear the head shell and, on the seated robots,
   the chair back.
3. **Oldham at maximum offset.** The floating disc must not walk out of its slots at the
   worst misalignment your print tolerances allow.

## Do not model these

Download the supplier models for the STS3215 and the 608 bearing. Time spent redrawing a
bearing is time not spent checking that your bracket fits it. Likewise, never model or
print a servo spline or a load-bearing axle — both are bought parts.

## Export

STL: quality **Fine**, custom deviation **0.02 mm**, angle **5°**, and confirm the export
unit is millimetres. STL carries no unit information, so a millimetre model exported as
metres imports 1000× wrong and looks superficially plausible in the slicer.
