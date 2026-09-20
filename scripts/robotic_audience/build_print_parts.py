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

# Axis Z is the shoulder axis in this print file. Install with Z pointing along
# the robot's local X. The 2020 shoulder crossbar runs along that same axis, so
# square bores through Z clamp it. Hardware envelopes come from the datasheets
# quoted in ../../robotic_audience/fabrication/README.md.
SERVO_WIN_W, SERVO_WIN_H = 45.4, 24.9   # Feetech STS3215 body 45.2 x 24.7 plus 0.2
EXT = 20.2                              # 2020 extrusion plus clamp clearance
BEAR_R, BEAR_W = 11.1, 8.0              # 608 outer 22 -> 22.2 pocket, 7 wide
BEAR_SPACING = 44.0                     # bearing centres, straddling the arm hub
AXLE_R = 4.1                            # 8 mm shaft -> 8.2 bore
TUBE_R = 8.1                            # 16 mm arm tube -> 16.2 bore
CANT = math.asin(.248 / .300)

p = box('P01_SERVO_CROSSBAR_CARRIER', (0, -12, 3), (84, 96, 6))
boolean(p, box('P01_COLLAR_BOSS', (0, -40, 11), (46, 36, 22)), 'UNION')
boolean(p, box('P01_EXT_BORE', (0, -40, 11), (EXT, EXT, 80)))
boolean(p, box('P01_CLAMP_SPLIT', (-23, -40, 13), (46, 1.2, 80)))
boolean(p, cylinder('P01_M4_PINCH', (-17, -40, 13), 2.2, 70, 'Y'))
boolean(p, box('P01_SERVO_WINDOW', (0, 6, 6), (SERVO_WIN_W, SERVO_WIN_H, 80)))
for x in [-29, 29]:
    for y in [0, 12]: capsule(p, x, y, 6.0, 3.4)
for x in [-36, 36]:
    for y in [-28, 32]: hole(p, x, y, 2.2)
add_part(p, 2, 'Clamps the 2020 shoulder crossbar through a split square collar and carries one STS3215. The 45.4 x 24.9 window is the STS3215 body plus 0.2 clearance; the old 41 x 21 window fits a DS3218 only. Measure the purchased servo lug pattern before printing six.', walls=2.5)

# Defect 3: a single bearing rigidly coupled to the servo horn side-loads the
# gearbox. Two 608s straddle the arm hub and take all bending; the servo reaches
# the axle only through the Oldham coupling below, so it transmits torque alone.
p = box('P02_TWIN_BEARING_STRADDLE', (-38, 0, 44), (14, 70, 88))
for z in (18, 18 + BEAR_SPACING):
    boolean(p, box('P02_ARM_%d' % int(z), (-8, 0, z), (74, 70, 14)), 'UNION')
for z in (18, 18 + BEAR_SPACING):
    boolean(p, cylinder('P02_608_POCKET_%d' % int(z), (0, 0, z), BEAR_R, BEAR_W))
boolean(p, cylinder('P02_AXLE_CLEAR', (0, 0, 44), AXLE_R + 0.4, 140))
for y in [-28, 32]:
    for z in [14, 74]:
        boolean(p, cylinder('P02_FOOT_BOLT_%d_%d' % (int(y), int(z)), (-38, y, z), 2.2, 60, 'X'))
add_part(p, 2, 'Two 608 pockets on 44 mm centres straddling P03, bolted to the P01 plate through the back web. The bearings carry the arm bending load; the printed part only locates them.')

p = cylinder('P03_ARM_AXLE_HUB', (0, 0, 44), 15, BEAR_SPACING - 2 * BEAR_W - 2)
boolean(p, cylinder('P03_TUBE_SOCKET', (0, 34, 44), TUBE_R + 4.5, 68, 'Y'), 'UNION')
boolean(p, cylinder('P03_TUBE_BORE', (0, 42, 44), TUBE_R, 76, 'Y'))
boolean(p, cylinder('P03_AXLE_BORE', (0, 0, 44), AXLE_R, 80))
boolean(p, box('P03_CLAMP_SPLIT', (-11, 0, 44), (22, 1.0, 80)))
boolean(p, cylinder('P03_M3_PINCH', (-12.5, 0, 44), 1.7, 60, 'Y'))
for z in [36, 52]:
    boolean(p, cylinder('P03_TUBE_PIN_%d' % z, (0, 48, z), 1.7, 60, 'X'))
add_part(p, 2, 'Clamps the 8 mm axle between the two bearings and receives the 16 mm aluminium arm tube. Use a steel M3 pinch bolt plus two transverse pins through the tube; never print a load-bearing axle.')

# Oldham coupling, three pieces. The floating disc lets the servo shaft and the
# bearing axis sit slightly off-centre, which print tolerance guarantees.
p = cylinder('P10A_OLDHAM_SERVO_HUB', (0, 0, 5), 18, 10)
boolean(p, box('P10A_TENON', (0, 0, 13), (36, 7.6, 8)), 'UNION')
boolean(p, cylinder('P10A_HORN_CLEAR', (0, 0, 3), 6.5, 30))
for r in [12, -12]:
    hole(p, r, 0, 1.7, z=5, depth=40)
add_part(p, 2, 'Bolts to the purchased metal servo horn. The 7.6 mm tenon drives P10B. Do not print the servo spline itself.')

p = cylinder('P10B_OLDHAM_FLOATING_DISC', (0, 0, 6), 18, 12)
boolean(p, box('P10B_SLOT_A', (0, 0, 10.6), (48, 8.0, 5)))
boolean(p, box('P10B_SLOT_B', (0, 0, 1.4), (8.0, 48, 5)))
add_part(p, 2, 'Slots at 90 degrees on opposite faces. It floats: do not bolt it to anything. Aim for 0.2 mm side clearance on each tenon and sand to fit.')

p = cylinder('P10C_OLDHAM_AXLE_HUB', (0, 0, 5), 18, 10)
boolean(p, box('P10C_TENON', (0, 0, 13), (7.6, 36, 8)), 'UNION')
boolean(p, cylinder('P10C_AXLE_BORE', (0, 0, 7), AXLE_R, 40))
boolean(p, box('P10C_CLAMP_SPLIT', (-11, 0, 5), (22, 1.0, 40)))
boolean(p, cylinder('P10C_M3_PINCH', (-12.5, 0, 5), 1.7, 50, 'Y'))
add_part(p, 2, 'Clamps the 8 mm axle. Its tenon sits 90 degrees from P10A so the pair cancels radial offset instead of fighting it.')

p = box('P04_FIXED_ELBOW_SPLINT', (-19, 0, 2.5), (48, 24, 5))
q = box('P04_INWARD_FORE_TANG', (19 * math.cos(CANT), 19 * math.sin(CANT), 2.5), (48, 24, 5))
q.rotation_euler.z = CANT
boolean(p, q, 'UNION')
for u in [-33, -13]:
    hole(p, u, 0, 1.7)
for u in [13, 33]:
    hole(p, u * math.cos(CANT), u * math.sin(CANT), 1.7)
add_part(p, 4, 'Two plates per arm sandwich the fixed 55.758-degree inward elbow between the two 16 mm tubes. Flip for the opposite arm. This fold is what lets both palms reach the centreline from a single shoulder axis.', walls=5)

p = box('P05_GLOVE_WRIST_SOCKET', (0, 0, 16), (52, 40, 32))
boolean(p, cylinder('P05_TUBE_BORE', (0, 0, 22), TUBE_R, 44))
for x in [-21, 21]:
    for y in [-14, 14]:
        boolean(p, box('P05_CUFF_LACING_SLOT', (x, y, 2), (5, 2, 14)))
for y in [-11, 11]:
    boolean(p, cylinder('P05_RETAINING_PIN', (0, y, 20), 1.7, 80, 'X'))
add_part(p, 2, '16.2 mm bore for the arm tube, M3 transverse pins, and base slots to sew on the cotton glove cuff. Pad the palm with EVA; printed plastic must not be the clapping surface.', walls=3)

p = box('P06_EXTRUSION_CABLE_CLIP', (0, 0, 6), (34, 30, 12))
boolean(p, box('P06_EXT_BORE', (0, 0, 6), (EXT, EXT, 40)))
boolean(p, box('P06_SNAP_OPENING', (0, 16, 6), (11, 18, 40)))
boolean(p, box('P06_TIE_EAR', (23, 0, 6), (18, 15, 12)), 'UNION')
boolean(p, box('P06_TIE_SLOT', (24, 0, 6), (4, 9, 40)))
add_part(p, 3, 'Snaps onto 2020 with a 4 x 9 mm tie slot. Cable management only; not a structural clamp.')

p = box('P07_BRANCH_BOX_BASE', (0, 0, 20), (118, 86, 40))
boolean(p, box('P07_CAVITY', (0, 0, 24), (112, 80, 42)))
for x in [-50, 50]:
    for y in [-34, 34]:
        boolean(p, cylinder('P07_CORNER_BOSS_%d_%d' % (x, y), (x, y, 10), 5.5, 20), 'UNION')
for x in [-50, 50]:
    for y in [-34, 34]:
        boolean(p, cylinder('P07_LID_PILOT_%d_%d' % (x, y), (x, y, 14), 1.35, 26))
for x in [-40, 40]:
    for y in [-24, 24]:
        hole(p, x, y, 2.2, z=3, depth=26)
for x in [-59, 59]:
    boolean(p, cylinder('P07_GROMMET_%d' % x, (x, 0, 20), 5, 24, 'X'))
add_part(p, 1, 'Frame-mounted enclosure for one ATmega32U4 board and its 1 k half-duplex resistor. Extra-low-voltage only: the 12 V branch fuse and the PSU stay in their purchased enclosures.')

p = box('P08_BRANCH_BOX_LID', (0, 0, 2), (118, 86, 4))
for x in [-50, 50]:
    for y in [-34, 34]:
        hole(p, x, y, 1.7)
for y in [-16, -8, 0, 8, 16]:
    boolean(p, box('P08_VENT_SLOT_%d' % y, (0, y, 2), (56, 2, 24)))
add_part(p, 1, 'M3 lid screws into the P07 pilot bosses. Five vent slots; no mains components inside a printed enclosure.', walls=4)

p = box('P09_FIXED_WRIST_ALIGNMENT', (-13, 0, 2.5), (34, 22, 5))
q = box('P09_COUNTER_CANT_TANG', (13 * math.cos(CANT), -13 * math.sin(CANT), 2.5), (34, 22, 5))
q.rotation_euler.z = -CANT
boolean(p, q, 'UNION')
for u in [-23, -9]:
    hole(p, u, 0, 1.7)
for u in [9, 23]:
    hole(p, u * math.cos(CANT), -u * math.sin(CANT), 1.7)
add_part(p, 2, 'Reverses the fixed elbow cant at the wrist so the glove stays in the sagittal plane. Flip for the left arm.', walls=5)

# Defect 1: the counterbalance is mandatory, not decorative. k*a*b = m*g*r with
# a = b = 85 mm and k = 173 N/m balances a 356 g arm at every elevation. The
# tension is carried by a 2020 anchor post, not by this printed hook.
p = box('P11_SPRING_HOOK', (0, 0, 7), (40, 38, 14))
boolean(p, box('P11_EXT_SADDLE', (0, -13, 7), (EXT, EXT, 40)))
boolean(p, cylinder('P11_ANCHOR_EYE', (0, 12, 7), 2.6, 60, 'X'))
for x in [-14, 14]:
    hole(p, x, -13, 2.2, z=7, depth=40)
add_part(p, 2, 'Saddles the 2020 anchor post 85 mm above the shoulder axis and takes the spring eye on a 5 mm steel pin. Set preload only after weighing the finished arm, and rescale k so k*a*b still equals m*g*r.', walls=4)

# Defect 4: the hand bottoms out 121 mm above the seat, so the brief's finger
# recess was never reachable at any elevation. The platform meets the hand instead.
p = box('P12_THIGH_PLATFORM_BRACKET', (0, 0, 9), (60, 120, 18))
boolean(p, box('P12_EXT_SADDLE', (0, -42, 9), (EXT, EXT, 50)))
boolean(p, box('P12_SHELF', (0, 36, 15), (60, 52, 6)), 'UNION')
for y in [-52, -32]:
    hole(p, 0, y, 2.2, z=9, depth=50)
for x in [-22, 22]:
    for y in [22, 50]:
        hole(p, x, y, 1.7, z=18, depth=30)
add_part(p, 2, 'Two per seated robot. Clamps the 2020 chair rail and carries the platform so its top face lands at Z = 571; 10 mm of EVA on top puts the contact face at 581, the left park height.')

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
