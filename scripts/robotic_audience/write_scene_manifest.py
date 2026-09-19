"""Inventory the saved scene and verify the final visible design."""
import bpy, json, hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'robotic_audience'
original_scene=bpy.context.window.scene
original_frames={s.name:s.frame_current for s in bpy.data.scenes}
def visible(s):
    return [o for o in s.objects if not o.hide_render and o.visible_get(view_layer=s.view_layers[0])]
def triangle_count(objects):
    dg=bpy.context.evaluated_depsgraph_get();total=0
    for o in objects:
        if o.type not in {'MESH','CURVE','FONT'}:continue
        e=o.evaluated_get(dg);m=e.to_mesh()
        if m:
            m.calc_loop_triangles();total+=len(m.loop_triangles)
        e.to_mesh_clear()
    return total
def collection_tree(c):
    return {'name':c.name,'objects':len(c.objects),'children':[collection_tree(q) for q in c.children]}
report={'blender_version':bpy.app.version_string,'installation_units':'metres','unit_scale':1.0,
        'source_brief':'../robotic_audience_blender_design_brief.md',
        'source_sha256':hashlib.sha256((ROOT/'robotic_audience_blender_design_brief.md').read_bytes()).hexdigest(),
        'default_scene':'SCENE_CINEMATIC','room_internal_dimensions_m':[3,3,3],
        'glass_enclosure_present':False,'scenes':{},'actions':{},'materials':[], 'cameras':{}}
report['open_boundaries']='Full -Y entrance and left entrance-side half (Y=-1.5..0); glass panels and their perimeter frames are removed.'
report['nominal_entrance_opening_m']=3.0
report['left_side_opening_m']=1.5
report['native_blend_sha256']=hashlib.sha256((OUT/'robotic_audience_installation.blend').read_bytes()).hexdigest()
retired=('ART_SIGNAL_VEIL','ART_VEIL_','ART_RESPONSE_TRACE_','SET_FLOOR_ARC_',
         'ROOM_TEAL_','ROOM_CURTAIN','ENTRY_CURTAIN_','CENTRAL_CONTROL_ENCLOSURE','EXTERNAL_6V_SUPPLY',
         'LIGHT_ROOM_TEAL','LIGHT_ART_VEIL','LIGHT_CURTAIN_WARM')
retired=retired+('ENCLOSURE_CLEAR_','ENCLOSURE_RETURN_')
for name in ['SCENE_CINEMATIC','SCENE_RESISTANCE_RED','SCENE_PRESENTATION_CUTAWAY','SCENE_INSTALLATION_3','SCENE_ACCESSIBLE_4','SCENE_INSTALLATION_6','SCENE_ROBOT_MASTER']:
    s=bpy.data.scenes[name];bpy.context.window.scene=s;s.frame_set(185 if name=='SCENE_RESISTANCE_RED' else 125);bpy.context.view_layer.update()
    obs=visible(s)
    bad=[o.name for o in obs if o.type=='FONT' or o.name.removeprefix('RED_').startswith(retired)]
    assert not bad,(name,bad)
    roots=[o for o in obs if o.get('MASTER')=='ROBOT_AUDIENCE_MASTER']
    n=triangle_count(obs)
    report['scenes'][name]={'units':s.unit_settings.system,'unit_scale':s.unit_settings.scale_length,
        'camera':s.camera.name if s.camera else None,'visible_object_count':len(obs),'visible_triangles':n,
        'audience_instances':[{'name':o.name,'location_m':list(o.location),'posture':o.get('POSTURE','SEATED')} for o in roots],
        'collections':collection_tree(s.collection),'removed_elements_visible':bad,
        'frame_range':[s.frame_start,s.frame_end],'fps':s.render.fps}
    assert n<1200000,(name,n)
    if name=='SCENE_ROBOT_MASTER':assert n<80000,n
for a in bpy.data.actions:report['actions'][a.name]={'frame_range':list(a.frame_range),'fake_user':a.use_fake_user}
for m in bpy.data.materials:report['materials'].append({'name':m.name,'users':m.users,'uses_nodes':m.use_nodes})
for o in bpy.data.objects:
    if o.type=='CAMERA':report['cameras'][o.name]={'type':o.data.type,'lens_mm':o.data.lens,'location_m':list(o.location)}
report['packed_images']=[{'name':i.name,'packed':bool(i.packed_file),'filepath':i.filepath} for i in bpy.data.images if i.type=='IMAGE']
report['validation_reports']=['validation/scene_geometry_audit.json','validation/motion_clearance.json','validation/enclosure_position.json','validation/glb_export.json','validation/glb_reimport.json','printing/print_manifest.json','validation/interface_board_drc.json','validation/harness_erc.json','validation/firmware_build.json','validation/light_cues.json','validation/animation.json','validation/animation_pov.json','validation/pov_camera.json','validation/rebuild.json']
report['limitations']=['Fabrication prototype; servo fit, load, padding contact and standing stability need physical validation.','Animation light cues need a separate venue controller.','Four and six layouts are comparisons; the primary harness serves three robots.','Retired historical objects and materials are retained but hidden in the editable Blender source.']
(OUT/'scene_manifest.json').write_text(json.dumps(report,indent=2))
for s in bpy.data.scenes:s.frame_set(original_frames[s.name])
bpy.context.window.scene=original_scene
bpy.context.view_layer.update()
result={'scene_triangles':{n:d['visible_triangles'] for n,d in report['scenes'].items()},'all_requested_removals_hidden':True,'manifest':str(OUT/'scene_manifest.json')}
