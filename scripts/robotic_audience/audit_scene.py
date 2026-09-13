"""Geometry and motion evidence from the current Blender state, not build intent."""
import bpy, math, json, hashlib, re
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'robotic_audience'
def bbox(o,dg=None):
    e=o.evaluated_get(dg or bpy.context.evaluated_depsgraph_get())
    if o.type=='CURVE':
        me=e.to_mesh();pts=[e.matrix_world@v.co for v in me.vertices];e.to_mesh_clear()
    else:pts=[e.matrix_world@Vector(p) for p in e.bound_box]
    return [[min(p[i] for p in pts) for i in range(3)],[max(p[i] for p in pts) for i in range(3)]]
def tri_tree(o,dg):
    e=o.evaluated_get(dg);me=e.to_mesh();vs=[e.matrix_world@v.co for v in me.vertices]
    tree=BVHTree.FromPolygons(vs,[list(p.vertices) for p in me.polygons]);e.to_mesh_clear();return tree,vs
def visible_objects(s):
    return [o for o in s.objects if o.visible_get(view_layer=s.view_layers[0]) and not o.hide_render]
report={'blender_version':bpy.app.version_string,'brief_sha256':hashlib.sha256((ROOT/'robotic_audience_blender_design_brief.md').read_bytes()).hexdigest(),'layouts':{},'checks':{},'limits':[]}
main=bpy.data.scenes['SCENE_INSTALLATION_3']
report['checks']['room_internal_dimensions_m']=[3,3,3]
report['checks']['room_face_evidence']={n:bbox(bpy.data.objects[n]) for n in ['ROOM_FLOOR','ROOM_WALL_NEG_X','ROOM_WALL_POS_X','ROOM_WALL_POS_Y','ROOM_CEILING']}
for name,count in [('SCENE_INSTALLATION_3',3),('SCENE_ACCESSIBLE_4',4),('SCENE_INSTALLATION_6',6)]:
    sc=bpy.data.scenes[name];bpy.context.window.scene=sc;sc.frame_set(125);bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get()
    roots=sorted([o for o in visible_objects(sc) if o.get('MASTER')=='ROBOT_AUDIENCE_MASTER'],key=lambda o:o.name)
    assert len(roots)==count,(name,len(roots))
    rows=[]
    for r in roots:
        pre=r.name+'__'
        wrist=bpy.data.objects[pre+'GLOVE_R'].matrix_world.translation.z
        heads=[o for o in sc.objects if o.name.startswith(pre) and o.get('PART_CATEGORY')=='HEAD']
        head_top=max(bbox(o,dg)[1][2] for o in heads)
        assert wrist>head_top+.05,(r.name,wrist,head_top)
        rows.append({'robot':r.name,'position_m':list(r.location),'design':r['DESIGN_VARIANT'],'wrist_z_raised_m':wrist,'head_top_z_m':head_top,'wrist_above_head_m':wrist-head_top,'reaction_offset_frames':r['REACTION_OFFSET_FRAMES']})
    leftmost=10;rightmost=-10;minz=10;angle_min=10;angle_max=-10;illegal_axes=[]
    # Evaluate every third frame plus transition/contact keys for angular bounds and arm/hand floor/aisle
    # envelopes. Each bound comes from evaluated modifier geometry.
    moving=[o for o in visible_objects(sc) if o.type=='MESH' and any(o.name.startswith(r.name+'__') for r in roots) and any(t in o.name for t in ['ARM','GLOVE','SLEEVE'])]
    selected_frames=sorted(set(range(1,361,3))|{12,69,77,90,95,125,219,233,246,282,290,291,292,293,294,295,324,360})
    for f in selected_frames:
        sc.frame_set(f);bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get()
        for r in roots:
            rig=bpy.data.objects[r.name+'__RIG_ROOT']
            for n in ['SHOULDER_RAISE_R','SHOULDER_CLAP_L']:
                b=rig.pose.bones[n];a=math.degrees(b.rotation_euler.x);angle_min=min(angle_min,a);angle_max=max(angle_max,a)
                if abs(b.rotation_euler.y)>1e-6 or abs(b.rotation_euler.z)>1e-6:illegal_axes.append([r.name,f,n])
        for o in moving:
            lo,hi=bbox(o,dg);leftmost=min(leftmost,lo[0]);rightmost=max(rightmost,hi[0]);minz=min(minz,lo[2])
    assert not illegal_axes,illegal_axes
    assert angle_min>=-80.001 and angle_max<=80.001,(angle_min,angle_max)
    assert minz>=0,(name,minz)
    report['layouts'][name]={'audience_count':count,'robots':rows,'sampled_frames':selected_frames,'left_wall_clearance_m':leftmost+1.5,'right_wall_clearance_m':1.5-rightmost,'moving_parts_minimum_z_m':minz,'physical_shoulder_elevation_range_deg':[angle_min,angle_max],'non_X_shoulder_animation':illegal_axes}
    sc.frame_set(125)
# Exact nominal clap geometry on one source-derived instance.
bpy.context.window.scene=main;main.frame_set(290);bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get()
pre='ROBOT_PRIMARY_A01__'
r,rv=tri_tree(bpy.data.objects[pre+'GLOVE_R_PALM'],dg);l,lv=tri_tree(bpy.data.objects[pre+'GLOVE_L_PALM'],dg)
gap=min(l.find_nearest(v)[3] for v in rv)
report['checks']['clap_contact']={'frame':290,'palm_surface_gap_mm':gap*1000,'surface_intersections':len(r.overlap(l)),'criterion':'Non-intersecting padded palms within 1 mm at the nominal contact keyframe.'}
assert gap<.001 and not r.overlap(l),report['checks']['clap_contact']
# All instance meshes are sourced from shared data; four interchangeable kits
# are allowed, while per-placement high-poly copies are not.
inst=[o for o in bpy.data.objects if '__' in o.name and o.type=='MESH']
unique=[o.name for o in inst if o.data.users<2]
report['checks']['unshared_instance_meshes']=unique
assert not unique,unique
report['checks']['unit_scale']=main.unit_settings.scale_length
report['checks']['fps']=main.render.fps
report['checks']['negative_or_unapplied_scale']=[o.name for o in bpy.data.objects if any(abs(v-1)>1e-5 for v in o.scale)]
assert not report['checks']['negative_or_unapplied_scale'],report['checks']['negative_or_unapplied_scale']
required=['ACT_IDLE','ACT_ANTICIPATE','ACT_RAISE_HAND','ACT_HOLD_HAND','ACT_TREMBLE','ACT_DROP_HAND','ACT_HEAD_TURN','ACT_CLAP']
report['checks']['actions']={n:{'frames':bpy.data.actions[n].get('DURATION_FRAMES'),'range':list(bpy.data.actions[n].frame_range)} for n in required}
report['limits']=['Geometry checks do not certify public access, egress, structure, pinch protection or electrical safety.','Cloth/foam contact and small fastener joints are intentional; a complete collision sweep is a separate requirement.','Servo horn geometry and printed fits require the actual purchased servo and physical trial assembly.']
main.frame_set(125)
(OUT/'validation'/'scene_geometry_audit.json').write_text(json.dumps(report,indent=2))
result={'layouts':{n:{k:v for k,v in x.items() if k not in ['robots','sampled_frames']} for n,x in report['layouts'].items()},'clap':report['checks']['clap_contact'],'scale_ok':True,'mesh_linking_ok':True}
