# Printable prototype parts

Open [the native print model](robotic_audience_print_parts.blend). `SCENE_PRINT_OVERVIEW_MM` separates all nine parts for inspection; `SCENE_PRINT_PARTS_MM` keeps editable Boolean solids at their functional origins. Hidden operands remain available for changing fits.

Each part is exported in [STL](stl/) and [3MF](3mf/). **Import as millimetres.** 3MF stores the units explicitly; STL does not. All nine evaluated exports are watertight, single-component meshes with positive volume. [The manifest](print_manifest.json) records dimensions, quantities, topology and hashes.

| Part | Per robot | Primary three | Function |
|---|---:|---:|---|
| P01 | 2 | 6 | Servo / PVC carrier |
| P02 | 2 | 6 | External bearing bridge |
| P03 | 2 | 6 | Steel axle / upper-arm clamp |
| P04 | 4 | 12 | Fixed elbow sandwich plates |
| P05 | 2 | 6 | Glove wrist socket |
| P06 | 3 | 9 | Cable clips |
| P07 | 1 | 3 | Frame-mounted branch enclosure |
| P08 | 1 | 3 | Branch enclosure lid |
| P09 | 2 | 6 | Fixed reverse wrist bracket |

Start with PETG, 0.2 mm layers, five perimeters and 40% gyroid, flat as exported. These are starting settings for the prototype, not verified strength ratings. Print one shoulder set first; check the 25.4 mm PVC bore, 22.2 mm bearing pocket, 8.2 mm axle clamp and measured servo lug/shaft position before a batch.

Purchased hardware includes six positional servos with compatible metal horns, six 608 bearings, six 8 mm steel axles, metal horn adapters, M3 through fasteners, M4 carrier bolts/spacers, washers, cable glands, strain relief and cotton/foam glove padding. Fastener lengths depend on the selected servo and actual arm material. Do not print load-bearing axles or servo splines. Refer to [assembly notes](../design/BUILD_NOTES.md) and [the mechanism diagram](../design/mechanism_layout.svg).

Builder: `../../scripts/robotic_audience/build_print_parts.py`, run in a fresh Blender process. Printed strength, fatigue, bearing fit, servo fit and operating temperature remain to be measured.
