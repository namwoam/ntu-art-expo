"""Export a real skinned, animated robot from the native rigid-bone assembly."""
import bpy, json, struct
from pathlib import Path
from mathutils import Matrix
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'robotic_audience'
src=bpy.data.scenes['SCENE_ROBOT_MASTER'];bpy.context.window.scene=src
rig=bpy.data.objects['RIG_ROOT'];action=rig.animation_data.action;rig.animation_data.action=None
for p in rig.pose.bones:p.rotation_euler=(0,0,0)
bpy.context.view_layer.update()
def from_master(o):
    while o:
        if o.name=='ROBOT_AUDIENCE_MASTER':return True
        o=o.parent
    return False
objects=[o for o in src.objects if from_master(o) and o.type in {'MESH','CURVE','FONT'} and not o.hide_render and (o.get('HEAD_VARIANT',0)==0)]
def bone_for(o):
    while o:
        if o.parent_type=='BONE' and o.parent==rig:return o.parent_bone
        o=o.parent
    return 'ROOT'
dg=bpy.context.evaluated_depsgraph_get();geometries=[]
for o in objects:
    e=o.evaluated_get(dg);me=bpy.data.meshes.new_from_object(e);me.transform(rig.matrix_world.inverted()@o.matrix_world)
    geometries.append((o.name,me,bone_for(o)))
sc=bpy.data.scenes.new('SCENE_GLB_EXPORT');sc.unit_settings.system='METRIC';sc.unit_settings.scale_length=1;sc.render.fps=30;sc.frame_start=1;sc.frame_end=24
col=bpy.data.collections.new('COLL_GLB_EXPORT');sc.collection.children.link(col)
r=rig.copy();r.data=rig.data.copy();r.name='RIG_AUDIENCE_EXPORT';col.objects.link(r);r.parent=None;r.matrix_world=Matrix.Identity(4);r.animation_data_create();r.animation_data.action=bpy.data.actions['ACT_RAISE_HAND']
for n,me,bone in geometries:
    o=bpy.data.objects.new(n+'_GLB',me);col.objects.link(o);o.parent=r
    g=o.vertex_groups.new(name=bone);g.add(list(range(len(me.vertices))),1,'REPLACE')
    mod=o.modifiers.new('RIGID_BONE_SKIN','ARMATURE');mod.object=r
r.pose.bones['SHOULDER_CLAP_L'].rotation_euler.x=__import__('math').radians(-78)
bpy.context.window.scene=sc;sc.frame_set(1);sc.view_layers[0].update()
for o in sc.objects:o.select_set(True,view_layer=sc.view_layers[0])
bpy.context.view_layer.objects.active=r
bpy.ops.export_scene.gltf(filepath=str(OUT/'robotic_audience_master.glb'),export_format='GLB',use_selection=True,use_active_scene=True,export_animations=True,export_animation_mode='ACTIVE_ACTIONS',export_force_sampling=True,export_skins=True,export_yup=True,export_apply=False)
raw=(OUT/'robotic_audience_master.glb').read_bytes();length=struct.unpack_from('<I',raw,12)[0];gltf=json.loads(raw[20:20+length])
animations=[a.get('name') for a in gltf.get('animations',[])];assert gltf.get('skins') and animations,(animations,gltf.keys())
assert len(animations)==1
gltf['animations'][0]['name']='ACT_RAISE_HAND'
payload=json.dumps(gltf,separators=(',',':')).encode();payload+=b' '*((-len(payload))%4)
tail=raw[20+length:];raw=struct.pack('<4sII',b'glTF',2,20+len(payload)+len(tail))+struct.pack('<I4s',len(payload),b'JSON')+payload+tail
(OUT/'robotic_audience_master.glb').write_bytes(raw);animations=['ACT_RAISE_HAND']
result={'glb':str(OUT/'robotic_audience_master.glb'),'bytes':len(raw),'mesh_count':len(gltf.get('meshes',[])),'skin_count':len(gltf['skins']),'animations':animations,'units':'metres','rigid_skinning':True}
(OUT/'validation/glb_export.json').write_text(json.dumps(result,indent=2))
