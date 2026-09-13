"""Future Alumni Lecture — generated only from robotic_audience_blender_design_brief.md.

Run through Blender MCP with runpy.run_path(..., init_globals={'BUILD_LOD': 0 or 1}).
The default scene is replaced in memory; generated files live in robotic_audience/.
Lengths in metres. Blender 5.2 tested; procedural textures need no external assets.
"""
import bpy, math, json, hashlib, random, sys
from pathlib import Path
from mathutils import Vector, Matrix

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'robotic_audience'
OUT.mkdir(parents=True, exist_ok=True)
(OUT/'validation').mkdir(exist_ok=True)
(OUT/'previews').mkdir(exist_ok=True)
LOD = globals().get('BUILD_LOD', 1)
random.seed(3218)
BRIEF = ROOT / 'robotic_audience_blender_design_brief.md'
# Interactive MCP: reset with read_homefile in a separate call before this script,
# so Blender has returned to its event loop and rebuilt its context.
S = bpy.context.scene
S.name = 'SCENE_INSTALLATION_6'
S.unit_settings.system = 'METRIC'
S.unit_settings.scale_length = 1.0
S.unit_settings.length_unit = 'METERS'
S.render.fps = 30
S.eevee.shadow_pool_size = '1024'
S.frame_start = 1
S.frame_end = 360
S['SOURCE_OF_TRUTH'] = BRIEF.name
S['SOURCE_SHA256'] = hashlib.sha256(BRIEF.read_bytes()).hexdigest()
S['ROOM_INTERNAL_M'] = [3.0, 3.0, 3.0]
S['LAYOUT_STATUS'] = 'Geometric design study; venue egress/access review and physical load tests still required.'

def collection(name, parent=None, render=True):
    c = bpy.data.collections.new(name)
    (parent or S.collection).children.link(c)
    c.hide_render = not render
    return c

COL = {n: collection('COLL_' + n, render=n != 'GUIDES_NONRENDER') for n in
       ['ENVIRONMENT','STAGE','ROBOT_MASTER','ROBOT_INSTANCES','CABLES','LIGHTS','CAMERAS','GUIDES_NONRENDER']}
C6 = collection('LAYOUT_INSTALLATION_6', COL['ROBOT_INSTANCES'])
C4 = collection('LAYOUT_ACCESSIBLE_4', COL['ROBOT_INSTANCES'])
C3 = collection('LAYOUT_PRIMARY_3', COL['ROBOT_INSTANCES'])
WIRE6 = collection('CABLES_INSTALLATION_6', COL['CABLES'])
WIRE4 = collection('CABLES_ACCESSIBLE_4', COL['CABLES'])
WIRE3 = collection('CABLES_PRIMARY_3', COL['CABLES'])
ACTIVE = COL['ENVIRONMENT']

def move(o, c=None):
    for old in list(o.users_collection): old.objects.unlink(o)
    (c or ACTIVE).objects.link(o)
    return o

def finish(o, name, material=None, parent=None, c=None):
    o.name = name
    if o.data: o.data.name = name + '_DATA'
    move(o,c)
    if material: o.data.materials.append(material)
    if parent:
        bpy.context.view_layer.update()
        mw = o.matrix_world.copy()
        o.parent = parent
        o.matrix_world = mw
    o.rotation_mode = 'XYZ'
    return o

def empty(name, loc=(0,0,0), parent=None, c=None):
    o = bpy.data.objects.new(name,None)
    (c or ACTIVE).objects.link(o)
    o.location = loc
    o.empty_display_size = .04
    if parent: o.parent=parent
    return o

def material(name,color,rough=.5,metal=0,texture=0):
    m=bpy.data.materials.new(name); m.use_nodes=True
    m.diffuse_color=(*color,1)
    p=m.node_tree.nodes.get('Principled BSDF')
    p.inputs['Base Color'].default_value=(*color,1)
    p.inputs['Roughness'].default_value=rough
    p.inputs['Metallic'].default_value=metal
    if texture and LOD:
        n=m.node_tree.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=texture
        n.inputs['Detail'].default_value=2
        b=m.node_tree.nodes.new('ShaderNodeBump'); b.inputs['Strength'].default_value=.23
        b.inputs['Distance'].default_value=.0008
        m.node_tree.links.new(n.outputs['Fac'],b.inputs['Height'])
        m.node_tree.links.new(b.outputs['Normal'],p.inputs['Normal'])
    return m

M={}
M['gown']=material('MAT_GOWN_BLACK',(.021,.021,.022),.81,texture=380)
M['chair']=material('MAT_CHAIR_GREEN',(.041,.115,.080),.45,.15,80)
M['pvc']=material('MAT_PVC_OFFWHITE',(.64,.63,.54),.38)
M['glove']=material('MAT_GLOVE_WHITE',(.72,.735,.69),.9,texture=500)
M['servo']=material('MAT_SERVO_BLACK',(.019,.022,.025),.35)
M['metal']=material('MAT_LINKAGE_METAL',(.46,.49,.51),.32,.8,230)
M['orange']=material('MAT_WIRE_ORANGE',(.48,.135,.035),.65)
M['wall']=material('MAT_WALL_PLASTER',(.13,.145,.15),.88,texture=120)
M['floor']=material('MAT_FLOOR_DARK_GREY',(.049,.057,.060),.92,texture=180)
M['wire']=material('MAT_CABLE_BLACK',(.012,.014,.015),.75)
M['wood']=material('MAT_LECTERN_WORN_WOOD',(.18,.125,.077),.65,texture=85)
M['human']=material('MAT_PARTICIPANT_SILHOUETTE',(.034,.045,.052),.91)
M['foam']=material('MAT_FOAM_CUT_EDGE',(.46,.45,.39),.94,texture=180)
M['seam']=material('MAT_COTTON_SEAM',(.37,.39,.35),.94,texture=500)
M['webbing']=material('MAT_WEBBING_CHARCOAL',(.039,.042,.040),.91,texture=420)
M['pcb']=material('MAT_PCB_PETROL_GREEN',(.012,.082,.076),.42,.12)
M['copper']=material('MAT_EXPOSED_COPPER',(.40,.17,.061),.43,.72)
M['cyanwire']=material('MAT_CABLE_DESATURATED_TEAL',(.025,.19,.19),.61)
M['screen']=material('MAT_PROJECTION_COOL',(.25,.32,.35),.82)
M['screen'].node_tree.nodes.get('Principled BSDF').inputs['Emission Color'].default_value=(.20,.30,.34,1)
M['screen'].node_tree.nodes.get('Principled BSDF').inputs['Emission Strength'].default_value=.35
M['diffuser']=material('MAT_LIGHT_DIFFUSER',(.7,.74,.74),.45)
M['diffuser'].node_tree.nodes.get('Principled BSDF').inputs['Emission Color'].default_value=(.78,.85,.9,1)
M['diffuser'].node_tree.nodes.get('Principled BSDF').inputs['Emission Strength'].default_value=2
M['clay']=material('MAT_LOD0_CLAY',(.42,.43,.42),.8)

def cube(name,loc,size,mat,bevel=.005,parent=None,c=None):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o=bpy.context.object; o.scale=size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    finish(o,name,mat,parent,c)
    if bevel:
        b=o.modifiers.new('EDGE_SOFTENING','BEVEL'); b.width=bevel;b.segments=3 if LOD else 1
        o.modifiers.new('FACE_NORMALS','WEIGHTED_NORMAL')
    return o

def rod(name,a,b,r,mat,parent=None,vertices=16,c=None):
    a,b=Vector(a),Vector(b); d=b-a
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices,radius=r,depth=d.length,location=(a+b)/2)
    o=bpy.context.object; o.rotation_euler=d.to_track_quat('Z','Y').to_euler()
    finish(o,name,mat,parent,c)
    for p in o.data.polygons:p.use_smooth=True
    return o

def ball(name,loc,size,mat,parent=None,c=None):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16,ring_count=8,radius=1,location=loc)
    o=bpy.context.object;o.scale=size
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    finish(o,name,mat,parent,c)
    for p in o.data.polygons:p.use_smooth=True
    return o

def cable(name,pts,r,mat,parent=None,c=None,poly=False):
    d=bpy.data.curves.new(name+'_DATA','CURVE');d.dimensions='3D';d.resolution_u=6
    d.bevel_depth=r;d.bevel_resolution=2
    sp=d.splines.new('POLY' if poly else 'BEZIER')
    if poly:
        sp.points.add(len(pts)-1)
        for p,co in zip(sp.points,pts):p.co=(*co,1)
    else:
        sp.bezier_points.add(len(pts)-1)
        for p,co in zip(sp.bezier_points,pts):
            p.co=co;p.handle_left_type='AUTO';p.handle_right_type='AUTO'
    o=bpy.data.objects.new(name,d);(c or ACTIVE).objects.link(o);d.materials.append(mat)
    if parent:
        bpy.context.view_layer.update();mw=o.matrix_world.copy();o.parent=parent;o.matrix_world=mw
    return o

def label(name,body,loc,size,mat,rot=(math.pi/2,0,0),c=None):
    d=bpy.data.curves.new(name+'_DATA','FONT');d.body=body;d.size=size;d.extrude=0;d.align_x='CENTER'
    o=bpy.data.objects.new(name,d);(c or ACTIVE).objects.link(o)
    o.location=loc;o.rotation_euler=rot;d.materials.append(mat)
    return o

def mesh(name,verts,faces,mat,parent=None):
    d=bpy.data.meshes.new(name+'_DATA');d.from_pydata(verts,[],faces);d.update()
    o=bpy.data.objects.new(name,d);ACTIVE.objects.link(o);d.materials.append(mat)
    if parent:
        bpy.context.view_layer.update();mw=o.matrix_world.copy();o.parent=parent;o.matrix_world=mw
    return o

def pcb(name,center,width,height,parent=None,variant=None):
    x,y,z=center
    result=[]
    result.append(cube(name+'_BOARD',(x,y,z),(width,.002,height),M['pcb'],.001,parent))
    for row in range(3):
        cz=z-height*.31+row*height*.30
        result.append(cube(name+'_IC_'+str(row),(x,y+.003,cz),(width*.32,.004,height*.15),M['servo'],.001,parent))
        for side in [-1,1]:
            for j in range(3):
                result.append(cube(name+'_PIN_'+str(row)+'_'+str(side)+'_'+str(j),(x+side*width*.20,y+.0025,cz+(j-1)*height*.04),(width*.075,.002,.001),M['metal'],.0002,parent))
        result.append(cable(name+'_TRACE_'+str(row),[(x-width*.32,y+.0015,cz),(x-width*.40,y+.0015,cz),(x-width*.40,y+.0015,cz+height*.17),(x+width*.29,y+.0015,cz+height*.17)],.00045,M['copper'],parent,poly=True))
    for dx in [-width*.40,width*.40]:
        for dz in [-height*.42,height*.42]:
            result.append(rod(name+'_MOUNT_'+str(dx)+'_'+str(dz),(x+dx,y-.003,z+dz),(x+dx,y+.005,z+dz),.0018,M['metal'],parent,12))
    if variant is not None:
        for o in result:head_detail(o,variant)
    return result

def camera(name,loc,target,lens):
    d=bpy.data.cameras.new(name+'_DATA');d.lens=lens;d.clip_start=.01;d.clip_end=100
    o=bpy.data.objects.new(name,d);COL['CAMERAS'].objects.link(o)
    o.location=loc;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()
    return o

def area(name,loc,target,energy,color,size,sy=None):
    d=bpy.data.lights.new(name+'_DATA','AREA');d.energy=energy;d.color=color;d.shape='RECTANGLE'
    d.size=size;d.size_y=sy or size
    o=bpy.data.objects.new(name,d);COL['LIGHTS'].objects.link(o);o.location=loc
    o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()
    return o

cube('ROOM_FLOOR',(0,0,-.035),(3.12,3.12,.07),M['floor'],.005)
cube('ROOM_WALL_POS_Y',(0,1.53,1.5),(3.12,.06,3),M['wall'],0)
cube('ROOM_WALL_NEG_X',(-1.53,0,1.5),(.06,3,3),M['wall'],0)
cube('ROOM_WALL_POS_X',(1.53,0,1.5),(.06,3,3),M['wall'],0)
ceiling=cube('ROOM_CEILING',(0,0,3.03),(3.12,3.12,.06),M['wall'],0)
ceiling['INNER_FACE_Z_M']=3.0
for x in [-.72,.72]:
    cube('CEILING_STRIP_'+('L' if x<0 else 'R'),(x,0,2.962),(.065,1.35,.045),M['servo'])
    cube('CEILING_DIFFUSER_'+('L' if x<0 else 'R'),(x,0,2.934),(.055,1.32,.005),M['diffuser'],.002)
    l=area('LIGHT_CEILING_'+('L' if x<0 else 'R'),(x,0,2.89),(x,0,0),145,(.88,.93,1),.1,1.3)
    l['CCT_K']=4300
for x in [-1.43,1.43]:
    cube('ENTRY_CURTAIN_'+('L' if x<0 else 'R'),(x,-1.49,1.46),(.12,.035,2.92),M['gown'])
normal=empty('LIGHT_STATE_NORMAL',c=COL['LIGHTS']);normal['FRONT_MULTIPLIER']=1.0
shout=empty('LIGHT_STATE_SHOUT',c=COL['LIGHTS']);shout['FRONT_MULTIPLIER']=1.35;shout['TRANSITION_FRAMES']=5
front=area('LIGHT_FRONT_WHITE',(0,1.4,2.55),(0,-.5,.95),160,(.88,.95,1),1.6,.8)
for f,e in [(1,160),(60,160),(65,216),(225,216),(235,160),(300,160)]:
    front.data.energy=e;front.data.keyframe_insert('energy',frame=f)
front.data.animation_data.action.name='ACT_LIGHT_SHOUT_FRONT'
red=area('LIGHT_REAR_WARNING_RED',(0,-1.32,2.05),(0,.3,1.2),0,(.45,.035,.025),1.8,.5)
for f,e in [(1,0),(60,0),(65,25),(225,25),(235,0),(300,0)]:
    red.data.energy=e;red.data.keyframe_insert('energy',frame=f)
red.data.animation_data.action.name='ACT_LIGHT_SHOUT_REAR'
area('LIGHT_ENTRY_FILL',(0,-2.4,2.3),(0,.2,1),70,(.74,.83,1),2,2)
proj=area('LIGHT_PROJECTION',(0,.82,2.25),(0,1.49,1.95),30,(.7,.84,1),.8,.5);proj['CCT_K']=6250

ACTIVE=COL['STAGE']
lect=empty('LECTERN',(0,0,0));lect['PLACEMENT_M']=[0,1.05,0]
cube('LECTERN_BASE',(0,1.05,.025),(.4,.35,.05),M['wood'],.009,lect)
cube('LECTERN_COLUMN',(0,1.08,.52),(.13,.16,1.0),M['wood'],.008,lect)
cube('LECTERN_TOP',(0,1.05,1.03),(.40,.35,.045),M['wood'],.009,lect)
cube('LECTERN_SCRIPT_SURFACE',(0,1.04,1.056),(.27,.21,.004),M['servo'],.002,lect)
rod('LECTERN_MIC_STEM',(.12,1.1,1.055),(.12,1.12,1.26),.004,M['wire'],lect)
ball('LECTERN_MIC_CAP',(.12,1.12,1.27),(.012,.012,.024),M['servo'],lect)
cube('CARD_READER',(-.11,1.09,1.063),(.06,.085,.009),M['servo'],.005,lect)
cube('PROJECTION_FIELD',(0,1.497,2.1),(1.7,.002,.78),M['screen'],0)
for k in range(3):
    pts=[(-.68+j*.055,1.492,1.89+k*.16+.024*math.sin(j*1.35+k)*math.sin(j*.25)) for j in range(26)]
    cable('PROJECTION_WAVEFORM_'+str(k),pts,.0018,M['pvc'],poly=True)
for x in [-.73,.73]:
    for z in [1.81,2.4]:
        sign=1 if x<0 else -1
        cable('PROJECTION_BRACKET_'+str(x)+'_'+str(z),[(x,1.49,z+.05*(1 if z<2 else -1)),(x,1.49,z),(x+.07*sign,1.49,z)],.0025,M['pvc'],poly=True)
# One anonymous standing participant, facing -Y; no seated humans.
person=empty('PARTICIPANT_STANDING',(0,0,0));person['HEIGHT_M']=1.70
for side,x in [('L',-.09),('R',.09)]:
    rod('PARTICIPANT_LEG_'+side,(x,1.35,.10),(x,1.35,.88),.062,M['human'],person)
    ball('PARTICIPANT_SHOE_'+side,(x,1.30,.055),(.065,.125,.052),M['human'],person)
body=cube('PARTICIPANT_TORSO',(0,1.35,1.11),(.35,.20,.49),M['human'],.08,person)
ball('PARTICIPANT_HEAD',(0,1.35,1.565),(.09,.095,.135),M['human'],person)
for side,x in [('L',-.2),('R',.2)]:
    rod('PARTICIPANT_UPPER_ARM_'+side,(x,1.34,1.28),(x*1.06,1.27,1.05),.043,M['human'],person)
    rod('PARTICIPANT_FOREARM_'+side,(x*1.06,1.27,1.05),(x*.8,1.12,1.1),.035,M['human'],person)
    ball('PARTICIPANT_HAND_'+side,(x*.8,1.1,1.1),(.035,.06,.022),M['human'],person)
cube('CENTRAL_CONTROL_ENCLOSURE',(.99,1.23,.14),(.27,.20,.25),M['servo'],.008)
cube('EXTERNAL_6V_SUPPLY',(.99,1.23,.34),(.24,.16,.10),M['metal'],.006)
cube('ESTOP_STATION',(.25,1.08,1.075),(.058,.06,.026),M['servo'],.006)
ball('ESTOP_MUSHROOM',(.25,1.08,1.10),(.024,.024,.009),M['orange'])

ACTIVE=COL['ROBOT_MASTER']
master=empty('ROBOT_AUDIENCE_MASTER')
master['ROLE']='Reusable source. Linked mesh data shared by all 10 audience placements.'
chair=empty('CHAIR_ROOT',parent=master)
frame=empty('CHAIR_FRAME',parent=chair)
for x in [-.205,.205]:
    for y in [-.19,.19]:
        tag=('L' if x<0 else 'R')+('_BACK' if y<0 else '_FRONT')
        rod('CHAIR_LEG_'+tag,(x,y,.021),(x,y,.448),.0105,M['chair'],frame)
        cube('CHAIR_FOOT_'+tag,(x,y,.016),(.028,.028,.032),M['servo'],.005,frame)
    rod('CHAIR_BACK_POST_'+str(x),(x,-.195,.43),(x,-.235,1.015),.0105,M['chair'],frame)
    rod('CHAIR_SIDE_RAIL_'+str(x),(x,-.19,.34),(x,.19,.34),.009,M['chair'],frame)
rod('CHAIR_FRONT_RAIL',(-.205,.19,.405),(.205,.19,.405),.0105,M['chair'],frame)
rod('CHAIR_BACK_RAIL',(-.205,-.19,.405),(.205,-.19,.405),.0105,M['chair'],frame)
cube('CHAIR_SEAT',(0,0,.436),(.44,.44,.028),M['chair'],.009,chair)
cube('CHAIR_BACK',(0,-.231,.85),(.43,.022,.29),M['chair'],.015,chair)
if LOD:
    for k in range(10):
        x=random.uniform(-.195,.195)
        cube('CHAIR_PAINT_WEAR_'+str(k),(x,-.244,random.uniform(.72,.98)),(.015,.0008,.002),M['metal'],.0004,chair)
rigdata=bpy.data.armatures.new('RIG_AUDIENCE_DATA');rig=bpy.data.objects.new('RIG_ROOT',rigdata);ACTIVE.objects.link(rig)
rig.parent=master;rig.show_in_front=True
bpy.context.view_layer.objects.active=rig;rig.select_set(True)
bpy.ops.object.mode_set(mode='EDIT')
spec=[('ROOT',(0,0,0),(0,0,.12),None),('SPINE',(0,0,.45),(0,0,1.04),'ROOT'),
      ('HEAD_YAW',(0,-.07,1.17),(0,-.07,1.34),'ROOT'),
      ('ARM_L_FIXED',(-.22,-.07,1.04),(-.22,.03,1.04),'ROOT'),
      ('SHOULDER_CLAP_L',(-.248,-.07,1.04),(-.248,.03,1.04),'ROOT'),
      ('SHOULDER_RAISE_R',(.248,-.07,1.04),(.248,.03,1.04),'ROOT')]
for n,h,t,p in spec:
    b=rigdata.edit_bones.new(n);b.head=h;b.tail=t
    if p:b.parent=rigdata.edit_bones[p]
bpy.ops.object.mode_set(mode='OBJECT')
for b in rig.pose.bones:b.rotation_mode='XYZ'
pb=rig.pose.bones['SHOULDER_RAISE_R'];pb.lock_location=(True,True,True);pb.lock_scale=(True,True,True);pb.lock_rotation=(False,True,True)
pb['CONTROL_MIN']=5.0;pb['CONTROL_MAX']=85.0
pb['ANGLE_INTERPRETATION']='User-approved clarification: physical elevation degrees = 2 * control - 90. Control soft range 5..85.'
lim=pb.constraints.new('LIMIT_ROTATION');lim.name='SHOULDER_SINGLE_AXIS_LIMIT';lim.owner_space='LOCAL'
lim.use_limit_x=True;lim.min_x=math.radians(-80);lim.max_x=math.radians(80)
lim.use_limit_y=True;lim.min_y=0;lim.max_y=0;lim.use_limit_z=True;lim.min_z=0;lim.max_z=0
lb=rig.pose.bones['SHOULDER_CLAP_L'];lb.lock_location=(True,True,True);lb.lock_scale=(True,True,True);lb.lock_rotation=(False,True,True)
ll=lb.constraints.new('LIMIT_ROTATION');ll.name='LEFT_SINGLE_AXIS_LIMIT';ll.owner_space='LOCAL';ll.use_limit_x=True;ll.min_x=math.radians(-80);ll.max_x=math.radians(80)
ll.use_limit_y=True;ll.min_y=0;ll.max_y=0;ll.use_limit_z=True;ll.min_z=0;ll.max_z=0
hb=rig.pose.bones['HEAD_YAW'];hl=hb.constraints.new('LIMIT_ROTATION');hl.owner_space='LOCAL';hl.use_limit_y=True;hl.min_y=math.radians(-25);hl.max_y=math.radians(25)

def bind(o,bone):
    bpy.context.view_layer.update();mw=o.matrix_world.copy()
    o.parent=rig;o.parent_type='BONE';o.parent_bone=bone
    o.matrix_world=mw
    o['RIGID_BONE']=bone
    return o

rod('PVC_SPINE',(0,-.075,.47),(0,-.075,1.15),.0125,M['pvc'],rig,24)
rod('PVC_SHOULDER_BAR',(-.218,-.07,1.04),(.218,-.07,1.04),.0125,M['pvc'],rig,24)
for name,a,b in [('SPINE',(0,-.075,1.015),(0,-.075,1.065)),('SHOULDER',(-.029,-.07,1.04),(.029,-.07,1.04))]:
    rod('PVC_T_JOINT_'+name,a,b,.0165,M['pvc'],rig,24)
rod('PVC_NECK',(0,-.07,1.115),(0,-.07,1.225),.010,M['pvc'],rig)
head=cube('HEAD_BLOCK',(0,-.07,1.252),(.165,.155,.145),M['glove'],.024)
bind(head,'HEAD_YAW')
head['HEAD_VARIANT']=0;head['PART_CATEGORY']='HEAD'
HEAD_DESIGNS=['SEAMED_FOAM_BLOCK','OPEN_CAP_FRAME','HOLLOW_FACET_SHELL','SUSPENDED_BLANK_FORM']
def head_detail(o,variant):
    o['HEAD_VARIANT']=variant;o['PART_CATEGORY']='HEAD';o.hide_render=variant!=0
    bind(o,'HEAD_YAW')
    return o
if LOD:
    # Reusable head kit: four deliberate, non-facial constructions. Every kit is
    # shared across layouts, never a unique high-poly copy per audience member.
    for side,x in [('L',-.075),('R',.075)]:
        head_detail(cable('HEAD_FOAM_SIDE_SEAM_'+side,[(x,-.13,1.198),(x,-.145,1.24),(x,-.135,1.30)],.0012,M['seam']),0)
    head_detail(cube('HEAD_FOAM_REAR_MOUNT',(0,-.15,1.236),(.07,.004,.046),M['servo'],.004),0)
    for x in [-.024,.024]:head_detail(rod('HEAD_FOAM_WASHER_'+str(x),(x,-.154,1.236),(x,-.15,1.236),.005,M['metal'],vertices=16),0)
    cap=head_detail(cube('HEAD_FOAM_MORTARBOARD',(0,-.065,1.335),(.202,.198,.007),M['gown'],.003),0)
    head_detail(cable('HEAD_FOAM_TASSEL',[(0,-.064,1.341),(-.092,-.09,1.34),(-.097,-.10,1.257)],.0015,M['webbing']),0)
    pcb('HEAD_FOAM_REAR_CIRCUIT',(.021,-.157,1.252),.041,.061,variant=0)
    # An empty hat stand is readable through the opening; no eyes or displays.
    for k in range(5):
        y=-.133+k*.031
        head_detail(cable('HEAD_FRAME_HOOP_'+str(k),[(-.079,y,1.19),(-.073,y,1.285),(-.045,y,1.32),(.045,y,1.32),(.073,y,1.285),(.079,y,1.19)],.0032,M['pvc']),1)
    for z in [1.19,1.27]:
        head_detail(cable('HEAD_FRAME_CROSS_TIE_'+str(z),[(-.079,-.135,z),(-.079,-.01,z),(.079,-.01,z),(.079,-.135,z),(-.079,-.135,z)],.002,M['metal'],poly=True),1)
    cap=head_detail(cube('HEAD_FRAME_CAP_BOARD',(0,-.075,1.338),(.205,.205,.007),M['gown'],.003),1)
    cap.rotation_euler.z=math.radians(7)
    head_detail(cube('HEAD_FRAME_CAP_BAND',(0,-.07,1.315),(.12,.115,.038),M['webbing'],.01),1)
    head_detail(cable('HEAD_FRAME_PLAIN_TASSEL',[(.02,-.07,1.345),(.11,-.045,1.34),(.113,-.04,1.28)],.0016,M['webbing']),1)
    pcb('HEAD_FRAME_INNER_CIRCUIT',(0,-.105,1.257),.054,.075,variant=1)
    for j in range(3):head_detail(cable('HEAD_FRAME_PATCH_LEAD_'+str(j),[(-.034+j*.01,-.099,1.29),(-.04+j*.02,-.04,1.24),(.01+j*.012,-.11,1.22)],.0012,M['cyanwire'] if j%2 else M['orange']),1)
    # Open-backed shell with fastened side flanges. The front stays blank.
    hv=[];hf=[]
    for z,r in [(1.182,.82),(1.218,1),(1.29,1),(1.33,.75)]:
        for j in range(13):
            a=math.radians(-110+j*220/12)
            hv.append((.083*r*math.sin(a),-.07+.08*r*math.cos(a),z))
    for row in range(3):
        for j in range(12):hf.append((row*13+j,row*13+j+1,(row+1)*13+j+1,(row+1)*13+j))
    shell=head_detail(mesh('HEAD_HOLLOW_BLANK_SHELL',hv,hf,M['glove']),2)
    so=shell.modifiers.new('THIN_FORM_SHELL','SOLIDIFY');so.thickness=.003
    be=shell.modifiers.new('SOFT_FORM_EDGES','BEVEL');be.width=.003;be.segments=3
    for side,x in [('L',-.076),('R',.076)]:
        head_detail(rod('HEAD_SHELL_SIDE_BATTEN_'+side,(x,-.091,1.19),(x,-.091,1.315),.003,M['metal']),2)
        for z in [1.211,1.294]:head_detail(ball('HEAD_SHELL_RIVET_'+side+'_'+str(z),(x,-.087,z),(.004,.003,.004),M['metal']),2)
    head_detail(cable('HEAD_SHELL_REAR_LACING',[(-.073,-.10,1.19),(.073,-.10,1.215),(-.073,-.10,1.245),(.073,-.10,1.273),(-.073,-.10,1.304)],.0012,M['seam'],poly=True),2)
    pcb('HEAD_SHELL_REAR_CIRCUIT',(0,-.117,1.254),.057,.082,variant=2)
    for j in range(4):
        head_detail(cube('HEAD_SHELL_VENT_FIN_'+str(j),(.083,-.065,1.213+j*.017),(.009,.035,.005),M['metal'],.002),2)
    # A padded oval form held in a visibly separate metal yoke.
    oval=head_detail(ball('HEAD_SUSPENDED_FOAM_FORM',(0,-.07,1.264),(.074,.065,.080),M['glove']),3)
    head_detail(cable('HEAD_SUSPENSION_U_BRACKET',[(-.09,-.07,1.27),(-.09,-.07,1.171),(0,-.07,1.163),(.09,-.07,1.171),(.09,-.07,1.27)],.004,M['metal'],poly=True),3)
    for x in [-.081,.081]:
        head_detail(rod('HEAD_SUSPENSION_SIDE_PIN_'+str(x),(x-.008,-.07,1.257),(x+.008,-.07,1.257),.004,M['metal'],vertices=16),3)
    head_detail(cable('HEAD_FORM_BINDING_SEAM',[(0,-.135,1.235),(0,-.136,1.275),(0,-.117,1.318),(0,-.07,1.345),(0,-.023,1.318)],.0011,M['seam']),3)
    pcb('HEAD_FORM_REAR_PATCH',(0,-.139,1.265),.05,.047,variant=3)
    for j in range(3):head_detail(cable('HEAD_FORM_SERVICE_LEAD_'+str(j),[(-.03+j*.03,-.144,1.25),(-.056+j*.024,-.153,1.208),(-.017+j*.013,-.09,1.181)],.0014,M['orange'] if j==1 else M['wire']),3)
cube('HEAD_EMPTY_NECK_SOCKET',(0,-.07,1.18),(.07,.07,.02),M['servo'],.007,rig)
if LOD:
    pcb('CHEST_EXPOSED_CONTROL_BOARD',(.029,.079,.836),.067,.113,rig)
    for j in range(4):
        cable('NECK_SERVICE_LOOM_'+str(j),[(.02+j*.007,.022,.906),(.05+j*.005,-.025,1.025),(.026+j*.005,-.067,1.156)],.0015,M['cyanwire'] if j%2 else M['wire'],rig)
    for z in [.91,1.12]:cube('LOOM_WEBBING_CLIP_'+str(z),(.04,-.034,z),(.055,.022,.012),M['webbing'],.003,rig)
# Open, collapsed robe; angular folds, no simulated body underneath.
gownroot=empty('GOWN',parent=master)
verts=[];faces=[];N=32
levels=[(.245,.215,.15,.04),(.49,.228,.235,.047),(.65,.185,.11,-.05),(.87,.182,.126,-.049),(1.045,.224,.099,-.07),(1.113,.072,.064,-.07)]
for row,(z,rx,ry,cy) in enumerate(levels):
    for j in range(N):
        a=2*math.pi*j/N
        fold=(.011 if row<4 else .007)*math.cos(j*math.pi/2+row*.25)
        verts.append(((rx+fold)*math.sin(a),cy+(ry+fold)*math.cos(a),z+.008*math.sin(j*2.3+row)))
for row in range(len(levels)-1):
    for j in range(N):
        # A narrow vertical opening reveals the PVC spine and empty interior.
        if j in (0,31):continue
        faces.append((row*N+j,row*N+(j+1)%N,(row+1)*N+(j+1)%N,(row+1)*N+j))
g=mesh('GOWN_HOLLOW_PLEATED_SHELL',verts,faces,M['gown'],gownroot)
if LOD:
    for p in g.data.polygons:p.use_smooth=True
    sub=g.modifiers.new('BAKED_CLOTH_FOLD_SMOOTHING','SUBSURF');sub.levels=1;sub.render_levels=1
sol=g.modifiers.new('FABRIC_THICKNESS','SOLIDIFY');sol.thickness=.002;sol.offset=0
if LOD:
    for j in [4,8,12,20,24,28]:
        pts=[verts[r*N+j] for r in range(len(levels)-1)]
        cable('GOWN_STITCH_'+str(j),pts,.0008,M['gown'],gownroot)
    for side,sign in [('L',-1),('R',1)]:
        vv=[]
        for z,x,y in [(1.085,.044,-.004),(1.02,.070,.035),(.89,.040,.074),(.72,.027,.144),(.52,.037,.268),(.30,.044,.177)]:
            vv.extend([(sign*x-.015,y,z),(sign*x+.015,y,z)])
        facing=mesh('GOWN_OPEN_FRONT_FACING_'+side,vv,[(2*i,2*i+1,2*i+3,2*i+2) for i in range(5)],M['webbing'],gownroot)
        sub=facing.modifiers.new('SOFT_FACING','SUBSURF');sub.levels=2
        sol=facing.modifiers.new('FACING_THICKNESS','SOLIDIFY');sol.thickness=.0015
    # Bachelor's gown: round neck, plain shoulder yoke, narrow front placket.
    cable('GOWN_ROUND_NECK_BINDING',[(.073*math.sin(a),-.07+.064*math.cos(a),1.112) for a in [2*math.pi*j/40 for j in range(41)]],.003,M['webbing'],gownroot,poly=True)
    for side,sgn in [('L',-1),('R',1)]:
        cable('GOWN_SHOULDER_YOKE_'+side,[(sgn*.06,-.005,1.057),(sgn*.12,.027,1.023),(sgn*.201,.015,1.014)],.0018,M['webbing'],gownroot)
    for k,z in enumerate([.98,.89,.73,.59]):
        cube('GOWN_FRONT_CLOSURE_TAB_'+str(k),(0,.052 if z>.8 else .177,z),(.028,.008,.016),M['webbing'],.003,gownroot)
# Two hollow fabric knees drape over the seat; avoid implying an organic torso.
for x,tag in [(-.095,'L'),(.095,'R')]:
    cube('GOWN_LAP_'+tag,(x,.13,.498),(.16,.31,.065),M['gown'],.029,gownroot)

assembly=empty('ARM_R_RAISE',parent=rig)
assembly['AXIS_WORLD']=[1,0,0];assembly['PIVOT_M']=[.248,-.07,1.04]
# 40 x 20 x 40.5 mm purchased servo envelope, shaft along local/world X.
servo=cube('SHOULDER_SERVO_R',(.221,-.08,1.012),(.0405,.020,.040),M['servo'],.003,assembly)
servo['PURCHASED_PART']='20 kg.cm class positional servo, 270 degree version for calibration margin; verify vendor hole pitch.'
for z in [.987,1.037]:
    cube('SERVO_MOUNT_EAR_'+str(z),(.216,-.08,z),(.009,.034,.010),M['servo'],.002,assembly)
    for y in [-.092,-.068]:
        rod('SERVO_MOUNT_BOLT_'+str(z)+'_'+str(y),(.205,y,z),(.230,y,z),.0016,M['metal'],assembly,12)
cube('SERVO_SADDLE_R',(.188,-.07,1.019),(.015,.062,.079),M['servo'],.005,assembly)
rod('SHOULDER_AXLE_R',(.241,-.07,1.04),(.298,-.07,1.04),.004,M['metal'],assembly,24)
rod('SHOULDER_BEARING_R',(.278,-.07,1.04),(.285,-.07,1.04),.011,M['metal'],assembly,32)
pivot=empty('ARM_PIVOT_R',(.248,-.07,1.04));bind(pivot,'SHOULDER_RAISE_R')
pivot['PIVOT_WORLD_M']=[.248,-.07,1.04]
rod('SERVO_HORN_R',(.251,-.07,1.04),(.251,-.048,1.04),.005,M['metal'],pivot)
rod('SERVO_SHORT_LINK_R',(.251,-.048,1.04),(.282,-.024,1.04),.003,M['metal'],pivot)
for y in [-.048,-.024]:rod('LINKAGE_FASTENER_'+str(y),(.249,y,1.04),(.287,y,1.04),.002,M['metal'],pivot,12)
shoulder=Vector((.248,-.07,1.04));elbow=shoulder+Vector((0,.30,0))
fore_forward=math.sqrt(.30**2-.248**2)
inward_cant=math.atan2(.248,fore_forward)
wrist=elbow+Vector((-.248,fore_forward,0))
upper=rod('UPPER_ARM_R',shoulder+Vector((0,.065,0)),elbow,.026,M['pvc'],pivot,8)
fore=rod('FOREARM_R',elbow,wrist,.023,M['pvc'],upper,8)
ARM_PROFILES={}
def arm_profile(name,length,variant):
    vv=[];ff=[]
    def box(x,y,z,w,d,h):
        base=len(vv)
        vv.extend([(x+sx*w/2,y+sy*d/2,z+sz*h/2) for sx,sy,sz in [(-1,-1,-1),(-1,-1,1),(-1,1,-1),(-1,1,1),(1,-1,-1),(1,-1,1),(1,1,-1),(1,1,1)]])
        ff.extend([tuple(base+i for i in f) for f in [(0,4,6,2),(1,3,7,5),(0,1,5,4),(2,6,7,3),(0,2,3,1),(4,5,7,6)]])
    if variant==0:
        box(0,0,0,.046,.023,length)
        box(0,-.013,0,.041,.003,length-.008)
        box(0,.013,0,.041,.003,length-.008)
    elif variant==1:
        for x in [-.018,.018]:box(x,0,0,.007,.019,length)
        for z in [-length*.43,-length*.14,length*.18,length*.43]:box(0,0,z,.047,.025,.012)
    elif variant==2:
        for x in [-.022,.022]:box(x,0,0,.004,.027,length)
        box(0,.012,0,.046,.003,length)
        for z in [-length*.45,length*.45]:box(0,-.008,z,.046,.008,.012)
    else:
        for x in [-.018,.018]:box(x,0,0,.013,.024,length)
        for z in [-length*.45,0,length*.45]:box(0,0,z,.049,.029,.02)
    data=bpy.data.meshes.new(name);data.from_pydata(vv,[],ff);data.update();data.materials.append(M['pvc'])
    return data
if LOD:
    for variant in range(4):
        ARM_PROFILES[variant]=(arm_profile('ARM_UPPER_PROFILE_'+str(variant),.235,variant),arm_profile('ARM_FORE_PROFILE_'+str(variant),.30,variant))
    upper.data=ARM_PROFILES[0][0];fore.data=ARM_PROFILES[0][1]
    for o in [upper,fore]:
        be=o.modifiers.new('FOAM_EDGE_ROUNDING','BEVEL');be.width=.0018;be.segments=3
        o.modifiers.new('ARM_WEIGHTED_NORMALS','WEIGHTED_NORMAL')
    for k,t in enumerate([.075,.145,.225]):
        p=elbow+(wrist-elbow)*(t/.30)
        strap=cube('FOREARM_R_FABRIC_BINDING_'+str(k),p,(.052,.013,.032),M['webbing'],.003,fore)
        strap.rotation_euler.z=inward_cant
        rod('FOREARM_R_BINDING_RIVET_'+str(k),p+Vector((-.027,0,0)),p+Vector((.027,0,0)),.002,M['metal'],fore,12)
splint=cube('ELBOW_FIXED_SPLINT_R',elbow,(.034,.07,.014),M['servo'],.003,upper)
splint['FIXED_INWARD_CANT_DEG']=math.degrees(inward_cant)
if not LOD:rod('ARM_R_BLACK_SLEEVE',shoulder+Vector((0,.04,0)),shoulder+Vector((0,.19,0)),.038,M['gown'],upper,16)
else:
    # A broad, open sleeve. Its right root is deliberately split away from the
    # motor for service and moves rigidly with the shoulder; no cloth dependency.
    sv=[];sf=[];rn=24
    for row,(t,rx,rz) in enumerate([(.11,.033,.038),(.19,.043,.067),(.27,.045,.077)]):
        for j in range(rn):
            a=2*math.pi*j/rn;fl=.0035*math.cos(5*a+row*.2)
            sv.append((shoulder.x+(rx+fl)*math.cos(a),shoulder.y+t,shoulder.z+(rz+fl)*math.sin(a)))
    for row in range(2):
        for j in range(rn):sf.append((row*rn+j,row*rn+(j+1)%rn,(row+1)*rn+(j+1)%rn,(row+1)*rn+j))
    sleeve=mesh('ARM_R_BACHELOR_BELL_SLEEVE',sv,sf,M['gown'],upper)
    for p in sleeve.data.polygons:p.use_smooth=True
    sub=sleeve.modifiers.new('SLEEVE_FOLDS','SUBSURF');sub.levels=1
    so=sleeve.modifiers.new('SLEEVE_THICKNESS','SOLIDIFY');so.thickness=.0015
    cable('ARM_R_SLEEVE_HEM',[sv[2*rn+j] for j in range(rn)]+[sv[2*rn]],.0017,M['webbing'],upper,poly=True)
    for k,t in enumerate([.04,.25]):
        rod('ARM_R_EXPOSED_FASTENER_'+str(k),shoulder+Vector((-.03,t,0)),shoulder+Vector((.03,t,0)),.002,M['metal'],upper,12)
# Hand is a 205 mm padded cotton glove including the overlapping cuff.
hand=empty('GLOVE_R',parent=None)
hand.location=wrist;hand.rotation_euler=(0,0,0)
bpy.context.view_layer.update();mw=hand.matrix_world.copy();hand.parent=fore;hand.matrix_world=mw
hand['LENGTH_M']=.205;hand['WRIST_POINT_LOCAL']=[0,0,0]
def handpart(name,loc,size,bevel):
    o=cube(name,(0,0,0),size,M['glove'],bevel)
    o.parent=hand;o.location=loc;o.rotation_euler=(0,0,0)
    return o
handpart('GLOVE_R_CUFF',(0,-.012,0),(.066,.05,.035),.008)
handpart('GLOVE_R_PALM',(0,.043,0),(.076,.085,.032),.014)
for i,(x,ln) in enumerate([(-.027,.069),(-.009,.079),(.009,.083),(.027,.070)]):
    handpart('GLOVE_R_FINGER_'+str(i),(x,.079+ln/2,0),(.016,ln,.025),.007)
thumb=handpart('GLOVE_R_THUMB',(-.044,.027,-.002),(.022,.064,.029),.009);thumb.rotation_euler.z=math.radians(28)
if LOD:
    for i,x in enumerate([-.022,0,.022]):
        o=cable('GLOVE_R_SEAM_'+str(i),[(x,.004,.017),(x,.04,.017),(x,.076,.014)],.00065,M['glove'])
        o.parent=hand;o.location=(0,0,0);o.rotation_euler=(0,0,0)
# A second single-axis shoulder gives physical clapping without powered elbows
# or wrists. Both wrists lie on the same sagittal arc at X=0. The arm frames
# have fixed, mirrored inward cant; the fixed wrist brackets realign the gloves.
left=empty('ARM_L_CLAP',parent=rig)
leftpivot=empty('ARM_PIVOT_L',(-.248,-.07,1.04));bind(leftpivot,'SHOULDER_CLAP_L')
left['ACTUATED_DOF']=1;left['POSE']='Parked on lap during right-hand raise; two palms meet at the chest during ACT_CLAP.'
REFLECT=Matrix.Diagonal((-1,1,1,1))
def is_descendant(o,ancestor):
    p=o.parent
    while p:
        if p==ancestor:return True
        p=p.parent
    return False
rightparts=[o for o in list(ACTIVE.objects) if is_descendant(o,pivot) and o.type in {'MESH','CURVE'}]
for o in rightparts:
    bpy.context.view_layer.update()
    dg=bpy.context.evaluated_depsgraph_get()
    data=bpy.data.meshes.new_from_object(o.evaluated_get(dg))
    data.transform(REFLECT@o.matrix_world)
    # Reflection is baked into vertices and normals, never a negative scale.
    import bmesh
    bm=bmesh.new();bm.from_mesh(data);bmesh.ops.reverse_faces(bm,faces=list(bm.faces));bm.to_mesh(data);bm.free()
    data.name=o.name.replace('_R','_L')+'_MIRRORED_DATA'
    cp=bpy.data.objects.new(o.name.replace('_R','_L'),data);ACTIVE.objects.link(cp)
    bpy.context.view_layer.update();mw=cp.matrix_world.copy();cp.parent=leftpivot;cp.matrix_world=mw
    cp['RIGID_BONE']='SHOULDER_CLAP_L'
leftwrist=empty('GLOVE_L',wrist);leftwrist.location.x=0;bind(leftwrist,'SHOULDER_CLAP_L')
leftwrist['WRIST_POINT_LOCAL']=[0,0,0]
# Fixed left motor and its outboard bearing, visually matching the right module.
for o in [servo]+[q for q in list(ACTIVE.objects) if q.parent==assembly and q.type=='MESH']:
    if o==servo and any(q.name=='SHOULDER_SERVO_L' for q in ACTIVE.objects):continue
    bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get()
    data=bpy.data.meshes.new_from_object(o.evaluated_get(dg));data.transform(REFLECT@o.matrix_world)
    bm=bmesh.new();bm.from_mesh(data);bmesh.ops.reverse_faces(bm,faces=list(bm.faces));bm.to_mesh(data);bm.free()
    cp=bpy.data.objects.new(o.name.replace('_R','_L') if '_R' in o.name else 'LEFT_'+o.name,data);ACTIVE.objects.link(cp);cp.parent=left
# Orange return cord fixed to the chair; moving end follows the one shoulder bone.
anchor=Vector((.176,-.20,.88))
elastic=cable('RETURN_ELASTIC_ORANGE_R',[anchor,(.23,-.14,1.03),(.248,.08,1.04)],.0028,M['orange'],assembly)
elastic['FUNCTION']='Illustrative elastic. Adjust physical preload on the bench; no spring rate inferred from appearance.'
elastic['ANIMATION_NOTE']='Endpoint deformation updated by hook modifiers to the rigid shoulder mechanism.'
hook=elastic.modifiers.new('MOVING_ARM_ATTACHMENT','HOOK');hook.object=rig;hook.subtarget='SHOULDER_RAISE_R'
hook.vertex_indices_set([6,7,8]);hook.matrix_inverse=(rig.matrix_world@rig.pose.bones['SHOULDER_RAISE_R'].matrix).inverted()@elastic.matrix_world
for angle,tag in [(-90,'HARD_STOP_0'),(86,'HARD_STOP_88')]:
    a=math.radians(angle)
    cube(tag,(.287,-.07+.031*math.cos(a),1.04+.031*math.sin(a)),(.018,.012,.012),M['orange'],.005,assembly)
power=cube('POWER_BOX_6V',(0,-.075,.29),(.14,.09,.072),M['servo'],.006,master)
power['FUNCTION']='Per-chair fused 6 V branch termination; mounted to underside rails.'
for x in [-.048,.048]:cube('POWER_BOX_STRAP_'+str(x),(x,-.075,.337),(.015,.115,.045),M['wire'],.003,master)
cube('CTRL_BOX',(.125,-.14,.35),(.07,.08,.042),M['servo'],.005,master)
bundle=empty('CABLE_BUNDLE',parent=master)
cable('SERVO_POWER_SIGNAL_CABLE',[(.214,-.09,.99),(.185,-.145,.92),(.15,-.18,.72),(.16,-.2,.47),(.09,-.12,.32)],.0035,M['wire'],bundle)
cable('EXPOSED_ORANGE_SIGNAL',[(.213,-.093,.99),(.18,-.15,.89),(.154,-.186,.71)],.0012,M['orange'],bundle)
for z in [.48,.71,.90]:cube('CABLE_TIE_'+str(z),(.161,-.192,z),(.017,.016,.007),M['wire'],.002,bundle)
cable('LEFT_SERVO_POWER_SIGNAL',[(-.214,-.09,.99),(-.17,-.19,.83),(-.15,-.20,.49),(-.065,-.12,.32)],.0035,M['wire'],bundle)

def new_action(name,keys,length,head=False):
    rig.animation_data_create();rig.animation_data.action=None
    bone=rig.pose.bones['HEAD_YAW' if head else 'SHOULDER_RAISE_R']
    channel=1 if head else 0
    for f,angle in keys:
        bone.rotation_euler[channel]=math.radians(angle if head else 2*angle-90)
        bone.keyframe_insert('rotation_euler',index=channel,frame=f,group=bone.name)
    act=rig.animation_data.action;act.name=name;act.use_fake_user=True
    act['DURATION_FRAMES']=length;act['FPS']=30
    # Linear segments express stiff mechanisms without Bezier overshoot outside limits.
    for layer in act.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for fc in bag.fcurves:
                    for key in fc.keyframe_points:key.interpolation='LINEAR'
    return act

actions={}
actions['ACT_IDLE']=new_action('ACT_IDLE',[(1,12),(44,12),(50,12.8),(60,12)],60)
actions['ACT_ANTICIPATE']=new_action('ACT_ANTICIPATE',[(1,12),(9,9.5),(12,9.5)],12)
actions['ACT_RAISE_HAND']=new_action('ACT_RAISE_HAND',[(1,9.5),(6,13),(15,74),(19,82),(24,80)],24)
actions['ACT_HOLD_HAND']=new_action('ACT_HOLD_HAND',[(1,80),(13,80.6),(31,79.5),(46,80.3),(71,79.4),(90,80)],90)
actions['ACT_TREMBLE']=new_action('ACT_TREMBLE',[(1,80),(6,82),(11,78.2),(17,81.7),(25,78),(30,80.8),(37,78.6),(44,82),(52,79),(60,80)],60)
actions['ACT_DROP_HAND']=new_action('ACT_DROP_HAND',[(1,80),(4,66),(9,21),(12,12),(14,12)],14)
actions['ACT_HEAD_TURN']=new_action('ACT_HEAD_TURN',[(1,-12),(6,-12),(24,0),(28,0)],28,True)
actions['ACT_CLAP']=new_action('ACT_CLAP',[(1,54),(8,45.95),(16,54),(30,54),(38,45.95),(46,54),(60,54)],60)
for f,c in [(1,36),(8,44.05),(16,36),(30,36),(38,44.05),(46,36),(60,36)]:
    lb.rotation_euler.x=math.radians(2*c-90);lb.keyframe_insert('rotation_euler',index=0,frame=f,group=lb.name)
actions['ACT_CLAP']['PHYSICAL_CONTACT']='Opposed cotton palms; nominal closed shoulder elevations +1.9 / -1.9 degrees.'
rig.animation_data.action=actions['ACT_RAISE_HAND']
pb.rotation_euler=(0,0,0);hb.rotation_euler=(0,0,0);lb.rotation_euler=(math.radians(-78),0,0)

def duplicate_robot(name,loc,c,offset,index,variant_override=None):
    mapping={}
    variant=(index%4 if variant_override is None else variant_override) if LOD else 0
    for o in list(COL['ROBOT_MASTER'].objects):
        if 'HEAD_VARIANT' in o and o['HEAD_VARIANT']!=variant:continue
        cp=o.copy();cp.name=name+'__'+o.name;c.objects.link(cp);mapping[o]=cp
        if 'HEAD_VARIANT' in cp:cp.hide_render=False
        if LOD and o==upper:cp.data=ARM_PROFILES[variant][0]
        if LOD and o==fore:cp.data=ARM_PROFILES[variant][1]
    for o,cp in mapping.items():
        if o.parent in mapping:cp.parent=mapping[o.parent]
        for mod in cp.modifiers:
            if hasattr(mod,'object') and mod.object in mapping:mod.object=mapping[mod.object]
    root=mapping[master];root.name=name;root.location=loc
    ir=mapping[rig];ir.animation_data_clear();ir.animation_data_create()
    # A full demonstration: lone Q&A, return, staggered group raise, hold, tremble, silence, drop.
    raised=[76,80,84,80,76,84][index%6]
    keys=[(1,12),(12,12),(22,raised if index==1 else 12),(38,raised if index==1 else 12),(50,12),
          (60+offset,12),(69+offset,9.5),(72+offset,9.5),(77+offset,13),(86+offset,raised-6),
          (90+offset,min(85,raised+2)),(95+offset,raised),(115+offset,raised+.4),(137+offset,raised-.6),
          (155+offset,raised),(168+offset,raised+1.3),(173+offset,raised-2),(181+offset,raised+1.8),
          (189+offset,raised-1.4),(199+offset,raised+1.2),(207+offset,raised-1.8),(219,raised),
          (233+index,raised),(237+index,66),(242+index,21),(246+index,12),(270,12),
          (282+index,54),(290+index,45.95),(300+index,54),(316+index,54),(324+index,45.95),(334+index,54),(360,12)]
    bone=ir.pose.bones['SHOULDER_RAISE_R']
    for f,a in sorted(keys):
        bone.rotation_euler=(math.radians(2*max(5,min(85,a))-90),0,0)
        bone.keyframe_insert('rotation_euler',index=0,frame=f,group=bone.name)
    leftbone=ir.pose.bones['SHOULDER_CLAP_L']
    for f,a in [(1,6),(270,6),(282+index,36),(290+index,44.05),(300+index,36),(316+index,36),(324+index,44.05),(334+index,36),(360,6)]:
        leftbone.rotation_euler=(math.radians(2*a-90),0,0);leftbone.keyframe_insert('rotation_euler',index=0,frame=f,group=leftbone.name)
    yaw=ir.pose.bones['HEAD_YAW']
    for f,a in [(1,(index-2.5)*3),(78+offset,(index-2.5)*3),(106+offset,-loc[0]*12),(223,-loc[0]*12),(260,(index-2.5)*3),(360,(index-2.5)*3)]:
        yaw.rotation_euler=(0,math.radians(a),0);yaw.keyframe_insert('rotation_euler',index=1,frame=f,group='HEAD_YAW')
    act=ir.animation_data.action;act.name='ACT_GROUP_'+name
    for layer in act.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for fc in bag.fcurves:
                    for k in fc.keyframe_points:k.interpolation='LINEAR'
    root['REACTION_OFFSET_FRAMES']=offset;root['RAISED_CONTROL']=raised;root['RAISED_ELEVATION_DEG']=2*raised-90
    root['MASTER']='ROBOT_AUDIENCE_MASTER';root['LINKED_GEOMETRY']=True
    root['DESIGN_VARIANT']=HEAD_DESIGNS[variant]
    return root

placements6=[];placements4=[];placements3=[]
for i,(name,x,y) in enumerate([(f'ROBOT_{row}{j+1:02}',x,y) for row,y in [('A',.18),('B',-.62)] for j,x in enumerate([-.65,0,.65])]):
    duplicate_robot(name,(x,y,0),C6,[0,3,5,8,11,13][i],i);placements6.append([name,x,y])
for i,(name,x,y) in enumerate([('ROBOT_ACCESS_A01',-.62,.44),('ROBOT_ACCESS_A02',.22,.13),('ROBOT_ACCESS_B01',-.42,-.73),('ROBOT_ACCESS_B02',.62,-.64)]):
    duplicate_robot(name,(x,y,0),C4,[0,3,5,8][i],i);placements4.append([name,x,y])
for i,(name,x,y,variant) in enumerate([('ROBOT_PRIMARY_A01',.62,.46,2),('ROBOT_PRIMARY_A02',-.57,0,0),('ROBOT_PRIMARY_B01',.27,-.65,1)]):
    duplicate_robot(name,(x,y,0),C3,[0,3,5][i],i,variant);placements3.append([name,x,y])
if LOD:
    import runpy
    runpy.run_path(str(ROOT/'scripts/robotic_audience/build_standing_variants.py'),init_globals=globals())
for placements,wcol in [(placements6,WIRE6),(placements4,WIRE4),(placements3,WIRE3)]:
    for name,x,y in placements:
        cable(name+'_FLOOR_BRANCH',[(x,-.075+y,.25),(x,-.20+y,.08),(x,-.24+y,.009),(.98,-.24+y,.009),(.98,1.22,.009)],.0035,M['wire'],c=wcol,poly=True)
        for tx in [x,.85]:cube(name+'_TAPE_'+str(tx),(tx,y-.24,.008),(.065,.024,.004),M['wire'],.001,c=wcol)
    cable(wcol.name+'_TRUNK',[(.98,-1.03,.01),(.98,1.23,.01)],.009,M['wire'],c=wcol,poly=True)
    cube(wcol.name+'_TRUNK_COVER',(.98,.10,.012),(.065,2.28,.024),M['wire'],.009,c=wcol)

# Metric guides, intentionally excluded from beauty renders.
guide=cube('GUIDE_LEFT_SERVICE_CORRIDOR',(-1.215,-.05,.015),(.55,2.86,.03),M['orange'],0,c=COL['GUIDES_NONRENDER']);guide.display_type='WIRE'
guide['WIDTH_M']=.55;guide['X_LIMITS_M']=[-1.49,-.94]
g=cube('GUIDE_ROOM_INTERNAL',(0,0,1.5),(3,3,3),M['orange'],0,c=COL['GUIDES_NONRENDER']);g.display_type='WIRE'
g=cube('GUIDE_ENTRY_BUFFER',(0,-1.195,.01),(1.85,.60,.02),M['orange'],0,c=COL['GUIDES_NONRENDER']);g.display_type='WIRE'
turn=cube('GUIDE_ACCESSIBLE_TURNING_REVIEW',(0,-1.1,.01),(1.5,.7,.02),M['orange'],0,c=COL['GUIDES_NONRENDER']);turn.display_type='WIRE'
turn['STATUS']='4-person alternative increases margins; this shape is not a compliant 1.5 m turning circle.'
for name,x,y in placements6:
    pts=[(x,-.07+y+.65*math.cos(a),1.04+.65*math.sin(a)) for a in [math.radians(-80+k*160/48) for k in range(49)]]
    cable(name+'_ARM_SWEEP_ENVELOPE',pts,.004,M['orange'],c=COL['GUIDES_NONRENDER'],poly=True)

if LOD:
    import runpy
    runpy.run_path(str(ROOT/'scripts/robotic_audience/build_room_details.py'),init_globals=globals())
wide=camera('CAM_WIDE_INSTALLATION',(.35,-3.90,1.64),(0,.35,1.34),24)
ots=camera('CAM_OVER_SHOULDER_SHOUT',(.14,1.465,1.65),(0,-.60,1.13),29)
close=camera('CAM_MECHANISM_CLOSEUP',(1.32,1.11,1.65),(.868,.39,1.47),62)
S.camera=wide
world=bpy.data.worlds.new('WORLD_GALLERY');world.use_nodes=True;world.node_tree.nodes['Background'].inputs[0].default_value=(.12,.15,.19,1)
world.node_tree.nodes['Background'].inputs[1].default_value=.27;S.world=world
S.render.engine='BLENDER_EEVEE'
S.render.resolution_x=1920;S.render.resolution_y=1080;S.render.resolution_percentage=100
S.render.image_settings.file_format='PNG';S.render.film_transparent=False
S.view_settings.view_transform='AgX'
S.render.image_settings.color_mode='RGB'
S.render.image_settings.color_depth='8'
S.render.fps=30
if hasattr(S,'eevee'):S.eevee.taa_render_samples=24
S.render.use_file_extension=True
S4=S.copy();S4.name='SCENE_ACCESSIBLE_4'
S3=S.copy();S3.name='SCENE_INSTALLATION_3'

def exclude(sc,name):
    def walk(lc):
        if lc.name==name:lc.exclude=True;return
        for ch in lc.children:walk(ch)
    walk(sc.view_layers[0].layer_collection)

for sc in [S,S4,S3]:
    exclude(sc,'COLL_ROBOT_MASTER')
    exclude(sc,'COLL_GUIDES_NONRENDER')
exclude(S,'LAYOUT_ACCESSIBLE_4');exclude(S,'CABLES_ACCESSIBLE_4')
exclude(S4,'LAYOUT_INSTALLATION_6');exclude(S4,'CABLES_INSTALLATION_6')
exclude(S,'LAYOUT_PRIMARY_3');exclude(S,'CABLES_PRIMARY_3')
exclude(S4,'LAYOUT_PRIMARY_3');exclude(S4,'CABLES_PRIMARY_3')
for n in ['LAYOUT_ACCESSIBLE_4','CABLES_ACCESSIBLE_4','LAYOUT_INSTALLATION_6','CABLES_INSTALLATION_6']:exclude(S3,n)
S4['AUDIENCE_COUNT']=4;S['AUDIENCE_COUNT']=6
S3['AUDIENCE_COUNT']=3
Sm=bpy.data.scenes.new('SCENE_ROBOT_MASTER');Sm.unit_settings.system='METRIC';Sm.unit_settings.scale_length=1
Sm.collection.children.link(COL['ROBOT_MASTER']);Sm.world=world;Sm.render.fps=30;Sm.frame_start=1;Sm.frame_end=24
notes=bpy.data.texts.new('READ_ME_DESIGN');notes.write(BRIEF.read_text()+'\n\nGENERATED FILES: see robotic_audience/design/BUILD_NOTES.md.\n')
for sc in [S,S4,S3]:
    for f,n in [(1,'Q_AND_A_ONE'),(60,'SHOUT_ANTICIPATE'),(96,'GROUP_HOLD'),(165,'SUSTAINED_SHOUT'),(220,'SUDDEN_SILENCE'),(233,'DROP_AFTER_PAUSE'),(282,'PHYSICAL_CLAP_TWO_CYCLES')]:
        marker=sc.timeline_markers.new(n,frame=f)
    sc.frame_set(125)
bpy.context.window.scene=S3
S3.frame_set(125)
S3['PRIMARY_DESIGN']=True
S3['USER_LAYOUT_DECISION']='Three audience members: one standing, two seated; four and six retained for comparison.'
S4['PRIMARY_DESIGN']=False
S['PRIMARY_DESIGN']=False
for screen in bpy.data.screens:
    for a in screen.areas:
        if a.type=='VIEW_3D':
            a.spaces.active.region_3d.view_perspective='CAMERA'
            a.spaces.active.shading.type='MATERIAL' if LOD else 'SOLID'
            a.spaces.active.overlay.show_extras=False

if LOD:
    import runpy
    runpy.run_path(str(ROOT/'scripts/robotic_audience/build_presentation.py'),init_globals=globals())
    runpy.run_path(str(ROOT/'scripts/robotic_audience/build_cinematic.py'),init_globals=globals())
    runpy.run_path(str(ROOT/'scripts/robotic_audience/build_industrial_set.py'))
    runpy.run_path(str(ROOT/'scripts/robotic_audience/apply_amber_lighting.py'))
    runpy.run_path(str(ROOT/'scripts/robotic_audience/build_art_installation.py'))
    runpy.run_path(str(ROOT/'scripts/robotic_audience/finalize_art_direction.py'))
    runpy.run_path(str(ROOT/'scripts/robotic_audience/apply_enclosure_materials.py'))
    runpy.run_path(str(ROOT/'scripts/robotic_audience/normalize_light_cues.py'))
    runpy.run_path(str(ROOT/'scripts/robotic_audience/build_resistance_variant.py'))
    bpy.context.window.scene=bpy.data.scenes['SCENE_CINEMATIC']
if not LOD:
    for sc in [S,S4,S3]:sc.view_layers[0].material_override=M['clay']
    path=OUT/'previews'/'robotic_audience_lod0.blend'
else:path=OUT/'robotic_audience_installation.blend'
for scene in bpy.data.scenes: scene.use_fake_user=True
bpy.ops.wm.save_as_mainfile(filepath=str(path))
result={'blend':str(path),'lod':LOD,'objects':len(bpy.data.objects),'scenes':[s.name for s in bpy.data.scenes],
        'brief_sha256':S['SOURCE_SHA256'],'placements6':placements6,'placements4':placements4}
(OUT/'validation'/'build_result.json').write_text(json.dumps(result,indent=2))
