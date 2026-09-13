"""Broad phase + exact triangle checks for the primary moving rigid assembly."""
import bpy,json
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT=Path(__file__).resolve().parents[2]
s=bpy.data.scenes['SCENE_INSTALLATION_3'];bpy.context.window.scene=s;s.frame_set(1)
def worldmesh(o,dg):
    e=o.evaluated_get(dg);m=e.to_mesh();v=[e.matrix_world@p.co for p in m.vertices];f=[list(p.vertices) for p in m.polygons];e.to_mesh_clear()
    lo=tuple(min(p[i] for p in v) for i in range(3));hi=tuple(max(p[i] for p in v) for i in range(3))
    return (lo,hi,v,f)
def overlap(a,b):return all(a[0][i]<b[1][i]-.0001 and b[0][i]<a[1][i]-.0001 for i in range(3))
def own(o):return o.name.split('__')[0] if '__' in o.name else None
def moving(o):
    if not own(o):return False
    p=o
    while p:
        if p.parent_type=='BONE' and p.parent_bone in ['SHOULDER_RAISE_R','SHOULDER_CLAP_L']:return True
        p=p.parent
    return False
obs=[o for o in s.objects if o.type in {'MESH','CURVE'} and o.visible_get(view_layer=s.view_layers[0]) and not o.hide_render]
arms=[o for o in obs if moving(o) and not any(t in o.name for t in ['SLEEVE','CUFF','ELASTIC','SEAM'])]
fixed=[o for o in obs if not moving(o) and ('__' not in o.name or o.get('PART_CATEGORY')=='HEAD' or 'CHAIR_' in o.name)]
dg=bpy.context.evaluated_depsgraph_get();cache={o:worldmesh(o,dg) for o in fixed};trees={}
events=[];samples=sorted(set(range(1,361,3))|{90,95,125,185,233,246,282,290,293,295,324,327,329,360});pairs=set()
for frame in samples:
    s.frame_set(frame);bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get()
    ma={o:worldmesh(o,dg) for o in arms}
    for o,a in ma.items():
        for q,b in cache.items():
            if own(o)==own(q) and not (q.get('PART_CATEGORY')=='HEAD' or ('CHAIR_' in q.name and 'GLOVE' in o.name)):continue
            if not overlap(a,b):continue
            if q not in trees:trees[q]=BVHTree.FromPolygons(b[2],b[3])
            if BVHTree.FromPolygons(a[2],a[3]).overlap(trees[q]):
                key=(o.name,q.name)
                if key not in pairs:pairs.add(key);events.append({'frame':frame,'moving':o.name,'obstacle':q.name})
    # Other audience members' moving geometry. Intended palms within one robot are checked separately.
    ml=list(ma.items())
    for i,(o,a) in enumerate(ml):
        for q,b in ml[i+1:]:
            if own(o)==own(q) or not overlap(a,b):continue
            if BVHTree.FromPolygons(a[2],a[3]).overlap(BVHTree.FromPolygons(b[2],b[3])):
                key=(o.name,q.name)
                if key not in pairs:pairs.add(key);events.append({'frame':frame,'moving':o.name,'obstacle':q.name})
s.frame_set(125)
report={'scene':s.name,'sample_count':len(samples),'moving_objects':len(arms),'obstacle_objects':len(fixed),'rigid_intersection_pairs':events,'limits':['Sampled triangle intersections, not continuous swept-volume certification.','Own soft sleeves, cuffs and elastic excluded; intentional mounting contacts excluded.','Physical tolerances, cloth motion and actual servo behavior require a bench prototype.']}
(ROOT/'robotic_audience/validation/motion_clearance.json').write_text(json.dumps(report,indent=2))
result=report
