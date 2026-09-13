"""Editable millimetre prototype parts. Run in an empty Blender process via MCP.

Boolean operands are retained in COLL_PRINT_OPERANDS, hidden in renders. Export
uses evaluated meshes, so STL/3MF do not depend on Blender modifiers. Hardware
clearances are prototype allowances, not certified fits or load ratings.
"""
import bpy, bmesh, math, json, struct, zipfile, hashlib
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'robotic_audience'/'printing'
for folder in [OUT,OUT/'stl',OUT/'3mf']:folder.mkdir(parents=True,exist_ok=True)
SC=bpy.data.scenes.new('SCENE_PRINT_PARTS_MM');bpy.context.window.scene=SC
SC.unit_settings.system='METRIC';SC.unit_settings.scale_length=.001;SC.unit_settings.length_unit='MILLIMETERS'
PARTS=bpy.data.collections.new('COLL_PRINT_PARTS');SC.collection.children.link(PARTS)
OPS=bpy.data.collections.new('COLL_PRINT_OPERANDS');SC.collection.children.link(OPS);OPS.hide_render=True
PRINT=[];seq=0

def finish(o,name):
    o.name=name;o.data.name=name+'_MESH'
    for c in list(o.users_collection):c.objects.unlink(o)
    PARTS.objects.link(o)
    bpy.context.view_layer.objects.active=o;o.select_set(True)
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    return o
def box(name,xyz,size):
    bpy.ops.mesh.primitive_cube_add(size=1,location=xyz);o=bpy.context.object;o.scale=size;return finish(o,name)
def cylinder(name,xyz,r,depth,axis='Z'):
    bpy.ops.mesh.primitive_cylinder_add(vertices=80,radius=r,depth=depth,location=xyz)
    o=bpy.context.object
    if axis=='X':o.rotation_euler.y=math.pi/2
    if axis=='Y':o.rotation_euler.x=math.pi/2
    return finish(o,name)
def boolean(base,tool,operation='DIFFERENCE'):
    global seq
    seq+=1;mod=base.modifiers.new(f'{operation}_{seq:03}','BOOLEAN');mod.operation=operation;mod.solver='EXACT';mod.object=tool
    for c in list(tool.users_collection):c.objects.unlink(tool)
    OPS.objects.link(tool);tool.display_type='WIRE';tool.hide_render=True
    return base
def hole(base,x,y,r,z=10,depth=60):return boolean(base,cylinder(base.name+'_BORE',(x,y,z),r,depth))
def capsule(base,x,y,length,width):
    cut=box(base.name+'_SLOT_MID',(x,y,10),(length-width,width,60))
    boolean(base,cut)
    for dx in [-(length-width)/2,(length-width)/2]:hole(base,x+dx,y,width/2)
def add_part(o,qty,note,orientation='As exported; flat bottom at Z=0',walls=3):
    o['PART_ID']=o.name;o['QTY_PER_ROBOT']=qty;o['DESIGN_MIN_WALL_MM']=walls;o['ASSEMBLY_NOTE']=note
    o['PRINT_ORIENTATION']=orientation;o['MATERIAL']='PETG, 0.2 mm layers, 5 perimeters, 40% gyroid; test one before batch'
    PRINT.append(o);return o

# Axis Z is the shaft/PVC axis in this print file. Install with Z pointing along
# the robot's local X. The lower split collar clamps the end of a 25 mm PVC bar.
p=box('P01_SERVO_PVC_CARRIER',(0,-10,3),(76,88,6))
boolean(p,cylinder('P01_COLLAR_BOSS',(0,-31,8),21,16),'UNION')
hole(p,0,-31,12.7)
boolean(p,box('P01_CLAMP_SPLIT',(-19,-31,10),(38,1.2,30)))
boolean(p,cylinder('P01_M4_PINCH',(-18,-31,10),2.2,50,'Y'))
boolean(p,box('P01_SERVO_WINDOW',(0,0,6),(41,21,30)))
for x in [-25,25]:
    for y in [-5,5]:capsule(p,x,y,5.8,3.4)
for x in [-31,31]:
    for y in [-22,26]:hole(p,x,y,2.2)
add_part(p,2,'25.4 mm split PVC bore; 41 x 21 servo window. Slotted lug screws fit a measured 270-degree positional servo. Confirm actual lug and shaft offsets.',walls=2.5)

# External 608 bearing takes arm bending load. An 8 mm metal axle is bought,
# not printed; a metal horn drives its clamp through the short bolted link.
SHAFT_OFFSET_X=10.0 # Nominal offset from the 41 x 21 mm servo aperture centre.
p=cylinder('P02_BEARING_BRIDGE',(SHAFT_OFFSET_X,0,5),18,10)
for x in [-31,31]:
    for y in [-22,26]:
        v=Vector((x-SHAFT_OFFSET_X,y,0));mid=Vector((SHAFT_OFFSET_X,0,0))+v/2
        beam=box('P02_BRIDGE_WEB',(mid.x,mid.y,3),(v.length+9,10,6));beam.rotation_euler.z=math.atan2(v.y,v.x)
        boolean(p,beam,'UNION')
        boolean(p,cylinder('P02_MOUNT_FOOT',(x,y,3),7,6),'UNION')
        hole(p,x,y,2.2)
hole(p,SHAFT_OFFSET_X,0,4.3)
boolean(p,cylinder('P02_608_POCKET',(SHAFT_OFFSET_X,0,7),11.1,8))
for x in [-13.5,13.5]:hole(p,x+SHAFT_OFFSET_X,0,1.7)
add_part(p,2,'608 bearing pocket 22.2 x 7 mm, 3 mm retaining floor, 8.6 mm axle clearance. Nominal shaft centre +10 mm from servo aperture centre: measure purchased servo and edit SHAFT_OFFSET_X before printing. Use M3 retaining tabs/washers and measured M4 spacer lengths.')

p=cylinder('P03_ARM_AXLE_HUB',(0,0,6),18,12)
boolean(p,box('P03_ARM_TANG',(0,31,3),(24,46,6)),'UNION')
hole(p,0,0,4.1)
boolean(p,box('P03_SHAFT_CLAMP_SPLIT',(-10,0,7),(20,1,30)))
boolean(p,cylinder('P03_M3_PINCH',(-12.5,0,7),1.7,45,'Y'))
for y in [27,44]:hole(p,0,y,1.7)
for x in [-12,12]:hole(p,x,0,1.7)
add_part(p,2,'8.2 mm axle clamp; metal horn adapter fastens at 12 mm radius. M3 through bolts fix a lightweight upper arm to the 24 mm tang. Use an M3 steel pinch bolt; never print the servo spline.')

CANT=math.asin(.248/.300)
p=box('P04_FIXED_ELBOW_SPLINT',(-19,0,2.5),(48,22,5))
q=box('P04_INWARD_FORE_TANG',(19*math.cos(CANT),19*math.sin(CANT),2.5),(48,22,5));q.rotation_euler.z=CANT
boolean(p,q,'UNION')
for t in [-33,-13]:hole(p,t,0,1.7)
for t in [13,33]:hole(p,t*math.cos(CANT),t*math.sin(CANT),1.7)
add_part(p,4,'Two plates per arm sandwich the fixed 55.758-degree inward elbow with M3 bolts/spacers. Flip plates for the opposite arm; fixed cant enables both palms to share a clap arc.',walls=5)

p=box('P05_GLOVE_WRIST_SOCKET',(0,0,15),(56.4,36.4,30))
boolean(p,box('P05_ARM_RECT_SOCKET',(0,0,19),(50.4,30.4,32)))
for x in [-23,23]:
    for y in [-13,13]:boolean(p,box('P05_CUFF_LACING_SLOT',(x,y,2),(5,2,10)))
for y in [-10,10]:boolean(p,cylinder('P05_RETAINING_PIN',(0,y,17),1.7,70,'X'))
add_part(p,2,'50.4 x 30.4 mm rectangular wrist socket; shim thinner arm variants. M3 transverse pins retain the arm. Use P09 to realign the cotton glove with the sagittal plane; sew cuff through base slots.',walls=3)

p=cylinder('P06_PVC_CABLE_CLIP',(0,0,5),16.5,10)
hole(p,0,0,12.7)
boolean(p,box('P06_SNAP_OPENING',(0,16,5),(12,16,30)))
boolean(p,box('P06_TIE_EAR',(22,0,5),(19,15,10)),'UNION')
boolean(p,box('P06_TIE_SLOT',(23,0,5),(4,9,30)))
add_part(p,3,'25.4 mm PVC cable clip with 4 x 9 mm tie slot. Cable management only; do not use as a structural clamp.')

p=box('P07_BRANCH_BOX_BASE',(0,0,22.5),(146,96,45))
boolean(p,box('P07_CAVITY',(0,0,26),(140,90,46)))
for x in [-64,64]:
    for y in [-39,39]:
        boolean(p,cylinder('P07_CORNER_BOSS',(x,y,10),5.5,20),'UNION')
        boolean(p,cylinder('P07_LID_PILOT',(x,y,13),1.35,20))
for x in [-52,52]:
    for y in [-28,28]:hole(p,x,y,2.2,z=3,depth=20)
for x in [-73,73]:boolean(p,cylinder('P07_GROMMET',(x,0,22),5,15,'X'))
add_part(p,1,'Chair-mounted fused 6 V branch enclosure. 10 mm cable grommets, M4 mounting holes, M3 pilot bosses. Use cable glands and insulated terminals; PSU remains in its purchased enclosure.')

p=box('P08_BRANCH_BOX_LID',(0,0,2),(146,96,4))
for x in [-64,64]:
    for y in [-39,39]:hole(p,x,y,1.7)
for y in [-18,-9,0,9,18]:boolean(p,box('P08_VENT_SLOT',(0,y,2),(65,2,20)))
add_part(p,1,'M3 lid screws into P07 pilot holes. Five 2 mm ventilation slots; no mains components inside this printed enclosure.',walls=4)

p=box('P09_FIXED_WRIST_ALIGNMENT',(-13,0,2.5),(34,20,5))
q=box('P09_COUNTER_CANT_TANG',(13*math.cos(CANT),-13*math.sin(CANT),2.5),(34,20,5));q.rotation_euler.z=-CANT
boolean(p,q,'UNION')
for t in [-23,-9]:hole(p,t,0,1.7)
for t in [9,23]:hole(p,t*math.cos(CANT),-t*math.sin(CANT),1.7)
add_part(p,2,'Fixed reverse 55.758-degree wrist bracket keeps the glove parallel to +Y at neutral shoulder elevation. Flip for left arm. Use padded cloth contact surfaces, not exposed printed plastic.',walls=5)

# Evaluated mesh export, explicit millimetres, and measured topology checks.
reports=[]
for part in PRINT:
    bpy.context.view_layer.update();deps=bpy.context.evaluated_depsgraph_get()
    em=bpy.data.meshes.new_from_object(part.evaluated_get(deps))
    bm=bmesh.new();bm.from_mesh(em);bmesh.ops.transform(bm,matrix=part.matrix_world,verts=list(bm.verts))
    bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.00001)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bmesh.ops.triangulate(bm,faces=list(bm.faces))
    minz=min(v.co.z for v in bm.verts)
    for v in bm.verts:v.co.z-=minz
    bm.verts.ensure_lookup_table();bm.faces.ensure_lookup_table()
    for i,v in enumerate(bm.verts):v.index=i
    verts=[tuple(float(x) for x in v.co) for v in bm.verts];tris=[tuple(v.index for v in f.verts) for f in bm.faces]
    manifold=all(e.is_manifold for e in bm.edges)
    volume=bm.calc_volume(signed=True)
    extent=[max(v[i] for v in verts)-min(v[i] for v in verts) for i in range(3)]
    seen=set();components=0
    for v in bm.verts:
        if v.index in seen:continue
        components+=1;stack=[v];seen.add(v.index)
        while stack:
            q=stack.pop()
            for edge in q.link_edges:
                a=edge.other_vert(q)
                if a.index not in seen:seen.add(a.index);stack.append(a)
    assert manifold and volume>0 and components==1,(part.name,manifold,volume,components)
    path=OUT/'stl'/(part.name+'.stl')
    with path.open('wb') as f:
        f.write((part.name+' | units: millimetres | prototype').encode().ljust(80,b' ')[:80]);f.write(struct.pack('<I',len(tris)))
        for face,tri in zip(bm.faces,tris):f.write(struct.pack('<12fH',*face.normal,*verts[tri[0]],*verts[tri[1]],*verts[tri[2]],0))
    xml='<?xml version="1.0" encoding="UTF-8"?><model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02"><metadata name="Title">'+part.name+'</metadata><resources><object id="1" type="model"><mesh><vertices>'
    xml+=''.join(f'<vertex x="{x:.6f}" y="{y:.6f}" z="{z:.6f}"/>' for x,y,z in verts)
    xml+='</vertices><triangles>'+''.join(f'<triangle v1="{a}" v2="{b}" v3="{c}"/>' for a,b,c in tris)+'</triangles></mesh></object></resources><build><item objectid="1"/></build></model>'
    with zipfile.ZipFile(OUT/'3mf'/(part.name+'.3mf'),'w',zipfile.ZIP_DEFLATED) as z:
        z.writestr('[Content_Types].xml','<?xml version="1.0"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>')
        z.writestr('_rels/.rels','<?xml version="1.0"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>')
        z.writestr('3D/3dmodel.model',xml)
    reports.append({'id':part.name,'dimensions_mm':extent,'triangles':len(tris),'volume_cm3':volume/1000,'watertight':manifold,'connected_components':components,'quantity_per_robot':part['QTY_PER_ROBOT'],'quantity_for_primary_3':part['QTY_PER_ROBOT']*3,'quantity_for_comparison_4':part['QTY_PER_ROBOT']*4,'design_min_wall_mm':part['DESIGN_MIN_WALL_MM'],'print_orientation':part['PRINT_ORIENTATION'],'note':part['ASSEMBLY_NOTE'],'stl_sha256':hashlib.sha256(path.read_bytes()).hexdigest()})
    bm.free();bpy.data.meshes.remove(em)

# Keep native parts at their functional origins. Display offsets use collection
# instances in a separate overview scene, leaving booleans and dimensions editable.
SC['STATUS']='Prototype fits, loading, spring preload and fasteners require physical verification.'
SC['UNIT_CONVENTION']='Mesh coordinates and exports are millimetres; installation scene uses metres.'
SC['PART_COUNT']=len(PRINT)
for o in OPS.objects:o.hide_set(True)
# Evaluated overview copies keep the editable boolean parts at their own origins.
overview=bpy.data.scenes.new('SCENE_PRINT_OVERVIEW_MM');overview.use_fake_user=True
overview.unit_settings.system='METRIC';overview.unit_settings.scale_length=.001
oc=bpy.data.collections.new('COLL_PRINT_OVERVIEW');overview.collection.children.link(oc)
for i,part in enumerate(PRINT):
    bpy.context.view_layer.update();em=bpy.data.meshes.new_from_object(part.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    em.transform(part.matrix_world)
    q=bpy.data.objects.new(part.name+'_OVERVIEW',em);oc.objects.link(q);q.location=((i%3)*185,(i//3)*150,0)
SC.use_fake_user=True
bpy.context.window.scene=overview
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'robotic_audience_print_parts.blend'))
(OUT/'print_manifest.json').write_text(json.dumps({'units':'mm','material':'PETG','parts':reports,'not_yet_verified':['Physical servo fit','Bearing press/slip fit','Strength and fatigue','Thermal duty cycle']},indent=2))
result={'parts':len(PRINT),'all_watertight':True,'all_single_component':True,'blend':str(OUT/'robotic_audience_print_parts.blend')}
