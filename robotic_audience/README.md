# 未來校友演講 · Robotic audience

Three mechanical audience members in a 3 × 3 × 3 m installation: one standing near the entrance, two seated farther forward, and a participant at the reversed podium. The latest design uses dark orange light, a suspended segmented fixture, bowed metal ribs, and an open corner behind the robot audience. The full 3 m entrance side (−Y) and the adjacent 1.5 m left-side segment are open. The former transparent panels and all their support frames are removed. Remaining exterior panels are smooth white. Curtains, side bar lighting, background and floor rings, plants, surface text, and freestanding floor equipment boxes are removed.

![Approved cutaway](render_presentation_cutaway.png)

**Building it physically?** Go to [`fabrication/`](fabrication/README.md) — shop drawings, a NT$10,000 BOM and the corrections to this proposal. This README describes the Blender art proposal.

The source of truth for the art proposal is [the design brief](../robotic_audience_blender_design_brief.md), including its final confirmed revisions in §15. Open [the editable installation](robotic_audience_installation.blend) in Blender 5.2 or newer. It opens on `SCENE_CINEMATIC`; no add-on is needed to view the saved scene.

| Output | File |
|---|---|
| Orange cinematic view | [PNG](render_installation_3.png) |
| Red resistance state | [PNG](render_resistance_red.png) |
| Architectural cutaway | [PNG](render_presentation_cutaway.png) |
| Participant perspective | [PNG](render_participant_pov.png) |
| Four / six audience comparisons | [Four](render_accessible_4.png) · [Six](render_installation_6.png) |
| Shoulder mechanism detail | [PNG](render_mechanism_closeup.png) |
| 12-second group motion, 1080p / 30 fps | [MP4](animation_group_raise.mp4) |
| Participant perspective, same 12-second motion, 1080p / 30 fps | [POV MP4](animation_group_raise_pov.mp4) · [Editable camera scene](robotic_audience_pov.blend) · [Validation](validation/animation_pov.json) |
| Reusable skinned robot with raise animation | [GLB](robotic_audience_master.glb) |
| Scene inventory and validation | [Manifest](scene_manifest.json) |
| Printing: nine editable prototype parts and STL / 3MF | [Printing guide](printing/README.md) |
| Native KiCad PCB, harness schematic, renders and BOM | [Circuit guide](circuit/README.md) |
| Arduino Mega source, compiled firmware and operation | [Firmware guide](arduino/README.md) |
| Dimensions and assembly | [Build notes](design/BUILD_NOTES.md) · [Plan](design/floor_plan.svg) |
| Art and material references | [Reference study](design/ROOM_REFERENCES.md) |

The master has two powered shoulder axes and fixed inward elbows; both hands move for physical clapping. Logical control 5–85 maps to physical elevation −80°…+80°. The three-robot installation uses six servos; the PCB provides eight signal channels. The red lighting cue requires a separate venue lighting controller.

Stills use Cycles at 96 samples. The motion demonstration uses Eevee at 1080p, 30 fps and 32 samples, with a 1 GB shadow pool. Front illumination rises by 35% at the shout cue without overshooting between keyframes.

The participant-perspective version uses a fixed camera 1.60 m above the floor at the podium, with a 22 mm lens that keeps raised and clapping hands in view. It uses the same group-motion timeline. Its camera scene, frame folder and video are separate from the original cinematic animation. From the repository root, render and encode it with:

```sh
blender --background robotic_audience/robotic_audience_installation.blend --python scripts/robotic_audience/render_animation_pov.py
python3 scripts/robotic_audience/encode_animation_pov.py
```

Digital checks cover geometry, mesh topology, circuit connectivity and firmware behavior. These are fabrication prototypes: purchased-servo fit, glove contact, loads, thermal duty and standing-frame stability still need a physical prototype. Nothing has been uploaded to hardware or ordered for manufacture.

Source builders are in `../scripts/robotic_audience/`. Rebuilding replaces generated output files; preserve manual edits in a separate copy first. The original AFTERIMAGE project remains separate at the repository root.
