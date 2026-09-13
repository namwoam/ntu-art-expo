# AFTERIMAGE — two observers / eleven channels

The installation turns a compact room into a viewing apparatus. Two cinema seats offer a familiar place to sit, while eleven asynchronous images and two cameras complicate the relationship between watching and being watched. Warm plaster and burgundy upholstery balance the cooler screens and exposed industrial structure.

## Source interpretation

| Input | Applied to the scene |
| --- | --- |
| `reference/sketch.jpg` | Asymmetric display wall, varied screen formats, visible floor-supported poles, two cameras, and seating facing the apparatus. |
| `reference/ref1.png` | Satin aluminium monitor frames, individual mounting hardware, service loops, connectors, status lights, and varied orientations. |
| `reference/ref2.png` | Hanging black, petrol-blue, and vermilion cables; loose floor coils; concrete speaker enclosures with modeled drivers. |
| `spec.txt` | A clear interior of 2.800 × 2.400 × 2.800 m, interpreted as width × depth × height. |
| Seating revision | The sketch's office chair is replaced with two movie-theatre-style seats side by side. |

`AFTERIMAGE` and the screen imagery are proposed creative additions. The source references are preserved, packed into the Blender file, and stored in the hidden reference collection.

## Room and layout

Blender units are metres. The interior spans X = −1.4 to +1.4, Y = −1.2 to +1.2, Z = 0 to 2.8. The front at Y = −1.2 is open for entry. The back wall is at +Y. Wall thickness and the presentation slab extend beyond those clear dimensions.

The cinema row faces +Y. Its measured geometry is approximately **1.355 m wide × 0.665 m deep × 1.159 m high**, with a **0.620 m seat pitch**. Its world bounds are recorded in `scene_manifest.json`. Approximately 0.82 m remains to the left wall and 0.62 m to the right wall. The dimensioned plan is a spatial design reference; the screen bank is shown as its projected equipment zone.

The display assembly occupies the rear of the room. Loose wiring is concentrated beneath and behind the apparatus. Two stacks, each with two concrete loudspeaker enclosures, sit at its ends.

## Object detail

- **Eleven displays:** separate front extrusion, glass gasket, active LCD, rear enclosure, vent slots, corner screws, VESA plates, ball joints, articulated mounting arms, power indicators, etched identifiers, channel graphics, timecodes, connectors, and trailing leads.
- **Support structure:** five telescopic stainless posts with anchored feet, hex bolts, split collars, couplers, horizontal ties, and an overhead cable spine.
- **Two CCTV cameras:** folded hoods, coated bodies, gasketed faceplates, concentric lens rings, optical glass, IR emitters, recording lights, tilt spindles, cradles, and coax loops.
- **Audio:** four cast-concrete cabinets, recessed mounting faces, concave radial driver diaphragms, rubber suspension rings, dust caps, flange screws, bass ports, rubber feet, and speaker leads.
- **Cinema seating:** two rounded upholstered backrests, front lumbar and head cushions, rear upholstery panels, individually modeled stitching, shared steel standards and beam, floor anchor bolts, pivot mechanisms, individual folding pan parents, padded armrests, deep hollow cup holders, and brass A01/A02 badges.
- **Wiring:** 44 descending strands, 28 floor coils, individual display leads, glands, ties, a slotted tray, and a modeled power distribution unit.

## Material and lighting design

| Finish | Implementation |
| --- | --- |
| Warm lime plaster | Multiscale tonal variation and fine bump relief. |
| Graphite microcement | Aggregate variation, fine surface relief, subtle construction joints. |
| Brushed stainless and satin aluminium | Metallic reflection with restrained roughness and fine surface variation. |
| Concrete cabinets | Speckled tonal variation and cast-surface pores. |
| Burgundy mohair | Fine nap, roughness, colored sheen, and separate garnet seam geometry. |
| Black polymer and cable jackets | Distinct roughness and color response for hard casings and flexible rubber. |
| LCD artwork | Packed image textures with controlled emission and surface reflection. |

The lighting combines modeled track spotlights and a warm linear wall wash with broad soft sources, cool screen spill, and a warm seating edge light. The cutaway renders allow outside fill; the enclosed observer view restores the ceiling and right wall, producing a more intimate lighting balance.

Final renders use **Cycles**, **128 samples**, adaptive sampling, denoising, and AgX. The project was built and checked in Blender **5.2.1 LTS** on Apple Metal.

## Editing

The numbered collections separate architecture, closure, support structure, displays, wiring, CCTV, audio, seating, signage, lighting, cameras, surround, and reference imagery.

Move the named `CHxx` assembly empties to reposition complete monitors. Routed cables and pole attachment arms are separate editable objects. The `CINEMA ROW A` empty moves both seats together. Each `CINEMA A01/A02` empty controls the associated seat assembly; the shared armrest standards belong to the row. Rotate a seat's `folding seat pivot` empty around its local X axis to raise its pan.

The default camera is the architectural cutaway. Timeline markers select the other cameras at frames 61, 121, and 181. The render script changes both frame and camera, and enables the room closure for the observer approach.

Materials are named by object category and finish. Replace the image nodes in the `CHxx / luminous original video still` materials to substitute your own video art. The delivered channels are still images; video playback and live camera feeds have not been implemented.

`scripts/build_exhibition.py` and `scripts/cinema_seats.py` reconstruct the installation. `scripts/render_project.py` renders the saved scene; append `-- --preview` for smaller previews or `-- --view 4` for a particular view. `scripts/finalize_project.py` checks the dimensions, seat and equipment counts, seating bounds, distinct camera positions, and packed assets, then writes the scene manifest. Blender text blocks also contain the main build and render sources.

## Artwork provenance

The portrait at `assets/screens/afterimage_portrait.png` was created with the **built-in imagegen tool** for this project. It is used on channels 01, 07, and 10 with aspect-preserving UV crops. The other images are original deterministic signal graphics authored in `signal_image()` and saved alongside the portrait. The same images are packed into the `.blend`. The references are not used as display artwork.

Final portrait prompt:

> Use case: stylized-concept. Asset type: original digital video-art still to be mapped onto physical monitors in a Blender art exhibition installation. Create a striking high-resolution landscape artwork, 1536x1024. A ghostly anonymous human head and shoulders emerge from hundreds of closely spaced horizontal luminous contour lines, like a scanned memory or oscilloscope portrait. Face in three-quarter view, centered slightly left, eyes closed, sculptural and emotionally quiet. The head is built of silver-white, pale ice-blue and subdued cyan lines against a near-black navy field, with beautiful fine digital grain, fragmented horizontal scan displacement, a few narrow red-orange signal interruptions. Edges of the shoulders dissolve into thin waveforms across the bottom. Visually sophisticated contemporary video art, restrained luminous highlights, mostly dark background, excellent fine detail and dimensionality. Full bleed artwork only, no monitor, no frame, no room, no typography, no letters, no watermark.
