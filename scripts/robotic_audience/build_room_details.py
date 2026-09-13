"""Room architecture, called from build_scene.py with its modeling helpers.

Pinterest images inform composition only. The two downloaded Poly Haven PBR
materials are CC0, packed into the blend, and credited in ROOM_REFERENCES.md.
"""
import bpy, math
from pathlib import Path
from mathutils import Vector
ENV=COL['ENVIRONMENT']
def box(n,p,d,m,b=.005): return cube(n,p,d,m,b,c=ENV)
def tube(n,a,b,r,m): return rod(n,a,b,r,m,c=ENV)
def wire(n,p,r,m): return cable(n,p,r,m,c=ENV)
def label(n,body,p,size,m,rotation=(math.pi/2,0,0),align='LEFT'):
    d=bpy.data.curves.new(n+'_DATA','FONT');d.body=body;d.size=size;d.align_x=align;d.extrude=.0001
    o=bpy.data.objects.new(n,d);ENV.objects.link(o);o.location=p;o.rotation_euler=rotation;d.materials.append(m);return o
def pbr(n,asset,width,tint=(1,1,1),metal=0):
    m=material(n,tint,.8,metal);nt=m.node_tree;p=nt.nodes['Principled BSDF']
    tc=nt.nodes.new('ShaderNodeTexCoord');mp=nt.nodes.new('ShaderNodeVectorMath');mp.operation='SCALE';mp.inputs[3].default_value=1/width
    nt.links.new(tc.outputs['Object'],mp.inputs[0])
    for kind in ['diff','rough','disp']:
        path=ROOT/'robotic_audience/assets/polyhaven'/f'{asset}_{kind}_2k.jpg'
        if not path.exists(): raise FileNotFoundError(path)
        im=bpy.data.images.load(str(path),check_existing=True);im.name=asset.upper()+'_'+kind.upper();im.pack()
        if kind!='diff': im.colorspace_settings.name='Non-Color'
        tex=nt.nodes.new('ShaderNodeTexImage');tex.image=im;tex.projection='BOX';tex.projection_blend=.15;nt.links.new(mp.outputs[0],tex.inputs[0])
        if kind=='diff':
            mix=nt.nodes.new('ShaderNodeMixRGB');mix.blend_type='MULTIPLY';mix.inputs[0].default_value=1;mix.inputs[2].default_value=(*tint,1)
            nt.links.new(tex.outputs['Color'],mix.inputs[1]);nt.links.new(mix.outputs[0],p.inputs['Base Color'])
        elif kind=='rough':nt.links.new(tex.outputs['Color'],p.inputs['Roughness'])
        else:
            bump=nt.nodes.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.3;bump.inputs['Distance'].default_value=.002
            nt.links.new(tex.outputs[0],bump.inputs['Height']);nt.links.new(bump.outputs[0],p.inputs['Normal'])
    m['ASSET_SOURCE']='https://polyhaven.com/a/'+asset;m['LICENSE']='CC0';return m
concrete=pbr('MAT_ROOM_CAST_CONCRETE','concrete_wall_009',1.8,(.46,.49,.50))
blue=pbr('MAT_ROOM_BLUE_STEEL','blue_metal_plate',2.5,(.40,.55,.58),.52)
charcoal=material('MAT_ROOM_POWDERCOAT',(.032,.044,.048),.68,.3,140)
rubber=material('MAT_ROOM_ACOUSTIC',(.022,.028,.026),.93,texture=250)
amber=material('MAT_ROOM_AMBER_LENS',(.65,.22,.045),.4)
teal=material('MAT_ROOM_TEAL_LENS',(.02,.31,.32),.38)
for m,col,strength in [(amber,(1,.34,.075),2),(teal,(.06,.63,.70),2.5)]:
    p=m.node_tree.nodes['Principled BSDF'];p.inputs['Emission Color'].default_value=(*col,1);p.inputs['Emission Strength'].default_value=strength
paint=material('MAT_ROOM_FLOOR_STENCIL',(.41,.40,.29),.93)
bpy.data.objects['ROOM_WALL_NEG_X'].data.materials[0]=concrete
bpy.data.objects['ROOM_WALL_POS_Y'].data.materials[0]=charcoal
bpy.data.objects['ROOM_WALL_POS_X'].data.materials[0]=blue
bpy.data.objects['ROOM_CEILING'].data.materials[0]=charcoal

# Flush seams and cast-wall ties preserve the 0.55 m left service aisle.
for y in [-1,-.25,.50,1.25]:
    box('ROOM_LEFT_FORMWORK_SEAM_'+str(y),(-1.4998,y,1.5),(.0003,.004,2.95),M['wire'],0)
    for z in [.48,1.38,2.28]:
        tube('ROOM_LEFT_FORMWORK_TIE_'+str(y)+'_'+str(z),(-1.500,y+.20,z),(-1.4994,y+.20,z),.013,charcoal)
for z in [.85,2.30]:box('ROOM_LEFT_CAST_JOINT_'+str(z),(-1.4998,0,z),(.0003,2.94,.003),M['wire'],0)
label('ROOM_LEFT_INDEX','04',(-1.4993,.66,1.90),.23,paint,(math.pi/2,0,math.pi/2))
label('ROOM_LEFT_CAPTION','AUDIENCE',(-1.4993,.66,1.80),.032,paint,(math.pi/2,0,math.pi/2))

# The right wall is a shallow service facade with mixed replaceable panels.
for j,y in enumerate([-1.08,-.46,.16,.78,1.31]):
    for k,z in enumerate([.44,1.07,1.73,2.36]):
        box(f'ROOM_SERVICE_PANEL_{j}_{k}',(1.489,y,z),(.018,.53 if j<4 else .42,.59),blue if (j+k)%3 else charcoal,.007)
        for dy in [-.21,.21]:
            for dz in [-.245,.245]:tube(f'ROOM_PANEL_FASTENER_{j}_{k}_{dy}_{dz}',(1.470,y+dy,z+dz),(1.480,y+dy,z+dz),.006,M['metal'])
for y in [-.78,-.16,.46,1.06]:
    tube('ROOM_WALL_CONDUIT_'+str(y),(1.446,y,1.91),(1.446,y,2.83),.010,M['metal'])
    for z in [2.0,2.45,2.75]:box('ROOM_CONDUIT_CLIP_'+str(y)+'_'+str(z),(1.461,y,z),(.030,.040,.025),charcoal)
box('ROOM_SERVICE_CABINET',(1.431,.14,1.92),(.12,.50,.62),charcoal,.012)
box('ROOM_CABINET_DOOR',(1.367,.14,1.92),(.006,.46,.58),blue,.006)
for z in [1.73+i*.027 for i in range(7)]:box('ROOM_CABINET_LOUVER_'+str(z),(1.360,.14,z),(.005,.32,.009),M['wire'],.002)
box('ROOM_CABINET_HANDLE',(1.345,-.038,2.04),(.024,.015,.085),M['metal'])
label('ROOM_CABINET_LEGEND','ARCHIVE / 04',(1.354,.33,2.145),.025,M['pvc'],(math.pi/2,0,-math.pi/2))
# Three physically framed status displays with deliberately authored abstract graphics.
for j,(y,z,w,h) in enumerate([(-.90,1.91,.34,.23),(-.41,2.12,.27,.18),(.75,1.95,.40,.27)]):
    box(f'ROOM_STATUS_MONITOR_{j}',(1.429,y,z),(.10,w+.035,h+.035),charcoal,.009)
    box(f'ROOM_STATUS_GLASS_{j}',(1.376,y,z),(.004,w,h),M['pcb'],.003)
    for line in range(4):
        pts=[(1.371,y-w*.42+t*w*.035,z-h*.32+line*h*.2+.006*math.sin(t*(1.1+j))) for t in range(24)]
        wire(f'ROOM_MONITOR_WAVE_{j}_{line}',pts,.0007,teal if j!=1 else amber)
    for q in range(3):box(f'ROOM_MONITOR_STATUS_{j}_{q}',(1.37,y-w*.32+q*w*.2,z+h*.40),(.003,.022,.007),amber,.001)

# Rear projection becomes a framed architectural feature, with acoustic fins.
box('ROOM_PROJECTION_BACKPLATE',(0,1.478,2.11),(1.85,.025,.94),M['wire'],.012)
for n in ['PROJECTION_FIELD']+[f'PROJECTION_WAVEFORM_{i}' for i in range(3)]:
    bpy.data.objects[n].location.y-=.047
for o in bpy.data.objects:
    if o.name.startswith('PROJECTION_BRACKET_'):o.location.y-=.047
for x in [-.92,.92]:box('ROOM_PROJECTION_EDGE_'+str(x),(x,1.443,2.11),(.016,.015,.94),M['metal'],.003)
for x in [-1.30,-1.22,-1.14,-1.06,1.06,1.14,1.22,1.30]:
    box('ROOM_REAR_ACOUSTIC_FIN_'+str(x),(x,1.459,1.79),(.042,.075,1.82),rubber,.009)
label('ROOM_EXHIBITION_TITLE','FUTURE ALUMNI',(0,1.447,2.69),.102,M['pvc'],align='CENTER')
label('ROOM_EXHIBITION_SUBTITLE','A LECTURE FOR A PREDICTABLE FUTURE',(0,1.447,2.60),.022,paint,align='CENTER')
box('ROOM_BACK_RECESSED_RAIL',(0,1.462,.31),(2.83,.025,.095),charcoal)

# A suspended ladder tray and supported loops make the infrastructure legible.
for x in [-.19,.19]:box('ROOM_CEILING_TRAY_RAIL_'+str(x),(x,.06,2.78),(.025,2.60,.045),M['metal'])
for k in range(14):box('ROOM_CEILING_TRAY_RUNG_'+str(k),(0,-1.12+k*.18,2.762),(.39,.014,.014),charcoal,.003)
for i in range(7):
    x=-.135+i*.042
    wire('ROOM_OVERHEAD_TRUNK_'+str(i),[(x,-1.34,2.80),(x,-.75,2.80),(x,.2,2.80),(x,.83,2.79),(.85,1.32-i*.024,2.78),(1.38,1.32-i*.024,2.75),(1.39,1.32-i*.024,2.47)],.006 if i%3 else .008,[M['wire'],M['wire'],M['orange'],M['cyanwire']][i%4])
for i in range(5):
    y=-.92+i*.49
    wire('ROOM_HIGH_SERVICE_LOOP_'+str(i),[(.16,y,2.80),(.48,y,2.67),(.83,y+.03,2.58),(1.19,y+.05,2.70),(1.43,y+.05,2.79)],.007,M['wire'])
for x in [-1.23,1.23]:
    tube('ROOM_UTILITY_PIPE_'+str(x),(x,-1.32,2.89),(x,1.40,2.89),.026,blue)
    for y in [-1.18,-.42,.42,1.20]:
        box('ROOM_UTILITY_HANGER_'+str(x)+'_'+str(y),(x,y,2.944),(.075,.025,.105),charcoal)
# Warm/cool practicals add color separation while white light keeps gloves readable.
box('ROOM_TEAL_LIGHT_HOUSING',(-1.437,.10,2.41),(.070,1.92,.058),charcoal)
box('ROOM_TEAL_DIFFUSER',(-1.397,.10,2.41),(.008,1.86,.026),teal,.003)
area('LIGHT_ROOM_TEAL',(-1.34,.15,2.39),(.20,.15,1.15),42,(.10,.61,.67),1.5,.15)
for j,y in enumerate([-.70,.62]):
    box('ROOM_AMBER_LIGHT_'+str(j),(1.391,y,2.55),(.10,.20,.065),charcoal)
    box('ROOM_AMBER_DIFFUSER_'+str(j),(1.335,y,2.55),(.006,.17,.035),amber,.003)
    area('LIGHT_ROOM_AMBER_'+str(j),(1.30,y,2.51),(0,y,.8),20,(1,.42,.12),.25,.15)

# Flat paint and shallow floor seams differentiate zones without raised clutter.
for x in [-1.02,1.08]:box('ROOM_FLOOR_AISLE_MARK_'+str(x),(x,-.08,.0005),(.022,2.65,.0006),paint,0)
for y in [-1.10,-.30,.50]:box('ROOM_FLOOR_PANEL_JOINT_'+str(y),(0,y,.0006),(1.95,.003,.0005),M['wire'],0)
label('ROOM_ENTRY_FLOOR_MARK','04  /  AUDIENCE',(-.28,-1.33,.001),.047,paint,(0,0,0))
for j in range(5):
    b=box('ROOM_ENTRY_AMBER_DASH_'+str(j),(-.22+j*.11,-1.40,.0006),(.058,.013,.0005),paint,0)
ENV['DESIGN_REFERENCE']='Pinterest cyberpunk chamber; Poly Haven cast concrete and blue steel'
ENV['ASSET_LICENSE']='CC0 textures packed; reference artwork is not embedded'
result={'room_detail_objects':len(ENV.objects),'downloaded_materials':[concrete.name,blue.name]}
