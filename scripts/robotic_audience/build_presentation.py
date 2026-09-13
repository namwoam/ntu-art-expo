"""Reference-led material, prop and cutaway presentation pass.

Native Blender geometry. No reference image is used as a rendered backdrop.
"""
import bpy,math,random
from mathutils import Vector
ENV=COL['ENVIRONMENT'];STAGE=COL['STAGE']
def box(n,p,d,m,b=.005):return cube(n,p,d,m,b,c=ENV)
def tube(n,a,b,r,m):return rod(n,a,b,r,m,c=ENV)
def line(n,p,r,m):return cable(n,p,r,m,c=ENV)
def geo(n,v,f,m):
    d=bpy.data.meshes.new(n+'_DATA');d.from_pydata(v,[],f);d.update();o=bpy.data.objects.new(n,d);ENV.objects.link(o);d.materials.append(m)
    for p in d.polygons:p.use_smooth=True
    return o
def glazed_tile(n,axes):
    m=material(n,(.025,.09,.068),.35,.12);nt=m.node_tree;p=nt.nodes['Principled BSDF'];p.inputs['Coat Weight'].default_value=.25;p.inputs['Coat Roughness'].default_value=.30
    tc=nt.nodes.new('ShaderNodeTexCoord');sp=nt.nodes.new('ShaderNodeSeparateXYZ');co=nt.nodes.new('ShaderNodeCombineXYZ');nt.links.new(tc.outputs['Object'],sp.inputs[0])
    for i,a in enumerate(axes):nt.links.new(sp.outputs[a],co.inputs[i])
    br=nt.nodes.new('ShaderNodeTexBrick');br.offset=0;br.inputs['Scale'].default_value=1;br.inputs['Brick Width'].default_value=.30;br.inputs['Row Height'].default_value=.30
    br.inputs['Mortar Size'].default_value=.004;br.inputs['Mortar Smooth'].default_value=.02
    br.inputs['Color1'].default_value=(.022,.085,.061,1);br.inputs['Color2'].default_value=(.050,.16,.118,1);br.inputs['Mortar'].default_value=(.048,.061,.051,1)
    nt.links.new(co.outputs[0],br.inputs['Vector']);nt.links.new(br.outputs['Color'],p.inputs['Base Color'])
    bump=nt.nodes.new('ShaderNodeBump');bump.invert=True;bump.inputs['Distance'].default_value=.004;bump.inputs['Strength'].default_value=.35
    nt.links.new(br.outputs['Fac'],bump.inputs['Height']);nt.links.new(bump.outputs[0],p.inputs['Normal']);return m
tile=glazed_tile('MAT_GLAZED_INSTITUTIONAL_GREEN',(0,2,1))
bpy.data.objects['ROOM_WALL_POS_Y'].data.materials[0]=tile
char=bpy.data.materials['MAT_ROOM_POWDERCOAT'];amber=bpy.data.materials['MAT_ROOM_AMBER_LENS'];teal=bpy.data.materials['MAT_ROOM_TEAL_LENS']
bronze=material('MAT_AGED_BRONZE',(.20,.104,.039),.39,.78,190)
paper=material('MAT_AGED_PAPER',(.53,.48,.32),.9,texture=280)
green=material('MAT_PLANT_DEEP_GREEN',(.016,.086,.039),.43)
leafedge=material('MAT_LEAF_VEIN',(.14,.25,.068),.62)
linen=material('MAT_TRANSLUCENT_ARCHIVE_CURTAIN',(.38,.39,.29),.92,texture=520)
nt=linen.node_tree;bs=nt.nodes['Principled BSDF'];bs.inputs['Sheen Weight'].default_value=.5
tr=nt.nodes.new('ShaderNodeBsdfTransparent');tr.inputs[0].default_value=(.62,.72,.64,1)
mx=nt.nodes.new('ShaderNodeMixShader');mx.inputs[0].default_value=.48;nt.links.new(tr.outputs[0],mx.inputs[1]);nt.links.new(bs.outputs[0],mx.inputs[2]);nt.links.new(mx.outputs[0],nt.nodes['Material Output'].inputs['Surface'])
# Folded, partly sheer curtain wings overlap the institutional wall in depth.
for side,a,b,low in [('L',-.95,-.69,.48),('R',1.04,1.38,.27)]:
    vs=[];fs=[];N=40;K=24
    for j in range(K+1):
        t=j/K;z=2.73*(1-t)+low*t
        for i in range(N+1):
            u=i/N;x=a+(b-a)*u+.011*math.sin(t*4+u*2)*t
            y=1.391+.018*math.cos(u*12*math.pi)+.009*math.sin(t*3+u*4)
            vs.append((x,y,z+.009*math.sin(u*11)*t))
    for j in range(K):
        for i in range(N):q=j*(N+1)+i;fs.append((q,q+1,q+N+2,q+N+1))
    o=geo('ROOM_CURTAIN_'+side,vs,fs,linen);sol=o.modifiers.new('THIN_WOVEN_CLOTH','SOLIDIFY');sol.thickness=.00045
    tube('ROOM_CURTAIN_TRACK_'+side,(a-.02,1.392,2.765),(b+.02,1.392,2.765),.008,bronze)
    for i in range(9):
        x=a+(b-a)*i/8
        line('ROOM_CURTAIN_RING_'+side+'_'+str(i),[(x,1.39+.009*math.cos(t),2.752+.018*math.sin(t)) for t in [k*math.tau/20 for k in range(21)]],.0017,bronze)
area('LIGHT_CURTAIN_WARM',(-.88,1.476,1.43),(-.72,.0,1.0),26,(1,.47,.15),.20,.65)

# An intentionally varied cluster of analogue clock mechanisms.
for j,(y,z,r) in enumerate([(.81,2.55,.16),(1.18,2.31,.105),(.43,2.35,.088)]):
    tube('ROOM_CLOCK_CASE_'+str(j),(1.48,y,z),(1.425,y,z),r,char if j==0 else bronze)
    tube('ROOM_CLOCK_FACE_'+str(j),(1.421,y,z),(1.418,y,z),r*.90,paper if j!=1 else M['pcb'])
    for k in range(12):
        a=k*math.tau/12;rr=r*.76
        tick=box(f'ROOM_CLOCK_TICK_{j}_{k}',(1.414,y+rr*math.sin(a),z+rr*math.cos(a)),(.003,.007,r*.14),char if j!=1 else paper,.001)
        tick.rotation_euler.x=-a
    for k,(a,ratio) in enumerate([(.72+j*.8,.62),(2.85-j*.7,.40)]):
        tube(f'ROOM_CLOCK_HAND_{j}_{k}',(1.405,y,z),(1.405,y+r*ratio*math.sin(a),z+r*ratio*math.cos(a)),.003,bronze if j!=1 else paper)
    tube('ROOM_CLOCK_SPINDLE_'+str(j),(1.414,y,z),(1.398,y,z),.009,bronze)

# A reclaimed broadcast trolley adds one grounded, useful prop assemblage.
tx,ty=-.49,.93
for x in [tx-.16,tx+.16]:
    for y in [ty-.15,ty+.15]:
        tube('ROOM_TROLLEY_LEG_'+str(x)+'_'+str(y),(x,y,.05),(x,y,.73),.012,M['metal'])
        ball('ROOM_TROLLEY_CASTER_'+str(x)+'_'+str(y),(x,y,.045),(.021,.024,.024),M['wire'],c=ENV)
for z in [.15,.70]:box('ROOM_TROLLEY_SHELF_'+str(z),(tx,ty,z),(.40,.37,.025),char,.012)
box('ROOM_ARCHIVE_AMP',(tx,ty,.24),(.33,.29,.14),char,.007)
for i in range(13):box('ROOM_AMP_VENT_'+str(i),(tx-.13+i*.021,ty-.151,.25),(.008,.002,.084),M['wire'],.002)
for x in [tx-.11,tx+.105]:tube('ROOM_AMP_KNOB_'+str(x),(x,ty-.15,.205),(x,ty-.165,.205),.011,bronze)
box('ROOM_CRT_CASING',(tx,ty,.93),(.345,.29,.36),char,.027)
box('ROOM_CRT_BEZEL',(tx,ty-.153,.955),(.307,.036,.255),M['servo'],.026)
screen=box('ROOM_CRT_GLASS',(tx,ty-.176,.958),(.271,.013,.211),M['pcb'],.029)
for k in range(18):
    z=.87+k*.010
    line('ROOM_CRT_SCANLINE_'+str(k),[(tx-.119,ty-.184,z),(tx+.119,ty-.184,z)],.0007,teal)
line('ROOM_CRT_SIGNAL',[(tx-.12+t*.01,ty-.186,.968+.023*math.sin(t*.74)*math.sin(t*.3)) for t in range(25)],.0017,teal)
for j in range(3):tube('ROOM_CRT_BUTTON_'+str(j),(tx+.03+j*.033,ty-.165,.823),(tx+.03+j*.033,ty-.176,.823),.007,bronze)
for j in range(3):
    o=box('ROOM_ARCHIVE_FOLDER_'+str(j),(tx,ty,1.127+j*.016),(.28-j*.015,.23,.013),paper if j!=1 else M['webbing'],.002);o.rotation_euler.z=[.05,-.08,.015][j]
line('ROOM_TROLLEY_POWER_DROP',[(tx+.15,ty,.74),(tx+.17,ty,.49),(tx+.17,ty,.17),(tx+.19,ty,.02),(tx+.3,1.30,.01)],.004,M['wire'])

# A small plant softens the hard materials, echoing the supplied diorama.
cx,cy=1.15,.97
for z,r in [(.08,.105),(.19,.085)]:tube('ROOM_PLANTER_'+str(z),(cx,cy,z-.055),(cx,cy,z+.055),r,char)
for j in range(9):
    a=j*2.4;length=.19+.045*(j%3);top=.35+.06*(j%4)
    stem=(cx+.035*math.cos(a),cy+.035*math.sin(a),top)
    line('ROOM_PLANT_STEM_'+str(j),[(cx,cy,.24),stem],.0027,leafedge)
    vs=[];fs=[]
    for k in range(9):
        t=k/8;wid=.039*math.sin(math.pi*t);rad=t*length
        for side in [-1,0,1]:
            vs.append((stem[0]+rad*math.cos(a)+side*wid*math.sin(a),stem[1]+rad*math.sin(a)-side*wid*math.cos(a),stem[2]+.075*math.sin(t*math.pi)-.052*t-.008*abs(side)))
    for k in range(8):
        for side in range(2):q=k*3+side;fs.append((q,q+3,q+4,q+1))
    o=geo('ROOM_PLANT_LEAF_'+str(j),vs,fs,green);sol=o.modifiers.new('LEAF_EDGE_THICKNESS','SOLIDIFY');sol.thickness=.0007
    line('ROOM_LEAF_MIDRIB_'+str(j),[vs[k*3+1] for k in range(9)],.0007,leafedge)

# Tone and illumination: retain the +35% shout change at lower base intensity.
for n in ['LIGHT_CEILING_L','LIGHT_CEILING_R']:bpy.data.objects[n].data.energy=62
bpy.data.objects['LIGHT_ENTRY_FILL'].data.energy=26
for layer in bpy.data.objects['LIGHT_FRONT_WHITE'].data.animation_data.action.layers:
    for strip in layer.strips:
        for bag in strip.channelbags:
            for fc in bag.fcurves:
                for kp in fc.keyframe_points:kp.co.y*=.45
bpy.data.objects['LIGHT_ROOM_TEAL'].data.energy=34
for n in ['LIGHT_ROOM_AMBER_0','LIGHT_ROOM_AMBER_1']:bpy.data.objects[n].data.energy=29
for n in ['MAT_GLOVE_WHITE','MAT_PVC_OFFWHITE']:
    bpy.data.materials[n].node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value=.86
bpy.data.materials['MAT_FLOOR_DARK_GREY'].node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value=.64
world.node_tree.nodes['Background'].inputs['Strength'].default_value=.12

# A true cutaway scene shares the same installation, with a removable shell.
shell=bpy.data.collections.new('COLL_CUTAWAY_REMOVABLE_SHELL');COL['ENVIRONMENT'].children.link(shell)
prefixes=('ROOM_LEFT_','ROOM_TEAL_','ROOM_CEILING_','ROOM_OVERHEAD_','ROOM_HIGH_','ROOM_UTILITY_','CEILING_','ENTRY_CURTAIN_')
for o in list(ENV.objects):
    if o.name in ['ROOM_WALL_NEG_X','ROOM_CEILING'] or o.name.startswith(prefixes):
        ENV.objects.unlink(o);shell.objects.link(o)
cut=S3.copy();cut.name='SCENE_PRESENTATION_CUTAWAY';cut.use_fake_user=True;exclude(cut,shell.name)
hero=camera('CAM_ARCHITECTURAL_CUTAWAY',(-4.65,-6.60,4.55),(0,.10,1.23),50);hero.data.type='ORTHO';hero.data.ortho_scale=5.35
cut.camera=hero;cut.render.resolution_x=1600;cut.render.resolution_y=1600;cut.render.film_transparent=False
studio=world.copy();studio.name='WORLD_CUTAWAY_STUDIO';studio.node_tree.nodes['Background'].inputs['Color'].default_value=(.08,.086,.093,1);studio.node_tree.nodes['Background'].inputs['Strength'].default_value=.6;cut.world=studio
area('LIGHT_CUTAWAY_SOFTBOX',(-3,-3,5),(0,0,1),140,(.74,.84,.87),4,4)
cut['PRESENTATION']='Reference-led cutaway; omitted left wall and ceiling are recorded in a separate collection.'
cut['QUALITY_REFERENCE']='another-room-reference.png'
for sc in [S,S4,S3,cut]:
    sc.render.engine='CYCLES';sc.cycles.samples=96;sc.cycles.use_denoising=True;sc.cycles.max_bounces=8
    sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast';sc.view_settings.exposure=-.15
    sc.render.image_settings.color_mode='RGBA' if sc==cut else 'RGB';sc.frame_set(125)
prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='METAL';prefs.get_devices()
for d in prefs.devices:d.use=d.type=='METAL'
for sc in [S,S4,S3,cut]:sc.cycles.device='GPU'
bpy.context.window.scene=S3
result={'cutaway_scene':cut.name,'reference':'another-room-reference.png','engine':'Cycles / Metal','primary_count':3}
