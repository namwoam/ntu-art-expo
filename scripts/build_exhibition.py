"""AFTERIMAGE — reproducible, fully editable exhibition scene for Blender 5.x.

Run with Blender --background --factory-startup --python scripts/build_exhibition.py
Optional args after --: --preview or --render-all. Dimensions are in metres.
"""
import bpy
import math
import random
import sys
import json
from pathlib import Path
from mathutils import Vector
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
random.seed(31)
bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene
S.name = 'AFTERIMAGE | Exhibition'
S.unit_settings.system = 'METRIC'
S.unit_settings.length_unit = 'METERS'
S.unit_settings.scale_length = 1.0
S['Interior dimensions'] = '2.800 m W × 2.400 m D × 2.800 m H'
S['Design'] = 'AFTERIMAGE — an intimate apparatus for observing presence'
S['Reference interpretation'] = 'sketch: monitor rig / CCTV / observer chair; ref1: mixed-format displays and industrial mounts; ref2: suspended wiring and concrete speakers'
S['Cutaway'] = 'Right wall and ceiling are in 02 | Room closure (hidden). Open front is the visitor entrance.'

def collection(name, hidden=False):
    c = bpy.data.collections.new(name)
    S.collection.children.link(c)
    c.hide_render = hidden
    c.hide_viewport = hidden
    return c

ROOM = collection('01 | Architecture · 2.8 × 2.4 × 2.8 m')
CLOSURE = collection('02 | Room closure · toggle for enclosed views', True)
RIG = collection('03 | Stainless support structure')
MON = collection('04 | Eleven display assemblies')
WIRE = collection('05 | Signal wiring and power')
CCTV = collection('06 | Two surveillance cameras')
SPEAKER = collection('07 | Concrete speaker stacks')
CHAIR = collection('08 | Paired cinema seats · burgundy velvet')
SIGN = collection('09 | Exhibition graphics')
LIGHT = collection('10 | Lighting · warm gallery / cool signal')
CAM = collection('11 | Composed cameras')
STAGE = collection('12 | Presentation surround')
REF = collection('13 | Original references · hidden', True)
COL = ROOM

def move(o, c=None):
    for oc in list(o.users_collection): oc.objects.unlink(o)
    (c or COL).objects.link(o)
    return o

def mat(name, color, metal=0, rough=.45, noise=0, bump=.0):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*color, 1)
    m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    p = n.get('Principled BSDF')
    p.inputs['Base Color'].default_value = (*color,1)
    p.inputs['Metallic'].default_value = metal
    p.inputs['Roughness'].default_value = rough
    if noise:
        tex=n.new('ShaderNodeTexNoise'); tex.inputs['Scale'].default_value=noise
        tex.inputs['Detail'].default_value=3; tex.inputs['Roughness'].default_value=.73
        ramp=n.new('ShaderNodeValToRGB')
        ramp.color_ramp.elements[0].position=.2
        ramp.color_ramp.elements[0].color=(*(v*.70 for v in color),1)
        ramp.color_ramp.elements[1].position=.8
        ramp.color_ramp.elements[1].color=(*(min(v*1.17,1) for v in color),1)
        l.new(tex.outputs['Fac'],ramp.inputs[0]); l.new(ramp.outputs[0],p.inputs['Base Color'])
        if bump:
            b=n.new('ShaderNodeBump'); b.inputs['Strength'].default_value=.24; b.inputs['Distance'].default_value=bump
            l.new(tex.outputs['Fac'],b.inputs['Height']);l.new(b.outputs[0],p.inputs['Normal'])
    return m

def emission(name, color, strength):
    m=mat(name,color,rough=.32)
    p=m.node_tree.nodes.get('Principled BSDF')
    p.inputs['Emission Color'].default_value=(*color,1)
    p.inputs['Emission Strength'].default_value=strength
    return m

plaster=mat('ARCH / warm lime plaster · trowelled microrelief',(.57,.53,.46),rough=.87,noise=110,bump=.002)
floor=mat('ARCH / graphite microcement · fine aggregate',(.092,.104,.107),rough=.61,noise=145,bump=.0011)
concrete=mat('AUDIO / pale cast concrete · pores',(.37,.365,.33),rough=.79,noise=95,bump=.0018)
steel=mat('RIG / brushed stainless steel',(.40,.46,.48),metal=.88,rough=.28,noise=220,bump=.00011)
alum=mat('DISPLAY / satin aluminium extrusion',(.48,.52,.53),metal=.82,rough=.25,noise=280,bump=.00005)
dark=mat('EQUIPMENT / graphite powder coat',(.018,.024,.028),metal=.35,rough=.43,noise=200,bump=.00015)
black=mat('EQUIPMENT / moulded charcoal polymer',(.008,.012,.014),rough=.53,noise=170,bump=.00012)
rubber=mat('CABLE / soft black EPDM',(.006,.009,.010),rough=.58)
teal=mat('CABLE / muted petrol blue jacket',(.023,.21,.235),rough=.45)
orange=mat('CABLE / vermilion jacket',(.43,.065,.026),rough=.47)
ivory=mat('EQUIPMENT / ceramic white coating',(.63,.63,.56),metal=.18,rough=.36,noise=170,bump=.00012)
brass=mat('DETAIL / aged champagne brass',(.43,.28,.11),metal=.78,rough=.32)
leather=mat('CHAIR / oxblood aniline leather · fine grain',(.19,.021,.018),rough=.4,noise=235,bump=.0007)
seam=mat('CHAIR / waxed rust stitch',(.36,.105,.061),rough=.78)
ink=mat('GRAPHICS / warm charcoal ink',(.036,.043,.044),rough=.8)
white=mat('GRAPHICS / ivory lettering',(.65,.69,.66),rough=.5)
green=emission('LED / signal present',(.07,.7,.4),3)
red=emission('LED / recording',(.85,.055,.012),3)
warm=emission('LIGHT / 2900 K diffuser',(1,.56,.23),4)
cyan=emission('LIGHT / pale cyan indication',(.18,.57,.67),1.5)
glass=mat('OPTICS / coated smoked lens',(.008,.035,.042),metal=.65,rough=.085)

font_path='/System/Library/Fonts/Supplemental/Arial.ttf'
bold_path='/System/Library/Fonts/Supplemental/Arial Bold.ttf'
mono_path='/System/Library/Fonts/Supplemental/Courier New.ttf'
FONT=bpy.data.fonts.load(font_path) if Path(font_path).exists() else None
BOLD=bpy.data.fonts.load(bold_path) if Path(bold_path).exists() else FONT
MONO=bpy.data.fonts.load(mono_path) if Path(mono_path).exists() else FONT

def finish(o,name,material=None,parent=None,c=None):
    o.name=name;move(o,c)
    if material:o.data.materials.append(material)
    if parent:o.parent=parent
    return o

def cube(name,loc,size,material,bevel=.003,parent=None,c=None):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o=bpy.context.object; o.scale=size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    finish(o,name,material,parent,c)
    if bevel:
        b=o.modifiers.new('Machined / softened edges','BEVEL');b.width=bevel;b.segments=3
        b=o.modifiers.new('Weighted corner normals','WEIGHTED_NORMAL')
    return o

def cyl(name,a,b,r,material,vertices=32,parent=None,c=None):
    a,b=Vector(a),Vector(b);v=b-a
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=r, depth=v.length, location=(a+b)*.5)
    o=bpy.context.object; o.rotation_euler=v.to_track_quat('Z','Y').to_euler()
    finish(o,name,material,parent,c)
    for p in o.data.polygons:p.use_smooth=True
    bevel=o.modifiers.new('Turned edge','BEVEL');bevel.width=min(.0012,r*.15);bevel.segments=2
    o.modifiers.new('Weighted normals','WEIGHTED_NORMAL')
    return o

def ball(name,loc,scale,material,parent=None):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32,ring_count=16,location=loc)
    o=bpy.context.object;o.scale=scale
    finish(o,name,material,parent)
    for p in o.data.polygons:p.use_smooth=True
    return o

def torus(name,loc,major,minor,material,rot=(math.pi/2,0,0),parent=None):
    bpy.ops.mesh.primitive_torus_add(major_segments=64,minor_segments=12,location=loc,major_radius=major,minor_radius=minor,rotation=rot)
    o=bpy.context.object;finish(o,name,material,parent)
    for p in o.data.polygons:p.use_smooth=True
    return o

def curve(name,pts,r,material,parent=None,poly=False):
    d=bpy.data.curves.new(name,'CURVE');d.dimensions='3D';d.resolution_u=14
    d.bevel_depth=r;d.bevel_resolution=3
    sp=d.splines.new('POLY' if poly else 'BEZIER')
    if poly:
        sp.points.add(len(pts)-1)
        for p,co in zip(sp.points,pts):p.co=(*co,1)
    else:
        sp.bezier_points.add(len(pts)-1)
        for p,co in zip(sp.bezier_points,pts):p.co=co;p.handle_left_type='AUTO';p.handle_right_type='AUTO'
    o=bpy.data.objects.new(name,d);COL.objects.link(o);d.materials.append(material)
    if parent:o.parent=parent
    return o

def empty(name,loc=(0,0,0),rot=(0,0,0)):
    o=bpy.data.objects.new(name,None);COL.objects.link(o);o.location=loc;o.rotation_euler=rot
    o.empty_display_size=.07;return o

def text(name,body,loc,size,material,rot=(math.pi/2,0,0),parent=None,font=None,align='LEFT'):
    d=bpy.data.curves.new(name,'FONT');d.body=body;d.size=size;d.align_x=align
    d.extrude=.00005;d.resolution_u=6
    if font or FONT:d.font=font or FONT
    o=bpy.data.objects.new(name,d);COL.objects.link(o);o.location=loc;o.rotation_euler=rot;d.materials.append(material)
    if parent:o.parent=parent
    return o

def bolt(name,loc,parent=None,axis='Y',material=steel,r=.004):
    vec=Vector((0,-.003,0)) if axis=='Y' else Vector((0,0,.003))
    o=cyl(name,Vector(loc)-vec,Vector(loc)+vec,r,material,6,parent)
    return o

def plane_screen(name,w,h,y,material,parent):
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata([(-w/2,y,-h/2),(w/2,y,-h/2),(w/2,y,h/2),(-w/2,y,h/2)],[],[(0,1,2,3)])
    mesh.uv_layers.new(name='Screen UV')
    for loop,uv in zip(mesh.uv_layers[0].data,[(0,0),(1,0),(1,1),(0,1)]):loop.uv=uv
    o=bpy.data.objects.new(name,mesh);COL.objects.link(o);o.parent=parent;mesh.materials.append(material)
    return o

# Architecture: exact inside faces at x ±1.4, y ±1.2, floor 0, ceiling 2.8.
cube('Room / floor slab', (0,0,-.075),(2.96,2.56,.15),floor,.012)
cube('Room / back wall', (0,1.28,1.4),(2.96,.16,2.8),plaster,.008)
cube('Room / left wall', (-1.48,0,1.4),(.16,2.4,2.8),plaster,.008)
cube('Room / right wall · hidden for cutaway',(1.48,0,1.4),(.16,2.4,2.8),plaster,.008,c=CLOSURE)
cube('Room / ceiling · hidden for cutaway',(0,0,2.88),(2.96,2.56,.16),plaster,.008,c=CLOSURE)
cube('Architecture / back shadow skirting',(0,1.191,.046),(2.8,.015,.09),dark,.002)
cube('Architecture / side shadow skirting',(-1.391,0,.046),(.015,2.4,.09),dark,.002)
cube('Architecture / threshold brass reveal',(0,-1.201,-.001),(2.8,.009,.006),brass,.001)
for x in [-.7,0,.7]:cube('Microcement / fine construction joint',(x,0,.0002),(.0015,2.4,.001),dark,0)
for y in [-.4,.4]:cube('Microcement / fine construction joint',(0,y,.0002),(2.8,.0015,.001),dark,0)

# Back-wall title and precise physical exhibition label.
COL=SIGN
text('Title / AFTERIMAGE','A F T E R I M A G E',(-1.16,1.189,2.525),.155,ink,font=BOLD)
text('Subtitle','P R E S E N C E   /   S I G N A L   /   R E S I D U E',(-1.15,1.188,2.438),.028,ink)
text('Edition line','01     —     TWO OBSERVERS / ELEVEN CHANNELS',(-1.15,1.188,2.387),.019,ink,font=MONO)
cube('Wall label / anodised plate',(-1.383,-.73,1.48),(.009,.29,.23),ivory,.003)
text('Wall label / number','01',(-1.376,-.845,1.525),.071,ink,rot=(math.pi/2,0,math.pi/2),font=BOLD)
text('Wall label / caption','AFTERIMAGE\nMixed-media installation\n2.8 × 2.4 × 2.8 m',(-1.375,-.845,1.468),.014,ink,rot=(math.pi/2,0,math.pi/2))

# Poles, collars, anchoring feet and cross members.
COL=RIG
pole_x=[-1.12,-.62,0,.60,1.12]
for i,x in enumerate(pole_x):
    cyl(f'P{i+1} / floor anchor',(x,.875,.012),(x,.875,.025),.068,steel)
    cyl(f'P{i+1} / lower tube',(x,.875,.025),(x,.875,1.36),.0205,steel)
    cyl(f'P{i+1} / telescopic upper',(x,.875,1.30),(x,.875,2.20 if i in (1,3) else 2.08),.0165,steel)
    for z in [.18,.76,1.32,1.85]:
        cyl('Split shaft collar',(x,.875,z-.018),(x,.875,z+.018),.027,dark)
        bolt('Collar / captive hex screw',(x,.846,z),r=.006)
    for a in range(4):
        t=a*math.pi/2+math.pi/4
        bolt('Anchor / M6 hex',(x+.046*math.cos(t),.875+.046*math.sin(t),.028),axis='Z')
    text('Pole / asset identifier',f'P{i+1:02}',(x-.017,.850,.24),.011,white,font=MONO)
for z in [.30,1.08,1.91]:
    cyl('Rack / horizontal tie',(-1.28,.93,z),(1.28,.93,z),.013,steel)
    for x in pole_x:
        cube('Rack / cross coupler',(x,.906,z),(.060,.057,.054),alum,.006)
        bolt('Rack / coupler fixing',(x,.873,z),r=.005)
cube('Wiring / overhead cable spine',(0,1.02,2.26),(2.50,.095,.065),dark,.008)
for x in np.linspace(-1.18,1.18,25):
    cube('Cable spine / ventilation', (float(x),.968,2.26),(.023,.003,.025),black,.002)

# Deterministic original signal graphics. Kept as standalone textures and packed.
def signal_image(index):
    w,h=1024,768
    yy,xx=np.mgrid[0:h,0:w].astype(np.float32)
    u=xx/w;v=yy/h
    rng=np.random.default_rng(index+10)
    base=np.zeros((h,w,4),np.float32);base[:,:,:3]=(.005,.013,.022);base[:,:,3]=1
    if index%4==0:
        # A field of shifted spectral contours.
        f=np.sin(u*14+np.sin(v*8)*1.5)+np.cos(v*13-u*3)+.35*np.sin(u*31+v*17)
        s=np.exp(-((np.sin(f*10+index*.21))/.28)**2)
        color=np.array([.20,.62,.73])
    elif index%4==1:
        # A dense, continuously modulated waveform.
        center=.5+.18*np.sin(u*13)+.06*np.sin(u*33)
        s=np.exp(-((v-center)/.007)**2)
        for j in range(15):
            line=.20+j*.04+.05*np.sin(u*16+j*.37)*np.exp(-((u-.52)/.38)**2)
            s+=.28*np.exp(-((v-line)/.0045)**2)
        color=np.array([.29,.72,.70])
    elif index%4==2:
        # Concentric tracking / interference field.
        rad=np.sqrt(((u-.5)*1.3)**2+(v-.5)**2)
        phase=rad*(68+index*2)+2*np.sin(np.arctan2(v-.5,u-.5)*5)
        s=np.exp(-((np.sin(phase))/.30)**2)*np.exp(-rad*1.1)
        color=np.array([.65,.82,.76])
    else:
        # Orange temporal waterfall.
        f=np.sin(u*68+np.sin(v*14)*2)+np.sin(u*28-v*6)
        s=np.maximum(f-.6,0)*(.25+.75*v)
        color=np.array([.68,.18,.047])
    s=np.clip(s,0,1)
    grid=((xx%85<1)|(yy%85<1)).astype(np.float32)*.018
    scan=(.88+.12*(yy%3==0))
    base[:,:,:3]+=(s[:,:,None]*color[None,None,:]+grid[:,:,None])*scan[:,:,None]
    base[:,:,:3]+=rng.random((h,w,1),dtype=np.float32)*.008
    img=bpy.data.images.new(f'Original signal field {index:02}',width=w,height=h)
    img.pixels.foreach_set(base.ravel());img.filepath_raw=str(ROOT/f'assets/screens/signal_{index:02}.png');img.file_format='PNG';img.save();img.pack()
    return img

def screen_mat(index):
    portrait=ROOT/'assets/screens/afterimage_portrait.png'
    im=bpy.data.images.load(str(portrait),check_existing=True) if index in [1,7,10] and portrait.exists() else signal_image(index)
    im.pack()
    m=mat(f'CH{index:02} / luminous original video still',(.05,.1,.12),rough=.28)
    n,l=m.node_tree.nodes,m.node_tree.links;p=n.get('Principled BSDF')
    tex=n.new('ShaderNodeTexImage');tex.image=im;tex.interpolation='Linear'
    l.new(tex.outputs['Color'],p.inputs['Base Color']);l.new(tex.outputs['Color'],p.inputs['Emission Color'])
    p.inputs['Emission Strength'].default_value=1.30
    p.inputs['Specular IOR Level'].default_value=.22
    return m

# x, z, width, height, depth offset, subtle yaw: asymmetry from the hand sketch.
layout=[(-1.04,1.39,.43,.57,.62,-.07),(-.65,1.91,.46,.35,.65,.04),(-.13,1.94,.41,.31,.68,-.05),
        (.39,2.01,.44,.32,.70,.055),(.94,2.035,.51,.35,.72,-.07),
        (-.76,.72,.35,.61,.55,.07),(-.16,1.24,.76,.48,.46,0),(.44,.76,.43,.34,.54,-.075),
        (.61,1.52,.45,.36,.57,.035),(1.055,1.14,.40,.78,.49,-.11),(-.31,.62,.36,.26,.66,.06)]
COL=MON
for i,(x,z,w,h,y,yaw) in enumerate(layout,1):
    parent=empty(f'CH{i:02} | {round(w*1000)} × {round(h*1000)} mm monitor',(x,y,z),(0,0,yaw))
    parent['Channel']=i;parent['Assembly']='Bezel, LCD, back shell, vents, VESA, connectors, labels'
    cube(f'CH{i:02} / rear graphite chassis',(0,.015,0),(w-.013,.070,h-.013),dark,.018,parent)
    cube(f'CH{i:02} / aluminium front frame',(0,-.022,0),(w,.024,h),alum,.009,parent)
    cube(f'CH{i:02} / black glass gasket',(0,-.036,0),(w-.024,.007,h-.027),black,.004,parent)
    panel=plane_screen(f'CH{i:02} / active LCD',w-.043,h-.054,-.0405,screen_mat(i),parent)
    if i in [1,7,10]:
        aspect=(w-.043)/(h-.054)
        sx=min(1,aspect/1.5);sy=min(1,1.5/aspect)
        for uv in panel.data.uv_layers[0].data:
            uv.uv=((uv.uv.x-.5)*sx+.46,(uv.uv.y-.5)*sy+.5)
    # Narrow readable status overlay, with a REC indicator, channel and timestamp.
    text(f'CH{i:02} / video channel',f'CH {i:02}   /   '+('PRESENCE' if i in [1,7,10] else 'SIGNAL'),(-w/2+.032,-.0418,h/2-.045),.011,white,parent=parent,font=MONO)
    text(f'CH{i:02} / timecode',f'00:{i*3:02}:24:08',(-w/2+.032,-.0418,-h/2+.035),.009,white,parent=parent,font=MONO)
    ball('Display / power LED',(w/2-.021,-.042,-h/2+.009),(.002,.001,.002),green,parent)
    text('Display / etched serial',f'A—{i:02}',(-.019,-.038,-h/2+.005),.009,ink,parent=parent,font=MONO)
    for sx in [-1,1]:
        for sz in [-1,1]:bolt('Display / bezel screw',(sx*(w/2-.008),-.038,sz*(h/2-.008)),parent,r=.0022)
    for j in range(max(5,int(w/.025))):
        vx=-w*.36+j*(w*.72/max(4,int(w/.025)-1))
        cube('Display / rear heat vent',(vx,.051,h*.30),(.008,.002,h*.17),black,.001,parent)
    cube('Display / VESA mounting plate',(0,.063,0),(.105,.012,.105),steel,.004,parent)
    for sx in [-.0375,.0375]:
        for sz in [-.0375,.0375]:bolt('VESA / socket bolt',(sx,.074,sz),parent,r=.004)
    cyl('Display / articulated mount',(0,.072,0),(0,.18,0),.019,dark,parent=parent)
    ball('Display / mount ball joint',(0,.172,0),(.031,.031,.031),steel,parent)
    near=min(pole_x,key=lambda px:abs(px-x))
    cyl('Display / cantilever arm',(x,y+.18,z),(near,.875,z),.012,steel)
    for k,m in enumerate([rubber,teal]):
        cube('Display / cable connector',(-.085+k*.042,.052,-h*.32),(.027,.025,.016),black,.002,parent)
        curve(f'CH{i:02} / trailing lead {k+1}',[(x-.085+k*.042,y+.080,z-h*.32),(x-.1+k*.05,.83,z-h*.6),(x+.04,.90,z*.35),(x-.10+k*.09,.73,.10),(x+.12,.90,.018)],.0034 if k==0 else .0025,m)

# Cameras: manufactured housings, hoods, lens, IR emitters and geared brackets.
COL=CCTV
for idx,(x,z,angle) in enumerate([(-.79,2.27,-.22),(.53,2.27,.20)],1):
    e=empty(f'CCTV {idx:02} | adjustable observation camera',(x,.72,z),(math.radians(13),0,angle))
    cube('CCTV / powder-coated body',(0,0,0),(.148,.265,.123),ivory,.018,e)
    cube('CCTV / sun hood',(0,-.036,.071),(.178,.328,.016),alum,.008,e)
    for sx in [-1,1]:cube('CCTV / hood folded cheek',(sx*.084,-.036,.055),(.010,.328,.028),alum,.004,e)
    cube('CCTV / front seal',(0,-.137,0),(.129,.016,.107),rubber,.016,e)
    cyl('CCTV / lens barrel',(0,-.145,0),(0,-.175,0),.036,dark,parent=e)
    for r in [.035,.028,.024]:torus('CCTV / concentric lens ring',(0,-.179,0),r,.0027,steel if r==.035 else black,parent=e)
    cyl('CCTV / coated optical glass',(0,-.177,0),(0,-.181,0),.021,glass,parent=e)
    ball('CCTV / lens highlight',(-.006,-.182,.006),(.006,.001,.004),cyan,e)
    for j in range(10):
        a=j*math.tau/10
        ball('CCTV / IR diode',(.049*math.cos(a),-.147,.043*math.sin(a)),(.004,.002,.004),glass,e)
    ball('CCTV / red tally',(.053,-.149,-.038),(.003,.0015,.003),red,e)
    for sx in [-1,1]:
        for sz in [-1,1]:bolt('CCTV / face screw',(sx*.057,-.147,sz*.043),e,r=.003)
    text('CCTV / housing print',f'OBS / {idx:02}',(-.073,-.04,.010),.011,ink,rot=(math.pi/2,0,-math.pi/2),parent=e,font=MONO)
    cube('CCTV / cradle',(0,.036,-.079),(.09,.11,.025),dark,.004,e)
    cyl('CCTV / tilt spindle',(-.06,.035,-.080),(.06,.035,-.080),.018,steel,parent=e)
    curve('CCTV / goose-neck bracket',[(x,.76,z-.12),(x,.80,z-.22),(x,.875,z-.23),(x,.875,2.12)],.015,steel)
    curve('CCTV / coax service loop',[(x,.90,z),(x+.13,.95,z-.08),(x+.12,.98,z-.34),(x,.93,1.96)],.004,rubber)

# Signal wiring: draped, never rigid straight lines, denser behind the screens.
COL=WIRE
for i in range(44):
    x=random.uniform(-1.23,1.23);y=random.uniform(.98,1.12)
    end=random.uniform(.025,.21);phase=random.random()*math.tau
    pts=[]
    for j in range(10):
        t=j/9;z=2.24*(1-t)+end*t
        pts.append((x+math.sin(t*8+phase)*(.016+.06*t),y+math.sin(t*6+phase)*.034,z))
    m=rubber if i%6<4 else (teal if i%6==4 else orange)
    curve(f'Loom / descending signal {i+1:02}',pts,.0017 if i%3 else .0027,m)
    cyl('Loom / exit gland',(x,y,2.223),(x,y,2.247),.0065,black,16)
for i in range(28):
    cx=random.uniform(-1.05,1.05);cy=random.uniform(.61,.99)
    rx=random.uniform(.09,.29);ry=random.uniform(.045,.16)
    pts=[]
    for j in range(43):
        a=j/42*math.tau*1.35
        pts.append((cx+rx*math.cos(a),cy+ry*math.sin(a),.012+i*.0009+.003*math.sin(a*2)))
    curve(f'Floor / loose cable coil {i+1:02}',pts,.0022 if i%4 else .0036,[rubber,rubber,rubber,teal,orange][i%5],poly=True)
# Cable tray and trunk feed.
cube('Power / rear cable tray',(0,1.11,.08),(2.56,.13,.12),dark,.009)
for x in np.linspace(-1.2,1.2,30):cube('Power / cable tray slot',(float(x),1.041,.078),(.035,.003,.048),black,.004)
cube('Power / distribution unit',(-.41,.93,.18),(.40,.09,.10),black,.006)
for x in [-.54,-.46,-.38,-.30]:
    cube('PDU / socket recess',(x,.880,.18),(.05,.007,.048),dark,.004)
    for dz in [-.01,.01]:cube('PDU / contact',(x,.875,.18+dz),(.018,.002,.004),black,.001)
ball('PDU / lit rocker',(-.585,.877,.18),(.012,.003,.013),red)
for x in [-1.12,-.62,0,.6,1.12]:
    for z in [.35,.95,1.7]:
        torus('Loom / reusable cable tie',(x,.885,z),.026,.0024,black,rot=(0,0,0))

# Cast-concrete speaker stacks, turned driver profiles and visible fasteners.
def speaker_driver(parent,z,r):
    torus('Audio / cast aluminium driver flange',(0,-.166,z),r,.007,dark,parent=parent)
    torus('Audio / rolled rubber suspension',(0,-.174,z),r*.84,.010,rubber,parent=parent)
    # A radial lathed cone gives an actual concave diaphragm, not a black disk.
    verts=[];faces=[]
    profile=[(r*.80,-.172),(r*.72,-.170),(r*.42,-.132),(r*.25,-.130),(0,-.147)]
    for rr,yy in profile:
        for j in range(64):
            a=j*math.tau/64;verts.append((rr*math.cos(a),yy,z+rr*math.sin(a)))
    for k in range(len(profile)-1):
        for j in range(64):a=k*64+j;b=k*64+(j+1)%64;faces.append((a,b,b+64,a+64))
    me=bpy.data.meshes.new('Audio / radial paper cone');me.from_pydata(verts,[],faces)
    o=bpy.data.objects.new('Audio / concave paper diaphragm',me);COL.objects.link(o);o.parent=parent;me.materials.append(black)
    for p in me.polygons:p.use_smooth=True
    ball('Audio / silk dust cap',(0,-.144,z),(r*.29,.015,r*.29),dark,parent)
    for j in range(6):
        a=j*math.tau/6;bolt('Audio / driver fixing',(r*math.cos(a),-.176,z+r*math.sin(a)),parent,r=.003)

COL=SPEAKER
for idx,(x,y,levels,angle) in enumerate([(-1.14,.58,2,.10),(.98,.90,2,-.10)],1):
    for level in range(levels):
        e=empty(f'Speaker {idx}.{level+1} | cast concrete',(x,y,.06+level*.265),(0,0,angle+level*.035))
        cube('Audio / cast enclosure',(0,0,.125),(.265,.315,.25),concrete,.010,e)
        cube('Audio / front mounting recess',(0,-.160,.133),(.208,.009,.210),dark,.004,e)
        speaker_driver(e,.143,.087)
        cyl('Audio / bass reflex port',(.083,-.162,.039),(.083,-.167,.039),.016,black,parent=e)
        text('Audio / channel stencil',f'S{idx} / {level+1}',(-.108,-.166,.025),.009,ink,parent=e,font=MONO)
        for sx in [-.088,.088]:
            for sy in [-.115,.115]:cyl('Audio / rubber isolation foot',(sx,sy,-.008),(sx,sy,.009),.019,rubber,parent=e)
        curve('Audio / loudspeaker lead',[(x+.12,y+.08,.18+level*.265),(x+.18,y+.14,.1),(x+.12,1.00,.022)],.003,orange if idx==2 else rubber)

# Upholstered cinema seating. Local front is +Y, toward the screen bank.
def cushion(name,w,d,h,loc,material,parent,rotation=(0,0,0)):
    # Rounded superellipse rings, full 3D volume with a gently crowned surface.
    rings=[(-.5,.79),(-.38,.95),(0,1),(.32,.96),(.48,.83),(.54,.55),(.555,.12)]
    verts=[];faces=[];segments=64
    for z,scale in rings:
        for j in range(segments):
            a=j*math.tau/segments;ca=math.cos(a);sa=math.sin(a)
            x=math.copysign(abs(ca)**.5,ca)*w*.5*scale
            y=math.copysign(abs(sa)**.5,sa)*d*.5*scale
            verts.append((x,y,z*h))
    faces.append(tuple(range(segments-1,-1,-1)))
    for k in range(len(rings)-1):
        for j in range(segments):
            a=k*segments+j;b=k*segments+(j+1)%segments;faces.append((a,b,b+segments,a+segments))
    faces.append(tuple((len(rings)-1)*segments+j for j in range(segments)))
    me=bpy.data.meshes.new(name);me.from_pydata(verts,[],faces)
    o=bpy.data.objects.new(name,me);COL.objects.link(o);o.location=loc;o.rotation_euler=rotation;o.parent=parent;me.materials.append(material)
    for p in me.polygons:p.use_smooth=True
    sub=o.modifiers.new('Tailored cushion subdivision','SUBSURF');sub.levels=2;sub.render_levels=2
    return o

exec(compile((ROOT/'scripts/cinema_seats.py').read_text(), str(ROOT/'scripts/cinema_seats.py'), 'exec'))

# Architectural lighting fixtures with real emitters; linked named light objects.
COL=LIGHT
def area(name,loc,target,power,color,size,size_y=None):
    d=bpy.data.lights.new(name,'AREA');d.energy=power;d.color=color
    d.shape='RECTANGLE' if size_y else 'DISK';d.size=size
    if size_y:d.size_y=size_y
    o=bpy.data.objects.new(name,d);LIGHT.objects.link(o);o.location=loc;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler();return o

cube('Light / gallery track',(0,.25,2.727),(2.45,.044,.054),dark,.006)
for x,target in [(-.91,(-.7,.8,1.2)),(.0,(.30,-.50,.55)),(.92,(.65,.8,1.3))]:
    cyl('Track / hanging mount',(x,.25,2.73),(x,.25,2.65),.012,steel)
    o=empty('Track / adjustable lamp',(x,.25,2.60))
    direction=Vector(target)-o.location;o.rotation_euler=direction.to_track_quat('Z','Y').to_euler()
    cyl('Track / lamp barrel',(0,0,-.05),(0,0,.05),.044,dark,parent=o)
    cyl('Track / recessed warm lens',(0,0,.051),(0,0,.053),.035,warm,parent=o)
    ld=bpy.data.lights.new('Gallery / focused 3000 K pool','SPOT');ld.energy=42;ld.color=(1,.73,.49);ld.spot_size=math.radians(72);ld.spot_blend=.7;ld.shadow_soft_size=.06
    lo=bpy.data.objects.new(ld.name,ld);LIGHT.objects.link(lo);lo.location=(x,.25,2.54);lo.rotation_euler=direction.to_track_quat('-Z','Y').to_euler()
cube('Light / rear concealed linear housing',(0,1.13,2.725),(2.53,.06,.048),dark,.006)
cube('Light / rear opal diffuser',(0,1.091,2.71),(2.46,.012,.022),warm,.004)
area('Gallery / broad warm key',(-.5,-1.5,3.6),(0,.5,1),155,(1,.79,.59),2.8,2.0)
area('Gallery / rear grazing strip',(0,.94,2.67),(0,1.2,1.50),32,(1,.65,.36),2.35,.11)
area('Gallery / soft cool fill',(2.9,-.65,2.2),(0,.6,1.1),105,(.57,.77,1),2,2.4)
area('Displays / cyan spill',(-.15,.38,1.32),(.25,-.65,.67),12,(.21,.64,1),1.5,.75)
area('Gallery / cinema seating edge',(1.2,.35,2.35),(.1,-.6,.7),35,(1,.48,.24),.7,1.2)

# Gallery cutaway sits on a quiet neutral studio ground.
COL=STAGE
ground=mat('PRESENTATION / warm neutral surround',(.19,.205,.21),rough=.87)
cube('Presentation / infinite ground',(0,0,-.175),(200,200,.05),ground,0)

COL=CAM
def camera(name,loc,target,lens=45,ortho=None):
    d=bpy.data.cameras.new(name);o=bpy.data.objects.new(name,d);CAM.objects.link(o)
    o.location=loc;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler();d.lens=lens;d.clip_start=.03;d.clip_end=200
    if ortho:d.type='ORTHO';d.ortho_scale=ortho
    return o
hero=camera('CAM 01 | Architectural cutaway',(5.1,-7.4,4.7),(0,.14,1.20),ortho=5.45)
front=camera('CAM 02 | Observer approach',(.25,-3.48,1.75),(0,.74,1.29),lens=35)
detail=camera('CAM 03 | Signal apparatus',(-1.00,-1.40,1.80),(.06,.70,1.55),lens=52)
chaircam=camera('CAM 04 | Cinema seating',(1.45,.22,1.36),(.00,-.57,.61),lens=40)
S.camera=hero

# Embed reference imagery for future editing without putting it in the render.
COL=REF
for i,name in enumerate(['sketch.jpg','ref1.png','ref2.png']):
    im=bpy.data.images.load(str(ROOT/'reference'/name));im.pack()
    o=empty('Reference / '+name,(4+i*2,2,1.5));o.empty_display_type='IMAGE';o.data=im;o.empty_display_size=1.8

# Rendering and portable file configuration.
S.render.engine='CYCLES'
S.cycles.samples=128;S.cycles.use_denoising=True
S.cycles.adaptive_threshold=.025
S.cycles.max_bounces=8;S.cycles.diffuse_bounces=4;S.cycles.glossy_bounces=4
prefs=bpy.context.preferences.addons['cycles'].preferences
try:
    prefs.compute_device_type='METAL';prefs.get_devices()
    for d in prefs.devices:d.use=d.type=='METAL'
    S.cycles.device='GPU'
except Exception:S.cycles.device='CPU'
S.world=bpy.data.worlds.new('World / blue-hour gallery ambient');S.world.use_nodes=True
S.world.node_tree.nodes['Background'].inputs[0].default_value=(.18,.22,.28,1)
S.world.node_tree.nodes['Background'].inputs[1].default_value=.20
S.view_settings.view_transform='AgX'
try:S.view_settings.look='AgX - Medium High Contrast'
except Exception:pass
S.render.resolution_x=2400;S.render.resolution_y=2000;S.render.resolution_percentage=100
S.render.image_settings.file_format='PNG';S.render.image_settings.color_mode='RGBA';S.render.image_settings.color_depth='8'
S.render.film_transparent=False
S.render.filepath='//renders/01_architectural_cutaway.png'
S.render.fps=24;S.frame_start=1;S.frame_end=240
for i,c in enumerate([hero,front,detail,chaircam]):
    marker=S.timeline_markers.new(c.name,frame=i*60+1);marker.camera=c
S.frame_set(1)
# Save an inviting camera view and collapse the visual noise in the outliner.
for screen in bpy.data.screens:
    for a in screen.areas:
        if a.type=='VIEW_3D':
            a.spaces.active.region_3d.view_perspective='CAMERA'
            a.spaces.active.clip_end=300
            a.spaces.active.shading.type='MATERIAL'
            a.spaces.active.overlay.show_overlays=False
bpy.ops.object.select_all(action='DESELECT')
S['Build script']='//scripts/build_exhibition.py'
S['Screen content']='Original AI-generated portrait + authored procedural signal fields; still images, replaceable with video'
readme=bpy.data.texts.new('READ ME · AFTERIMAGE')
readme.write('AFTERIMAGE\n\nRoom interior: 2.800 × 2.400 × 2.800 m. All geometry is in metres.\n\n01 Architectural cutaway is the default camera. Other cameras: observer approach, signal apparatus, cinema seating. Timeline markers switch views at frames 1 / 61 / 121 / 181.\n\nCollections 01–13 organize architecture, hidden room closure, support structure, displays, cabling, surveillance, speakers, paired cinema seats, lettering, lighting, cameras, surround and references. Enable collection 02 to restore the right wall and ceiling for inside views.\n\nEach display has a parent Empty. Move that assembly to adjust its housing, surface and detail components together; rack arms and routed cables remain separately editable. Material names describe their finishes. Image assets and fonts are packed.\n\nArtwork is a designed still-image proposal, not a live surveillance or playback implementation.\n\nSee docs/DESIGN.md and scripts/build_exhibition.py alongside this file.\n')
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'AFTERIMAGE_Exhibition.blend'))

summary={'room_interior_m':[2.8,2.4,2.8],'objects':len(bpy.data.objects),'mesh_objects':sum(o.type=='MESH' for o in bpy.data.objects),'curve_objects':sum(o.type=='CURVE' for o in bpy.data.objects),'materials':len(bpy.data.materials),'images':len(bpy.data.images),'cameras':[c.name for c in [hero,front,detail,chaircam]],'display_count':11,'cctv_count':2,'speaker_enclosures':4,'cinema_seats':2,'packed_images':all(i.packed_file is not None for i in bpy.data.images if i.source=='FILE')}
(ROOT/'docs/scene_manifest.json').write_text(json.dumps(summary,indent=2))
print('BUILD_COMPLETE '+json.dumps(summary),flush=True)

args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
if '--preview' in args:
    S.render.resolution_percentage=42;S.cycles.samples=24;S.cycles.adaptive_threshold=.06
    (ROOT/'renders/previews').mkdir(exist_ok=True)
    S.render.filepath=str(ROOT/'renders/previews/build_preview.png')
    bpy.ops.render.render(write_still=True)
elif '--render-all' in args:
    for i,(cam,filename,res) in enumerate([(hero,'01_architectural_cutaway',(2400,2000)),(front,'02_observer_approach',(2200,2000)),(detail,'03_signal_apparatus',(2200,1650)),(chaircam,'04_cinema_seating',(1800,1800))]):
        S.frame_set(i*60+1)
        CLOSURE.hide_render=i!=1
        S.camera=cam;S.render.resolution_x,S.render.resolution_y=res
        S.render.filepath=str(ROOT/f'renders/{filename}.png');bpy.ops.render.render(write_still=True)
