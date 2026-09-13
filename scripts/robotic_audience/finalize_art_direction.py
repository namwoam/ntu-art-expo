"""Latest user staging: standing figure at audience rear; no surface typography."""
import bpy,hashlib,math
from pathlib import Path
from mathutils import Vector,Matrix
ROOT=Path(__file__).resolve().parents[2]
for n,xy in [('ROBOT_PRIMARY_A01',(0,-1.04)),('ROBOT_PRIMARY_A02',(-.61,-.30)),('ROBOT_PRIMARY_B01',(.61,-.30))]:
    root=bpy.data.objects[n];root.location.x=xy[0];root.location.y=xy[1];bpy.context.view_layer.update()
    branch=bpy.data.objects[n+'_FLOOR_BRANCH'].data.splines[0]
    for p,v in zip(branch.points,[root.matrix_world@Vector((0,-.075,.18 if n.endswith('A01') else .25)),root.matrix_world@Vector((0,-.20,.08)),root.matrix_world@Vector((0,-.24,.009))]):p.co=(*v,1)
    branch.points[3].co=(.98,branch.points[2].co.y,.009,1)
removed=[]
for o in bpy.data.objects:
    if o.type=='FONT':o.hide_render=True;o.hide_viewport=True;removed.append(o.name)
cam=bpy.data.objects['CAM_MECHANISM_CLOSEUP'];cam.location=(.80,-.39,1.78)
cam.rotation_euler=(Vector((.26,-1.05,1.47))-cam.location).to_track_quat('-Z','Y').to_euler()
cam.data.lens=62
hero=bpy.data.objects['CAM_CINEMATIC_35MM'];hero.location=(-.18,-4.38,2.24);hero.data.lens=32
hero.rotation_euler=(Vector((0,.16,1.32))-hero.location).to_track_quat('-Z','Y').to_euler()
# Turn each physical console component about the console centre, exactly once.
pivot=Vector((-.17,1.045,0));turn=Matrix.Translation(pivot)@Matrix.Rotation(math.pi,4,'Z')@Matrix.Translation(-pivot)
for o in bpy.data.objects:
    if (o.name.startswith('SET_CONSOLE_') or o.name in ['LECTERN','ESTOP_STATION','ESTOP_MUSHROOM']) and not o.get('PODIUM_REVERSED'):
        o.matrix_world=turn@o.matrix_world;o['PODIUM_REVERSED']=True
# Robot-only chairs have a rounded U recess so low parked fingers clear the seat.
# Preserve linked mesh data across all placements rather than copying chair meshes.
seat=bpy.data.objects['CHAIR_SEAT'];outline=[(-.22,-.22),(.22,-.22),(.22,.22),(.065,.22),(.065,-.015),(-.065,-.015),(-.065,.22),(-.22,.22)]
verts=[(x,y,z) for z in [-.014,.014] for x,y in outline]
faces=[tuple(range(7,-1,-1)),tuple(range(8,16))]+[(i,(i+1)%8,(i+1)%8+8,i+8) for i in range(8)]
seat.data.clear_geometry();seat.data.from_pydata(verts,[],faces);seat.data.update();seat['HAND_CLEARANCE_RECESS_M']=[.13,.235]
for s in bpy.data.scenes:
    s['SOURCE_SHA256']=hashlib.sha256((ROOT/'robotic_audience_blender_design_brief.md').read_bytes()).hexdigest();s.use_fake_user=True
    if s.name in ['SCENE_INSTALLATION_3','SCENE_CINEMATIC','SCENE_PRESENTATION_CUTAWAY']:
        s['STAGING']='Standing A01 at audience rear (0,-1.04); seated A02 (-.61,-.30) and B01 (.61,-.30). Participant floor opened; podium reversed; no surface text.'
brief=bpy.data.texts['READ_ME_DESIGN'];brief.clear();brief.write((ROOT/'robotic_audience_blender_design_brief.md').read_text())
bpy.context.window.scene=bpy.data.scenes['SCENE_CINEMATIC'];bpy.context.scene.frame_set(125)
result={'standing_position_m':[0,-1.04,0],'seated_y_m':-.30,'podium_rotated_deg':180,'surface_text_objects_hidden':len(removed)}
