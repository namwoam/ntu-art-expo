"""Validate, tidy, and save the completed exhibition scene; callable through MCP."""
import bpy
import json
from pathlib import Path
from mathutils import Vector

ROOT=Path(__file__).resolve().parents[1]
S=bpy.context.scene
assert S.name.startswith('AFTERIMAGE'), 'Wrong scene open'
bpy.context.view_layer.update()
back=bpy.data.objects['Room / back wall']
left=bpy.data.objects['Room / left wall']
right=bpy.data.objects['Room / right wall · hidden for cutaway']
ceiling=bpy.data.objects['Room / ceiling · hidden for cutaway']
floor=bpy.data.objects['Room / floor slab']
assert abs((right.location.x-right.dimensions.x/2)-(left.location.x+left.dimensions.x/2)-2.8)<1e-5
assert abs(back.location.y-back.dimensions.y/2+1.2-2.4)<1e-5
assert abs(ceiling.location.z-ceiling.dimensions.z/2-2.8)<1e-5
assert abs(floor.location.z+floor.dimensions.z/2)<1e-5
displays=[o for o in bpy.data.objects if o.name.endswith('/ active LCD')]
seats=[o for o in bpy.data.objects if o.name.startswith('CINEMA A')]
cctv=[o for o in bpy.data.objects if o.name.startswith('CCTV ') and o.type=='EMPTY']
assert len(displays)==11 and len(seats)==2 and len(cctv)==2
assert not any(o.name.startswith('Chair /') for o in bpy.data.objects)
seat_collection=next(c for c in bpy.data.collections if c.name.startswith('08 |'))
deps=bpy.context.evaluated_depsgraph_get()
points=[o.evaluated_get(deps).matrix_world @ Vector(v) for o in seat_collection.objects if o.type=='MESH' for v in o.evaluated_get(deps).bound_box]
lo=[min(p[i] for p in points) for i in range(3)]
hi=[max(p[i] for p in points) for i in range(3)]
assert lo[0]>-1.4 and hi[0]<1.4 and lo[1]>-1.2 and hi[1]<1.2 and hi[2]<2.8

# Discard unused datablocks from the superseded office-chair iteration only.
bpy.data.orphans_purge(do_local_ids=True,do_linked_ids=False,do_recursive=True)
bpy.ops.file.pack_all()
bpy.ops.file.make_paths_relative()
images=[im for im in bpy.data.images if im.users and im.source=='FILE']
assert all(im.packed_file for im in images), 'An image is not packed'
fonts=[f for f in bpy.data.fonts if f.users and f.filepath and f.filepath!='<builtin>']
assert all(f.packed_file for f in fonts), 'A font is not packed'
cams=sorted([o for o in bpy.data.objects if o.type=='CAMERA'],key=lambda o:o.name)
assert len(cams)==4 and len({tuple(round(v,4) for v in c.location) for c in cams})==4

S.frame_set(1);S.camera=cams[0]
closure=next(c for c in bpy.data.collections if c.name.startswith('02 |'))
closure.hide_render=True;closure.hide_viewport=True
S.render.resolution_x=2400;S.render.resolution_y=2000;S.render.resolution_percentage=100
S.cycles.samples=128;S.cycles.use_denoising=True;S.cycles.adaptive_threshold=.02
S.render.filepath='//renders/01_architectural_cutaway.png'
S['Seating']='Two burgundy cinema seats, 620 mm centre-to-centre, facing +Y'
S['Design']='AFTERIMAGE — two observers / eleven channels'
S['Interior dimensions']='2.800 m W × 2.400 m D × 2.800 m H'
S['Validated']='Room dimensions, two seats, eleven displays, two CCTV cameras, four cameras, packed images and fonts'

readme=bpy.data.texts.get('READ ME · AFTERIMAGE') or bpy.data.texts.new('READ ME · AFTERIMAGE')
readme.clear()
readme.write('''AFTERIMAGE — TWO OBSERVERS / ELEVEN CHANNELS

Editable exhibition proposal derived from reference/sketch.jpg, ref1.png, ref2.png and spec.txt.
Interior dimensions: 2.800 m wide × 2.400 m deep × 2.800 m high. Blender units are metres.

The final seating is TWO cinema-style seats side by side. Shared standards and armrests, hollow cup holders, burgundy mohair upholstery, sewn seams, A01/A02 brass badges, and individual hinged seat pans. Select the A01/A02 folding seat pivot empties and rotate local X to fold the pans.

CAMERAS / TIMELINE
Frame 1: architectural cutaway. Frame 61: observer approach. Frame 121: signal apparatus. Frame 181: cinema seating detail.
For the enclosed observer approach, enable collection 02 for render. The render script handles this automatically. The saved default cutaway has the right wall and ceiling hidden.

ORGANIZATION
Collections 01–13: architecture, hidden room closure, metal rig, displays, cables, CCTV, speakers, cinema seats, graphics, lighting, cameras, presentation ground, and packed references.
Display assemblies are parented to named CHxx empties. Cable routes and rack arms are independently editable.

All used images and fonts are packed into the blend. Surface materials use procedural nodes. Screen art consists of original generated portrait imagery and authored signal fields; this is a still-image proposal rather than a working video or surveillance system.

The project directory contains standalone textures, the reproducible build scripts, render scripts, a measured floor plan, and docs/DESIGN.md.
''')
for name in ['build_exhibition.py','cinema_seats.py','render_project.py']:
    t=bpy.data.texts.get('SOURCE / '+name) or bpy.data.texts.new('SOURCE / '+name)
    t.clear();t.write((ROOT/'scripts'/name).read_text())

summary={'validation':'PASS','blender_version':bpy.app.version_string,'room_interior_m':[2.8,2.4,2.8],
         'objects':len(bpy.data.objects),'mesh_objects':sum(o.type=='MESH' for o in bpy.data.objects),
         'curve_objects':sum(o.type=='CURVE' for o in bpy.data.objects),'materials':len(bpy.data.materials),
         'display_count':len(displays),'cctv_count':len(cctv),'speaker_enclosures':4,'cinema_seats':len(seats),
         'seating_world_min_m':[round(v,4) for v in lo],'seating_world_max_m':[round(v,4) for v in hi],
         'seating_dimensions_m':[round(hi[i]-lo[i],4) for i in range(3)],
         'cameras':[c.name for c in cams],'packed_images':len(images),'packed_fonts':len(fonts),
         'render_engine':'Cycles','samples':128,'denoising':True,
         'external_dependencies':'None required to open/render the packed blend'}
(ROOT/'docs/scene_manifest.json').write_text(json.dumps(summary,indent=2)+'\n')
bpy.ops.object.select_all(action='DESELECT')
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'AFTERIMAGE_Exhibition.blend'))
result=summary
