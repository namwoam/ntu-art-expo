# Exhibition design workspace

The current project is **[未來校友演講 · Robotic audience](robotic_audience/README.md)**: the editable Blender installation, presentation renders, animation, printable prototype parts, native KiCad electronics and Arduino firmware.

The earlier AFTERIMAGE project is documented below.

# AFTERIMAGE

An intimate exhibition installation: eleven mixed-format screens, two observation cameras, exposed signal wiring, concrete speaker stacks, and **two burgundy cinema seats side by side**.

The room measures **2.8 m wide × 2.4 m deep × 2.8 m high**, interpreted from `spec.txt`. The composition follows the supplied sketch and both references, with the requested cinema-seat revision.

![Architectural cutaway](renders/01_architectural_cutaway.png)

Open **[AFTERIMAGE_Exhibition.blend](AFTERIMAGE_Exhibition.blend)** in Blender 5.2 or newer. The project includes editable geometry, procedural materials, packed screen artwork and fonts, lighting, four cameras, and embedded notes. No add-on is required to open or render it.

| Deliverable | File |
| --- | --- |
| Architectural cutaway · 2400 × 2000 | [View image](renders/01_architectural_cutaway.png) |
| Enclosed observer approach · 2200 × 2000 | [View image](renders/02_observer_approach.png) |
| Monitor and signal detail · 2200 × 1650 | [View image](renders/03_signal_apparatus.png) |
| Cinema seating detail · 1800 × 1800 | [View image](renders/04_cinema_seating.png) |
| Dimensioned layout | [Floor plan](docs/floor_plan.svg) |
| Design, materials, editing, and artwork provenance | [Design notes](docs/DESIGN.md) |
| Scene validation and inventory | [Manifest](docs/scene_manifest.json) |

The default view is a cutaway. Collection **02** contains the right wall and ceiling; enable it for an enclosed interior view. Camera markers sit at frames **1, 61, 121, and 181**. The screen content is an editable still-image art proposal.

To render the saved project on macOS:

```sh
/Applications/Blender.app/Contents/MacOS/Blender --background AFTERIMAGE_Exhibition.blend --python scripts/render_project.py
```

To rebuild the geometry from source, run the command below. It replaces the generated `.blend`, so save a separate copy first if you have made manual edits.

```sh
/Applications/Blender.app/Contents/MacOS/Blender --background --factory-startup --python scripts/build_exhibition.py
```

The build uses Blender's bundled Python and NumPy. On other systems, replace the executable path with your Blender executable. System fonts have fallbacks for rebuilding; the completed `.blend` has its fonts packed.
