"""Apply the cinema-seat revision to the open AFTERIMAGE scene through Blender MCP."""
import ast
import bpy
import math
import random
import numpy as np
from pathlib import Path
from mathutils import Vector

ROOT=Path(__file__).resolve().parents[1]
S=bpy.context.scene
if not S.name.startswith('AFTERIMAGE'):
    raise RuntimeError('Open AFTERIMAGE_Exhibition.blend before applying this revision.')
tree=ast.parse((ROOT/'scripts/build_exhibition.py').read_text())
ns=globals()
for var,prefix in [('ROOM','01 |'),('CHAIR','08 |'),('MON','04 |'),('LIGHT','10 |'),('CAM','11 |')]:
    ns[var]=next(c for c in bpy.data.collections if c.name.startswith(prefix))
for var,prefix in [('steel','RIG / brushed'),('dark','EQUIPMENT / graphite'),('black','EQUIPMENT / moulded'),('rubber','CABLE / soft'),('alum','DISPLAY / satin'),('brass','DETAIL / aged'),('ink','GRAPHICS / warm'),('white','GRAPHICS / ivory')]:
    ns[var]=next(m for m in bpy.data.materials if m.name.startswith(prefix))
FONT=next((f for f in bpy.data.fonts if f.name=='Arial.ttf'),None)
MONO=next((f for f in bpy.data.fonts if f.name=='Courier New.ttf'),FONT)
for node in tree.body:
    if isinstance(node,ast.FunctionDef):exec(compile(ast.Module(body=[node],type_ignores=[]),str(ROOT/'scripts/build_exhibition.py'),'exec'),ns)
# The user explicitly requested replacing this generated chair with a pair of seats.
for o in list(CHAIR.objects):bpy.data.objects.remove(o,do_unlink=True)
exec(compile((ROOT/'scripts/cinema_seats.py').read_text(),str(ROOT/'scripts/cinema_seats.py'),'exec'),ns)
COL=MON
for index in range(1,12):
    panel=bpy.data.objects[f'CH{index:02} / active LCD']
    panel.data.materials.clear();panel.data.materials.append(screen_mat(index))
    xs=[v.co.x for v in panel.data.vertices];zs=[v.co.z for v in panel.data.vertices]
    aspect=(max(xs)-min(xs))/(max(zs)-min(zs))
    sx=min(1,aspect/1.5) if index in [1,7,10] else 1
    sy=min(1,1.5/aspect) if index in [1,7,10] else 1
    for uv,co in zip(panel.data.uv_layers[0].data,[(0,0),(1,0),(1,1),(0,1)]):
        uv.uv=((co[0]-.5)*sx+(.46 if index in [1,7,10] else .5),(co[1]-.5)*sy+.5)
    bpy.data.objects[f'CH{index:02} / video channel'].data.body=f'CH {index:02}   /   '+('PRESENCE' if index in [1,7,10] else 'SIGNAL')
bpy.data.objects['Edition line'].data.body='01     —     TWO OBSERVERS / ELEVEN CHANNELS'
cam=next(o for o in CAM.objects if o.name.startswith('CAM 04'))
cam.name='CAM 04 | Cinema seating';cam.location=(1.45,.22,1.36)
cam.rotation_euler=(Vector((.0,-.57,.61))-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.lens=40
S.timeline_markers[-1].name=cam.name
S.camera=bpy.data.objects['CAM 01 | Architectural cutaway']
readme=bpy.data.texts.get('READ ME · AFTERIMAGE')
if readme:
    content=readme.as_string().replace('speakers, chair, lettering','speakers, two cinema seats, lettering').replace('upholstery. Timeline','cinema seating. Timeline')
    readme.clear();readme.write(content+'\nSEATING REVISION: Two numbered burgundy cinema seats with shared armrests, cup holders and floor anchors. Individual folding pans rotate at their parent hinge empties.\n')
bpy.ops.object.select_all(action='DESELECT')
bpy.context.view_layer.update()
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'AFTERIMAGE_Exhibition.blend'))
result={'objects':len(bpy.data.objects),'cinema_seats':2,'file':bpy.data.filepath}
