"""User art direction: bold dark orange, charcoal shadows, no blue light."""
import bpy, math, hashlib
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[2]
def surface(n,col,em=None,strength=None):
    m=bpy.data.materials.get(n)
    if not m:return
    p=m.node_tree.nodes.get('Principled BSDF')
    if not p:return
    p.inputs['Base Color'].default_value=(*col,1)
    if em is not None:p.inputs['Emission Color'].default_value=(*em,1)
    if strength is not None:p.inputs['Emission Strength'].default_value=strength
for n in ['MAT_SET_CYAN','MAT_ROOM_TEAL_LENS']:
    surface(n,(.63,.13,.012),(1,.19,.017),1.6)
for n in ['MAT_SET_AMBER','MAT_ROOM_AMBER_LENS']:
    surface(n,(.83,.21,.026),(1,.27,.032),2.4)
surface('MAT_SET_INSTRUMENT_GLASS',(.012,.005,.002))
surface('MAT_SET_SMOKED_GLASS',(.083,.031,.009))
surface('MAT_SET_OLIVE_ENAMEL',(.055,.035,.021))
surface('MAT_SET_GRAPHITE',(.015,.012,.011))
surface('MAT_SET_BRUSHED_TITANIUM',(.15,.126,.105))
surface('MAT_SET_LEGEND',(.55,.41,.27))
surface('MAT_PARTICIPANT_SILHOUETTE',(.15,.12,.10))
surface('MAT_ROOM_POWDERCOAT',(.020,.016,.014))
for n,energy,col in [
    ('LIGHT_CEILING_L',4,(1,.31,.09)),('LIGHT_CEILING_R',3,(1,.25,.04)),
    ('LIGHT_ENTRY_FILL',2,(1,.50,.28)),('LIGHT_ROOM_TEAL',4,(1,.38,.14)),
    ('LIGHT_ROOM_AMBER_0',9,(1,.16,.012)),('LIGHT_ROOM_AMBER_1',15,(1,.22,.024)),
    ('LIGHT_CUTAWAY_SOFTBOX',25,(1,.48,.24)),
    ('LIGHT_SET_RING_KEY',42,(1,.32,.063)),('LIGHT_SET_MACHINE',7,(1,.10,.005)),
    ('LIGHT_PROJECTOR_BEAM',65,(1,.20,.018))]:
    o=bpy.data.objects.get(n)
    if o:o.data.energy=energy;o.data.color=col
o=bpy.data.objects['LIGHT_FRONT_WHITE'];o.data.color=(1,.48,.25)
action=o.data.animation_data.action
for layer in action.layers:
    for strip in layer.strips:
        for bag in strip.channelbags:
            for fc in bag.fcurves:
                if fc.data_path=='energy':
                    low=min(k.co.y for k in fc.keyframe_points)
                    if low:
                        for k in fc.keyframe_points:k.co.y*=18/low
                        fc.update()
world=bpy.data.worlds['WORLD_GALLERY'];world.node_tree.nodes['Background'].inputs['Color'].default_value=(.10,.048,.019,1);world.node_tree.nodes['Background'].inputs['Strength'].default_value=.023
studio=bpy.data.worlds['WORLD_CUTAWAY_STUDIO'];studio.node_tree.nodes['Background'].inputs['Color'].default_value=(.06,.043,.035,1)
o=bpy.data.objects.get('LIGHT_SET_HARD_AMBER')
if not o:
    d=bpy.data.lights.new('LIGHT_SET_HARD_AMBER_DATA','SPOT');o=bpy.data.objects.new('LIGHT_SET_HARD_AMBER',d);bpy.data.collections['COLL_LIGHTS'].objects.link(o)
o.location=(1.32,1.18,2.48);o.rotation_euler=(Vector((-.50,-.35,1.02))-o.location).to_track_quat('-Z','Y').to_euler()
o.data.energy=170;o.data.color=(1,.19,.014);o.data.spot_size=math.radians(65);o.data.spot_blend=.23;o.data.shadow_soft_size=.024
air=bpy.data.materials['MAT_CINEMATIC_AIR'].node_tree.nodes.get('Volume Scatter')
if air:
    air.inputs['Color'].default_value=(.70,.47,.26,1);air.inputs['Density'].default_value=.025;air.inputs['Anisotropy'].default_value=.42
for sc in bpy.data.scenes:
    sc.use_fake_user=True;sc['SOURCE_SHA256']=hashlib.sha256((ROOT/'robotic_audience_blender_design_brief.md').read_bytes()).hexdigest()
    if sc.name!='SCENE_ROBOT_MASTER':
        sc.view_settings.look='AgX - Medium High Contrast';sc.view_settings.exposure=-.95;sc.frame_set(125)
bpy.data.scenes['SCENE_CINEMATIC']['PALETTE']='Dark burnt orange / copper / charcoal, no blue lighting; hard amber backlight and low warm fill.'
brief=bpy.data.texts['READ_ME_DESIGN'];brief.clear();brief.write((ROOT/'robotic_audience_blender_design_brief.md').read_text())
result={'palette':'burnt orange / charcoal','blue_lights':False,'amber_key_watts':170}
