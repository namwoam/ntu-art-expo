"""Industrial theatre set, built as real geometry in the existing installation.

References inform proportion and spatial rhythm; no artwork is used as a backdrop.
Rerunnable: the generated set collection is replaced, existing changes are absolute.
"""
import bpy, math, random, hashlib
from pathlib import Path
from mathutils import Vector, Matrix
ROOT=Path(__file__).resolve().parents[2]
random.seed(652)
ENV=bpy.data.collections['COLL_ENVIRONMENT']
old=bpy.data.collections.get('COLL_INDUSTRIAL_SET')
if old:
    for ob in list(old.objects):bpy.data.objects.remove(ob,do_unlink=True)
    bpy.data.collections.remove(old)
C=bpy.data.collections.new('COLL_INDUSTRIAL_SET');ENV.children.link(C)

def finish(o,n,m=None):
    o.name=n;o.data.name=n+'_DATA'
    for c in list(o.users_collection):c.objects.unlink(o)
    C.objects.link(o)
    if m:o.data.materials.append(m)
    o['SET_DRESSING']=True
    return o
def geo(n,v,f,m,bevel=0):
    d=bpy.data.meshes.new(n+'_DATA');d.from_pydata(v,[],f);d.update();o=bpy.data.objects.new(n,d);C.objects.link(o);d.materials.append(m);o['SET_DRESSING']=True
    if bevel:
        b=o.modifiers.new('EDGE_HIGHLIGHTS','BEVEL');b.width=bevel;b.segments=3
        o.modifiers.new('WEIGHTED_NORMALS','WEIGHTED_NORMAL')
    return o
def box(n,p,s,m,b=.004):
    x,y,z=p;a,h,d=[q/2 for q in s]
    return geo(n,[(x+i*a,y+j*h,z+k*d) for i,j,k in [(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)]],[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],m,b)
def rod(n,a,b,r,m,vertices=24):
    a,b=Vector(a),Vector(b);v=b-a
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices,radius=r,depth=v.length,location=(a+b)/2)
    o=finish(bpy.context.object,n,m);o.rotation_euler=v.to_track_quat('Z','Y').to_euler()
    for p in o.data.polygons:p.use_smooth=len(p.vertices)==4
    bev=o.modifiers.new('MACHINED_EDGE','BEVEL');bev.width=min(.002,r*.13);bev.segments=2
    return o
def line(n,pts,r,m):
    d=bpy.data.curves.new(n+'_DATA','CURVE');d.dimensions='3D';d.bevel_depth=r;d.bevel_resolution=3;d.resolution_u=10
    sp=d.splines.new('BEZIER');sp.bezier_points.add(len(pts)-1)
    for p,v in zip(sp.bezier_points,pts):p.co=v;p.handle_left_type='AUTO';p.handle_right_type='AUTO'
    o=bpy.data.objects.new(n,d);C.objects.link(o);d.materials.append(m);o['SET_DRESSING']=True;return o
def label(n,txt,p,size,m,rot=(math.pi/2,0,0)):
    d=bpy.data.curves.new(n+'_DATA','FONT');d.body=txt;d.size=size;d.extrude=.00015;d.space_character=1.12
    o=bpy.data.objects.new(n,d);C.objects.link(o);o.location=p;o.rotation_euler=rot;d.materials.append(m);return o
def mat(n,color,rough=.5,metal=0,emit=0):
    m=bpy.data.materials.get(n) or bpy.data.materials.new(n);m.use_nodes=True;p=m.node_tree.nodes.get('Principled BSDF')
    p.inputs['Base Color'].default_value=(*color,1);p.inputs['Metallic'].default_value=metal;p.inputs['Roughness'].default_value=rough
    if emit:p.inputs['Emission Color'].default_value=(*color,1);p.inputs['Emission Strength'].default_value=emit
    return m
def area(n,p,target,power,col,sx,sy):
    d=bpy.data.lights.new(n+'_DATA','AREA');d.energy=power;d.color=col;d.shape='RECTANGLE';d.size=sx;d.size_y=sy
    o=bpy.data.objects.new(n,d);C.objects.link(o);o.location=p;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler();return o
def arc(n,c,ri,ro,a,b,z0,z1,m,N=48):
    vs=[]
    for i in range(N+1):
        t=math.radians(a+(b-a)*i/N)
        for r,z in [(ri,z0),(ro,z0),(ri,z1),(ro,z1)]:vs.append((c[0]+r*math.cos(t),c[1]+r*math.sin(t),z))
    fs=[]
    for i in range(N):
        q=i*4;fs.extend([(q,q+4,q+5,q+1),(q+2,q+3,q+7,q+6),(q,q+2,q+6,q+4),(q+1,q+5,q+7,q+3)])
    fs.extend([(0,1,3,2),(N*4,N*4+2,N*4+3,N*4+1)])
    return geo(n,vs,fs,m,.002)

steel=mat('MAT_SET_BRUSHED_TITANIUM',(.18,.215,.218),.31,.83)
dark=mat('MAT_SET_GRAPHITE',(.016,.023,.025),.46,.54)
olive=mat('MAT_SET_OLIVE_ENAMEL',(.064,.087,.067),.49,.40)
ochre=mat('MAT_SET_SAFETY_OCHRE',(.43,.195,.037),.55,.3)
black=mat('MAT_SET_RUBBER',(.008,.011,.013),.82)
warm=mat('MAT_SET_AMBER',(.94,.34,.059),.37,.18,2.2)
cool=mat('MAT_SET_CYAN',(.055,.52,.60),.38,.12,1.8)
typecolor=mat('MAT_SET_LEGEND',(.51,.58,.51),.64)
glass=mat('MAT_SET_SMOKED_GLASS',(.047,.12,.115),.22,.13)
glass.node_tree.nodes['Principled BSDF'].inputs['Transmission Weight'].default_value=.66
glass.node_tree.nodes['Principled BSDF'].inputs['IOR'].default_value=1.46
screen=mat('MAT_SET_INSTRUMENT_GLASS',(.008,.026,.029),.29,.24)

# Retire the domestic/classroom props while retaining them for editing/history.
retired=('ROOM_CLOCK_','ROOM_PLANT','ROOM_LEAF_','ROOM_TROLLEY_','ROOM_CRT_','ROOM_ARCHIVE_','ROOM_AMP_',
         'ROOM_CURTAIN','ROOM_SERVICE_PANEL_','ROOM_PANEL_FASTENER_', 'ROOM_STATUS_','ROOM_MONITOR_',
         'ROOM_CABINET_','ROOM_SERVICE_CABINET','ROOM_REAR_ACOUSTIC_FIN_',
         'ROOM_FLOOR_PANEL_JOINT_','ROOM_ENTRY_FLOOR_MARK','ROOM_EXHIBITION_',
         'ROOM_PROJECTION_','PROJECTION_')
for o in bpy.data.objects:
    if o.name.startswith(retired) or o.name in ['LECTERN_BASE','LECTERN_COLUMN','LECTERN_TOP','LECTERN_SCRIPT_SURFACE']:
        o.hide_render=True;o.hide_set(True);o['RETIRED_DESIGN']=True
for n in ['LIGHT_CURTAIN_WARM','LIGHT_CRT_BOUNCE']:bpy.data.objects[n].data.energy=0
bpy.data.objects['ROOM_WALL_POS_Y'].data.materials[0]=dark
bpy.data.objects['ROOM_WALL_POS_X'].data.materials[0]=olive
bpy.data.objects['LECTERN'].location.x=-.17
bpy.data.objects['PARTICIPANT_STANDING'].location.x=-.17
for n in ['ESTOP_STATION','ESTOP_MUSHROOM']:bpy.data.objects[n].location.x=.08
for name,yaw,xy in [('ROBOT_PRIMARY_A01',14,(.55,.52)),('ROBOT_PRIMARY_A02',-11,(-.61,-.155)),('ROBOT_PRIMARY_B01',7,(.55,-.83))]:
    bpy.data.objects[name].location.x=xy[0];bpy.data.objects[name].location.y=xy[1]
    bpy.data.objects[name].rotation_euler.z=math.radians(yaw)
    bpy.data.objects[name]['STAGING_YAW_DEG']=yaw
rod('SET_PARTICIPANT_NECK',(-.17,1.35,1.33),(-.17,1.35,1.47),.035,bpy.data.objects['PARTICIPANT_TORSO'].data.materials[0])

# Asymmetric folded metal console: a sloping head above a ventilated offset spine.
cx,cy=-.17,1.045
box('SET_CONSOLE_FOOT',(cx+.025,cy,.034),(.57,.40,.066),dark,.016)
levels=[(.067,-.12,.16,-.105,.125),(.28,-.09,.12,-.10,.11),(.76,-.19,.13,-.08,.12),(.94,-.255,.255,-.145,.13)]
vs=[]
for z,x0,x1,y0,y1 in levels:vs.extend([(cx+x0,cy+y0,z),(cx+x1,cy+y0,z),(cx+x1,cy+y1,z),(cx+x0,cy+y1,z)])
fs=[(0,3,2,1),(12,13,14,15)]
for j in range(3):
    q=j*4
    for k in range(4):fs.append((q+k,q+(k+1)%4,q+(k+1)%4+4,q+k+4))
geo('SET_CONSOLE_FOLDED_SPINE',vs,fs,olive,.009)
geo('SET_CONSOLE_SLOPED_HEAD',[(cx+x,cy+y,z) for x,y,z in [(-.32,-.20,.94),(.32,-.20,.94),(.32,.16,.94),(-.32,.16,.94),(-.32,-.20,1.008),(.32,-.20,1.008),(.32,.16,1.07),(-.32,.16,1.07)]],[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],dark,.012)
for i in range(12):box(f'SET_CONSOLE_VENT_{i:02}',(cx-.028,cy-.109,.31+i*.026),(.16,.016,.010),black,.003)
for z in [.29,.635]:box(f'SET_CONSOLE_VENT_TRIM_{int(z*1000)}',(cx-.028,cy-.119,z),(.195,.008,.010),ochre,.002)
box('SET_CONSOLE_FRONT_INDICATOR',(cx-.135,cy-.091,.80),(.016,.004,.085),warm,.002)
label('SET_CONSOLE_ID','C / 03',(cx-.19,cy-.143,.902),.033,typecolor)
panel=geo('SET_CONSOLE_TOUCH_PANEL',[(cx-.22,cy-.12,1.022),(cx+.08,cy-.12,1.022),(cx+.08,cy+.08,1.057),(cx-.22,cy+.08,1.057)],[(0,1,2,3)],screen)
for j in range(4):
    y=cy-.10+j*.043;z=1.027+j*.0075
    line(f'SET_CONSOLE_UI_LINE_{j}',[(cx-.205+k*.011,y,z+.002*math.sin(k*.6+j)) for k in range(23)],.0009,cool)
for i in range(6):box(f'SET_CONSOLE_KEY_{i}',(cx+.13+(i%2)*.038,cy-.09+(i//2)*.042,1.033+(i//2)*.007),(.025,.028,.01),warm if i==0 else steel,.003)
for i in range(3):line(f'SET_CONSOLE_LOOM_{i}',[(cx+.12+i*.015,cy+.12,.90),(cx+.17+i*.016,cy+.15,.61),(cx+.20+i*.018,cy+.14,.22),(cx+.24,cy+.12,.033)],.006,black)

# A layered rear wall: service doors, diagonal support blades and inset display.
for j,(x,w) in enumerate([(-1.18,.52),(-.58,.54),(.06,.67),(.75,.58),(1.23,.30)]):
    box(f'SET_REAR_CASSETTE_{j}',(x,1.486,1.42),(w,.022,2.79),olive if j in [0,3] else dark,.004)
    for z in [.17,1.04,2.63]:
        box(f'SET_REAR_CASSETTE_LATCH_{j}_{int(z*100)}',(x+w*.37,1.465,z),(.026,.012,.067),steel,.003)
for j,x in enumerate([-1.40,-.80,.63,1.39]):
    rod(f'SET_REAR_BEAM_{j}',(x,1.41,.26),(x+(.13 if j%2 else -.06),1.41,2.70),.025,steel,8)
    box(f'SET_BEAM_FOOT_{j}',(x,1.415,.24),(.14,.075,.11),dark,.006)
label('SET_TITLE','FUTURE ALUMNI',(-.74,1.40,2.69),.092,typecolor)
label('SET_SUBTITLE','LECTURE SYSTEM  /  RESPONSE CHAMBER 03',(-.735,1.40,2.633),.019,typecolor)
box('SET_MAIN_MONITOR_CASING',(-.19,1.419,2.155),(1.16,.115,.68),dark,.021)
box('SET_MAIN_MONITOR_FRAME',(-.19,1.354,2.155),(1.105,.018,.628),steel,.009)
box('SET_MAIN_MONITOR_GLASS',(-.19,1.341,2.155),(1.057,.012,.578),screen,.006)
label('SET_SCREEN_STATUS','RESPONSE / 03',(-.68,1.330,2.365),.028,cool)
label('SET_SCREEN_CLOCK','00:04:05',(.12,1.330,2.365),.023,typecolor)
for j in range(3):
    z=2.075+j*.08
    line(f'SET_SCREEN_SIGNAL_{j}',[(-.68+t*.020,1.329,z+.024*math.sin(t*.58+j)*math.sin(t*.19)) for t in range(43)],.00125,cool if j!=1 else warm)
    label(f'SET_SCREEN_CH_{j}',f'0{j+1}',(.21,1.329,z-.008),.021,typecolor)
for i in range(24):
    h=.014+.012*(.5+.5*math.sin(i*1.7))
    box(f'SET_SCREEN_GRAPH_{i}',(-.668+i*.037,1.330,1.923+h/2),(.016,.001,h),cool,.0004)
for x in [-.76,.38]:
    for z in [1.87,2.44]:rod('SET_DISPLAY_CAPTIVE_BOLT',(x,1.34,z),(x,1.326,z),.006,steel,8)

# Flanged machinery column occupies the back-right equipment bay.
mx,my=1.12,1.245
box('SET_MACHINE_PLINTH',(mx,my,.48),(.48,.44,.21),dark,.018)
rod('SET_MACHINE_BARREL',(mx,my,.59),(mx,my,2.44),.139,steel,48)
rod('SET_MACHINE_INNER_CORE',(mx,my,.72),(mx,my,2.31),.090,dark,32)
for i,z in enumerate([.60,.68,1.06,1.15,1.62,1.72,2.15,2.26,2.43]):
    rod(f'SET_MACHINE_FLANGE_{i}',(mx,my,z-.022),(mx,my,z+.022),.193 if i%3==0 else .167,olive if i%2 else steel,48)
    if i%3==0:
        for j in range(8):
            a=j*math.tau/8;xx=mx+.170*math.cos(a);yy=my+.170*math.sin(a)
            rod(f'SET_FLANGE_BOLT_{i}_{j}',(xx,yy,z+.018),(xx,yy,z+.031),.009,dark,6)
for j in range(6):
    a=j*math.tau/6
    x,y=mx+.158*math.cos(a),my+.158*math.sin(a)
    rod(f'SET_MACHINE_TIE_ROD_{j}',(x,y,.68),(x,y,2.43),.010,dark)
for j in range(3):
    x=mx-.082+j*.082
    rod(f'SET_MACHINE_SIGHT_TUBE_{j}',(x,my-.153,1.18),(x,my-.153,1.60),.017,glass)
    rod(f'SET_MACHINE_SIGHT_LAMP_{j}',(x,my-.159,1.22),(x,my-.159,1.53),.003,warm if j==1 else cool,12)
    for z in [1.18,1.60]:rod(f'SET_SIGHT_COUPLER_{j}_{int(z*100)}',(x,my-.153,z-.021),(x,my-.153,z+.021),.025,steel)
for j in range(7):
    x=mx-.18+j*.057
    line(f'SET_MACHINE_INTAKE_{j}',[(x,1.26,2.41),(x,1.23,2.60),(x-.10,1.18,2.72),(.65-j*.025,1.28,2.80)],.007,black)
box('SET_MACHINE_ID_PLATE',(mx,my-.197,1.80),(.24,.015,.14),dark,.004)
label('SET_MACHINE_ID','A / 03',(mx-.099,my-.208,1.806),.041,typecolor)
label('SET_MACHINE_ID_SMALL','ARCHIVE ARRAY',(mx-.099,my-.208,1.775),.012,typecolor)
area('LIGHT_SET_MACHINE',(1.12,1.03,1.47),(.55,.24,1.28),9,(.16,.53,.59),.16,.42)

# Right-hand instrument bay: machinery has depth, handles, vents and service cables.
for j,(y,z,w,h) in enumerate([(-.88,1.67,.61,.74),(-.09,1.44,.60,1.05),(.72,2.13,.51,.50)]):
    box(f'SET_SIDE_BAY_{j}',(1.433,y,z),(.13,w,h),dark,.011)
    for yy in [y-w*.46,y+w*.46]:box(f'SET_SIDE_BAY_RAIL_{j}_{yy:.2f}',(1.358,yy,z),(.02,.023,h-.04),steel,.003)
    for k in range(4):
        zz=z-h*.32+k*h*.205
        box(f'SET_SIDE_MODULE_{j}_{k}',(1.345,y,zz),(.031,w-.09,h*.17),olive if k%2 else dark,.004)
        for yy in [y-w*.33,y+w*.33]:rod(f'SET_MODULE_HANDLE_{j}_{k}_{yy:.2f}',(1.308,yy-.03,zz),(1.308,yy+.03,zz),.006,steel)
        for q in range(4):box(f'SET_MODULE_LED_{j}_{k}_{q}',(1.326,y-.10+q*.034,zz+.015),(.004,.012,.005),warm if (q+k)%3==0 else cool,.001)
    label(f'SET_BAY_NUMBER_{j}',f'0{j+1} / RELAY',(1.353,y+w*.36,z+h*.38),.022,typecolor,(math.pi/2,0,-math.pi/2))
for j in range(9):
    y=-1.23+j*.065
    line(f'SET_SIDE_FEED_{j}',[(1.42,y,.16),(1.35,y,.48),(1.36,y+.06,.77),(1.38,y+.07,1.18)],.009,black if j%4 else ochre)

# Furniture breaks the square perimeter into a rear work zone and a side service bay.
# Both remain outside the audience arm envelopes; the left approach is clear to Y=.65.
box('SET_AUX_WORKSTATION_PLINTH',(-1.075,1.208,.073),(.72,.46,.13),dark,.015)
box('SET_AUX_WORKSTATION_DRAWER_BLOCK',(-1.20,1.217,.405),(.34,.40,.61),olive,.012)
for j in range(4):
    z=.22+j*.127
    box(f'SET_AUX_DRAWER_{j}',(-1.20,.998,z),(.304,.018,.105),dark,.005)
    rod(f'SET_AUX_DRAWER_PULL_{j}',(-1.265,.978,z+.019),(-1.135,.978,z+.019),.006,steel)
box('SET_AUX_WORKSTATION_OPEN_LEG',(-.727,1.227,.414),(.036,.36,.65),steel,.005)
top=[(-1.44,.93,.735),(-.67,.93,.735),(-.50,1.10,.735),(-.50,1.43,.735),(-1.44,1.43,.735)]
vs=top+[(x,y,z+.041) for x,y,z in top]
fs=[tuple(range(4,-1,-1)),tuple(range(5,10))]+[(i,(i+1)%5,(i+1)%5+5,i+5) for i in range(5)]
geo('SET_AUX_WORKSTATION_CHAMFERED_TOP',vs,fs,dark,.008)
box('SET_AUX_WORKSTATION_RETURN',(-1.303,.762,.752),(.275,.335,.041),dark,.008)
rod('SET_AUX_RETURN_LEG',(-1.345,.65,.035),(-1.345,.65,.73),.016,steel)
box('SET_AUX_TOOL_CASE',(-1.22,1.205,.862),(.30,.23,.145),olive,.014)
for x in [-1.335,-1.105]:box('SET_AUX_TOOL_CASE_LATCH',(x,1.082,.858),(.026,.014,.042),steel,.003)
rod('SET_AUX_CASE_HANDLE',(-1.27,1.205,.95),(-1.17,1.205,.95),.006,black)
box('SET_AUX_SCOPE_BODY',(-.772,1.24,.895),(.23,.235,.23),dark,.015)
box('SET_AUX_SCOPE_DISPLAY',(-.772,1.114,.907),(.193,.012,.13),screen,.004)
for j in range(3):line(f'SET_AUX_SCOPE_TRACE_{j}',[(-.858+k*.012,1.105,.87+j*.032+.006*math.sin(k*.65+j)) for k in range(15)],.0008,cool)
label('SET_AUX_LEGEND','ARCHIVE / SERVICE',(-1.38,.924,.715),.023,typecolor)
# A slatted angled end screen creates a partial enclosure without a solid room wall.
for j in range(7):
    x=-.69+j*.018;y=.981+j*.029
    rod(f'SET_AUX_ANGLED_DIVIDER_{j}',(x,y,.782),(x,y,1.70-j*.04),.008,steel,8)
line('SET_AUX_DIVIDER_TOP',[(-.69,.981,1.70),(-.582,1.155,1.46)],.009,dark)
line('SET_AUX_TASK_LAMP_ARM',[(-1.39,1.30,.78),(-1.39,1.30,1.20),(-1.15,1.18,1.29)],.009,steel)
box('SET_AUX_TASK_LAMP_SHADE',(-1.105,1.17,1.285),(.17,.08,.035),dark,.008)
box('SET_AUX_TASK_LAMP_LENS',(-1.105,1.17,1.264),(.14,.060,.004),warm,.002)
area('LIGHT_SET_AUX_WORKTOP',(-1.105,1.17,1.25),(-1.12,1.12,.79),5,(1,.24,.028),.13,.06)
box('SET_SIDE_CREDENZA_PLINTH',(1.34,-.42,.055),(.27,.89,.10),dark,.01)
box('SET_SIDE_CREDENZA_BODY',(1.34,-.42,.36),(.265,.88,.51),olive,.012)
box('SET_SIDE_CREDENZA_TOP',(1.322,-.42,.637),(.31,.94,.045),steel,.008)
for j in range(3):
    y=-.72+j*.29
    box(f'SET_SIDE_CREDENZA_DOOR_{j}',(1.199,y,.362),(.018,.258,.45),dark,.004)
    rod(f'SET_CREDENZA_PULL_{j}',(1.182,y-.045,.55),(1.182,y+.045,.55),.006,steel)
box('SET_CREDENZA_INSTRUMENT',(1.316,-.56,.742),(.185,.26,.16),dark,.009)
for j in range(3):rod(f'SET_CREDENZA_CONNECTOR_{j}',(1.214,-.64+j*.074,.746),(1.198,-.64+j*.074,.746),.016,steel,16)
line('SET_CREDENZA_COILED_LEAD',[(1.26+.02*math.cos(i*.6),-.50+i*.012,.674+.017*math.sin(i*.6)) for i in range(20)],.004,black)

for root in [bpy.data.objects[n] for n in ['ROBOT_PRIMARY_A01','ROBOT_PRIMARY_A02','ROBOT_PRIMARY_B01']]:
    bpy.context.view_layer.update();o=bpy.data.objects[root.name+'_FLOOR_BRANCH'];sp=o.data.splines[0]
    for point,co in zip(sp.points,[root.matrix_world@Vector((0,-.075,.18 if root.name.endswith('A01') else .25)),root.matrix_world@Vector((0,-.20,.08)),root.matrix_world@Vector((0,-.24,.009))]):point.co=(*co,1)
    sp.points[3].co=(.98,sp.points[2].co.y,.009,1)
for o in bpy.data.objects:
    if o.name.startswith(('ROOM_PLANT','ROOM_LEAF_')):o.hide_render=True;o.hide_viewport=True

# Suspended broken ring and diagonal gantry form a large, readable ceiling silhouette.
for j,(a,b) in enumerate([(-174,-61),(-46,61),(80,162)]):
    arc(f'SET_SUSPENDED_RING_{j}',(.08,.16),.86,.98,a,b,2.45,2.53,dark)
    arc(f'SET_RING_EDGE_{j}',(.08,.16),.972,.989,a,b,2.483,2.505,steel)
    arc(f'SET_RING_PRACTICAL_{j}',(.08,.16),.888,.911,a+4,b-4,2.446,2.451,warm if j==0 else cool)
    for k in range(5):
        t=math.radians(a+9+k*(b-a-18)/4);x=.08+.93*math.cos(t);y=.16+.93*math.sin(t)
        box(f'SET_RING_CONNECTION_{j}_{k}',(x,y,2.547),(.044,.055,.031),steel,.004)
for j,a in enumerate([-156,-53,38,134]):
    t=math.radians(a);x=.08+.93*math.cos(t);y=.16+.93*math.sin(t)
    rod(f'SET_RING_TENSION_{j}',(x,y,2.53),(x+.05,y-.04,2.96),.0035,steel)
    box(f'SET_RING_CEILING_ANCHOR_{j}',(x+.05,y-.04,2.96),(.12,.10,.033),dark,.004)
for j in range(6):
    x=-.77+j*.047
    line(f'SET_HANGING_LOOM_{j}',[(x,1.35,2.82),(x-.17,.94,2.63),(x-.12,.51,2.47),(-.57+j*.032,.05,2.55),(-.37+j*.025,-.49,2.80)],.007,black)
rod('SET_GANTRY_TOP',(-1.41,.61,2.92),(1.42,-.68,2.92),.038,dark,8)
rod('SET_GANTRY_BOTTOM',(-1.41,.61,2.74),(1.42,-.68,2.74),.028,steel,8)
for j in range(12):
    t=j/12;u=(j+1)/12
    rod(f'SET_GANTRY_DIAGONAL_{j}',(-1.41+2.83*t,.61-1.29*t,2.74 if j%2 else 2.92),(-1.41+2.83*u,.61-1.29*u,2.92 if j%2 else 2.74),.009,steel,8)
area('LIGHT_SET_RING_KEY',(-.44,-.36,2.40),(.05,.21,1.16),32,(.66,.82,.81),.50,.20)

# Small transparent diagnostic screens, physically suspended rather than holograms.
for j,(x,y,z,w,h,yaw) in enumerate([(-1.06,1.30,2.21,.34,.60,10),(.94,.81,2.11,.43,.35,-18)]):
    group=[]
    o=box(f'SET_SUSPENDED_SCREEN_{j}',(0,0,0),(w,.007,h),glass,.009)
    o.location=(x,y,z);o.rotation_euler.z=math.radians(yaw)
    for xx in [-w/2,w/2]:
        q=box(f'SET_SCREEN_SIDE_{j}_{xx}',(xx,0,0),(.018,.018,h+.03),steel,.003);q.location=(x,y,z);q.rotation_euler.z=math.radians(yaw)
    for k in range(4):
        pts=[(-w*.40+t*w*.075,-.010,-h*.25+k*h*.15+.008*math.sin(t*.8+k)) for t in range(12)]
        q=line(f'SET_FLOATING_GRAPH_{j}_{k}',pts,.00085,cool);q.location=(x,y,z);q.rotation_euler.z=math.radians(yaw)
    for xx in [-w*.36,w*.36]:rod(f'SET_SCREEN_CABLE_{j}_{xx}',(x+xx,y,z+h/2),(x+xx,y,2.79),.0025,steel)

# Industrial floor composition uses flush inset paint and hatch lines.
floor=bpy.data.materials['MAT_FLOOR_DARK_GREY'];p=floor.node_tree.nodes['Principled BSDF'];p.inputs['Metallic'].default_value=.34;p.inputs['Roughness'].default_value=.42
for j,(a,b) in enumerate([(-177,-54),(-42,52),(71,163)]):arc(f'SET_FLOOR_ARC_{j}',(.08,.16),1.035,1.049,a,b,.0006,.0012,ochre,48)
for j in range(19):
    y=-1.22+j*.135
    box(f'SET_FLOOR_SERVICE_TREAD_{j}',(1.28,y,.001),(.31,.014,.001),steel,.0003)
label('SET_FLOOR_ZONE','03 / RESPONSE',(-.43,-1.29,.0015),.068,typecolor,(0,0,0))
label('SET_FLOOR_SERVICE','SERVICE',(-1.405,-1.09,.0015),.036,typecolor,(0,0,math.pi/2))
for j in range(7):
    o=box(f'SET_FLOOR_HATCH_{j}',(.86+j*.065,1.015,.001),(.036,.15,.001),ochre,.0003)

# Practical illumination and a wider set-oriented composition.
for n,power in [('LIGHT_CEILING_L',13),('LIGHT_CEILING_R',8),('LIGHT_ENTRY_FILL',3),('LIGHT_CUTAWAY_SOFTBOX',36),('LIGHT_ROOM_TEAL',18),('LIGHT_ROOM_AMBER_0',12),('LIGHT_ROOM_AMBER_1',16)]:bpy.data.objects[n].data.energy=power
bpy.data.worlds['WORLD_GALLERY'].node_tree.nodes['Background'].inputs['Strength'].default_value=.035
cam=bpy.data.objects['CAM_CINEMATIC_35MM'];cam.data.lens=32;cam.location=(-1.02,-3.95,1.73);cam.rotation_euler=(Vector((.03,.42,1.40))-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.dof.aperture_fstop=5.6
bpy.data.objects['CINEMATIC_FOCUS'].location=(.02,.38,1.39)
beam=bpy.data.objects['LIGHT_PROJECTOR_BEAM'];beam.data.energy=15;beam.rotation_euler=(Vector((-.19,1.34,2.15))-beam.location).to_track_quat('-Z','Y').to_euler()
for sc in bpy.data.scenes:
    sc.use_fake_user=True;sc['SOURCE_SHA256']=hashlib.sha256((ROOT/'robotic_audience_blender_design_brief.md').read_bytes()).hexdigest()
    if sc.name!='SCENE_ROBOT_MASTER':sc.view_settings.exposure=-.65
cine=bpy.data.scenes['SCENE_CINEMATIC'];bpy.context.window.scene=cine;cine.frame_set(125)
cine['VISUAL_DIRECTION']='Industrial response chamber: suspended segmented equipment ring, flanged archive column, angled consoles, asymmetric staging; Cobb/Mead/Woods reference study.'
C['REFERENCES']='See design/ROOM_REFERENCES.md';C['OVERHEAD_MIN_Z_M']=2.446
brief=bpy.data.texts.get('READ_ME_DESIGN');brief.clear();brief.write((ROOT/'robotic_audience_blender_design_brief.md').read_text())
result={'objects':len(C.objects),'scene':cine.name,'camera_lens_mm':32,'staging':'one standing / two seated, yaw 14 / -11 / 7 degrees'}
