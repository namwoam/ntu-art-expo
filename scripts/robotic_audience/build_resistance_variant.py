"""Independent crimson lighting variant of the three-robot art installation."""
import bpy, hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
base=bpy.data.scenes['SCENE_CINEMATIC'];bpy.context.window.scene=base;base.frame_set(185)
old=bpy.data.scenes.get('SCENE_RESISTANCE_RED')
if old:bpy.data.scenes.remove(old)
old=bpy.data.collections.get('COLL_RESISTANCE_RED')
if old:
    for o in list(old.objects):bpy.data.objects.remove(o,do_unlink=True)
    bpy.data.collections.remove(old)
visible=[o for o in base.objects if o.visible_get(view_layer=base.view_layers[0]) and not o.hide_render]
sc=base.copy();sc.name='SCENE_RESISTANCE_RED';sc.use_fake_user=True
for c in list(sc.collection.children):sc.collection.children.unlink(c)
C=bpy.data.collections.new('COLL_RESISTANCE_RED');sc.collection.children.link(C)
M={};mapping={}
def red_material(m):
    if m in M:return M[m]
    if not m.use_nodes:return m
    p=m.node_tree.nodes.get('Principled BSDF');vol=next((n for n in m.node_tree.nodes if n.type=='VOLUME_SCATTER'),None)
    if not vol and (not p or p.inputs['Emission Strength'].default_value<=0):return m
    q=m.copy();q.name='RED_'+m.name;M[m]=q
    if vol:
        v=next(n for n in q.node_tree.nodes if n.type=='VOLUME_SCATTER');v.inputs['Color'].default_value=(.73,.35,.28,1)
    else:
        p=q.node_tree.nodes['Principled BSDF'];p.inputs['Base Color'].default_value=(.50,.007,.002,1);p.inputs['Emission Color'].default_value=(1,.009,.003,1)
    return q
for o in visible:
    n=o.copy();n.name='RED_'+o.name;C.objects.link(n);mapping[o]=n
    if o.type in {'LIGHT','CAMERA'}:
        n.data=o.data.copy()
        if o.type=='LIGHT':
            n.data.color=(1,.018,.008) if 'FRONT' not in o.name and 'ENTRY' not in o.name else (1,.095,.047)
            if o.name=='LIGHT_SET_HARD_AMBER':n.data.energy=205
            if o.name=='LIGHT_FRONT_WHITE':
                # Preserve the approved resistance-frame brightness while giving
                # the red scene an independent, bounded 35% front-light cue.
                n.data.animation_data.action=o.data.animation_data.action.copy()
                factor=132.13119506835938/159.08905029296875
                for layer in n.data.animation_data.action.layers:
                    for strip in layer.strips:
                        for bag in strip.channelbags:
                            for fc in bag.fcurves:
                                if fc.data_path=='energy':
                                    for k in fc.keyframe_points:k.co.y*=factor
                                    fc.update()
    elif o.data and hasattr(o.data,'materials'):
        mats=[red_material(m) if m else None for m in o.data.materials]
        if any(a!=b for a,b in zip(mats,o.data.materials)):
            n.data=o.data.copy();n.data.materials.clear()
            for m in mats:n.data.materials.append(m)
for src,dst in mapping.items():
    if src.parent in mapping:dst.parent=mapping[src.parent]
    for mod in dst.modifiers:
        if hasattr(mod,'object') and mod.object in mapping:mod.object=mapping[mod.object]
    for con in dst.constraints:
        if hasattr(con,'target') and con.target in mapping:con.target=mapping[con.target]
    if dst.type=='CAMERA' and dst.data.dof.focus_object in mapping:dst.data.dof.focus_object=mapping[dst.data.dof.focus_object]
for mat in M.values():
    ad=mat.node_tree.animation_data
    if ad:
        for fc in ad.drivers:
            for v in fc.driver.variables:
                for t in v.targets:
                    if t.id in mapping:t.id=mapping[t.id]
sc.world=base.world.copy();sc.world.name='WORLD_RESISTANCE_RED';sc.world.node_tree.nodes['Background'].inputs['Color'].default_value=(.08,.008,.005,1)
sc.camera=mapping[base.camera];sc.frame_set(185);sc.view_settings.exposure=-.80
sc.render.resolution_x=2400;sc.render.resolution_y=1350;sc.render.resolution_percentage=100;sc.cycles.samples=96
sc['PRIMARY_DESIGN']=False;sc['STATE']='PARTICIPANT_RESISTANCE';sc['LIGHTING']='Crimson response to participant resisting the system. Separate lighting/material data preserve the orange scene.'
sc['TRIGGER_NOTE']='Dramatic lighting state for the installation control host. Servo firmware supplies SHOUT/TREMBLE motion; a separate venue lighting controller supplies the red cue.'
sc.timeline_markers.new('PARTICIPANT_RESISTANCE',frame=165)
sha=hashlib.sha256((ROOT/'robotic_audience_blender_design_brief.md').read_bytes()).hexdigest()
for s in bpy.data.scenes:s['SOURCE_SHA256']=sha
brief=bpy.data.texts['READ_ME_DESIGN'];brief.clear();brief.write((ROOT/'robotic_audience_blender_design_brief.md').read_text())
bpy.context.window.scene=sc
result={'scene':sc.name,'objects':len(mapping),'separate_red_materials':len(M),'frame':185,'orange_scene_preserved':True}
