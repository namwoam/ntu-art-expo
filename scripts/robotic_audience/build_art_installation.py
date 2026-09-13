"""Abstract response installation: meaningful interaction, orange light, open space."""
import bpy, math, hashlib
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[2]
old=bpy.data.collections.get('COLL_ABSTRACT_INSTALLATION')
if old:
    for o in list(old.objects):bpy.data.objects.remove(o,do_unlink=True)
    bpy.data.collections.remove(old)
C=bpy.data.collections.new('COLL_ABSTRACT_INSTALLATION');bpy.data.collections['COLL_ENVIRONMENT'].children.link(C)
def mesh(n,vs,fs,mat,thickness=0):
    d=bpy.data.meshes.new(n+'_DATA');d.from_pydata(vs,[],fs);d.update();d.materials.append(mat);o=bpy.data.objects.new(n,d);C.objects.link(o)
    if thickness:
        sol=o.modifiers.new('MATERIAL_THICKNESS','SOLIDIFY');sol.thickness=thickness
        b=o.modifiers.new('SOFT_EDGE','BEVEL');b.width=.002;b.segments=3
    for p in d.polygons:p.use_smooth=True
    o['ARTWORK_ELEMENT']=True;return o
def line(n,pts,r,m):
    d=bpy.data.curves.new(n+'_DATA','CURVE');d.dimensions='3D';d.bevel_depth=r;d.bevel_resolution=3;d.resolution_u=12
    s=d.splines.new('BEZIER');s.bezier_points.add(len(pts)-1)
    for p,co in zip(s.bezier_points,pts):p.co=co;p.handle_left_type='AUTO';p.handle_right_type='AUTO'
    d.materials.append(m);o=bpy.data.objects.new(n,d);C.objects.link(o);return o
def material(n,col,metal=0,rough=.5):
    m=bpy.data.materials.get(n) or bpy.data.materials.new(n);m.use_nodes=True;p=m.node_tree.nodes['Principled BSDF'];p.inputs['Base Color'].default_value=(*col,1);p.inputs['Metallic'].default_value=metal;p.inputs['Roughness'].default_value=rough;return m
remove=('SET_AUX_','SET_SIDE_','SET_MODULE_','SET_BAY_','SET_CREDENZA_',
        'SET_MACHINE_','SET_FLANGE_','SET_SIGHT_','SET_MAIN_MONITOR_',
        'SET_SCREEN_','SET_DISPLAY_','SET_FLOATING_GRAPH_', 'SET_SUSPENDED_SCREEN_',
        'SET_REAR_','SET_BEAM_','SET_GANTRY_','SET_HANGING_LOOM_',
        'SET_FLOOR_SERVICE_','SET_FLOOR_HATCH_',
        'ROOM_WALL_CONDUIT_','ROOM_CONDUIT_','ROOM_BACK_RECESSED_',
        'ROOM_FLOOR_AISLE_','ROOM_ENTRY_AMBER_')
for o in bpy.data.objects:
    if o.name.startswith(remove):o.hide_render=True;o.hide_viewport=True;o['RETIRED_DESIGN']=True
for n in ['LIGHT_SET_AUX_WORKTOP','LIGHT_SET_MACHINE']:bpy.data.objects[n].data.energy=0
dark=material('MAT_ART_CHARCOAL',(.017,.011,.009),.17,.68)
copper=material('MAT_ART_OXIDIZED_COPPER',(.21,.064,.018),.73,.39)
orange=bpy.data.materials['MAT_SET_AMBER'];steel=bpy.data.materials['MAT_SET_BRUSHED_TITANIUM']
for n in ['ROOM_WALL_POS_X','ROOM_WALL_POS_Y']:bpy.data.objects[n].data.materials[0]=dark
veil=material('MAT_ART_TRANSLUCENT_VEIL',(.13,.047,.011),.05,.70)
nt=veil.node_tree;p=nt.nodes['Principled BSDF'];p.inputs['Sheen Weight'].default_value=.25
trans=nt.nodes.get('Transparent BSDF') or nt.nodes.new('ShaderNodeBsdfTransparent');trans.inputs[0].default_value=(.70,.45,.27,1)
mix=nt.nodes.get('Mix Shader') or nt.nodes.new('ShaderNodeMixShader');mix.inputs[0].default_value=.45;nt.links.new(trans.outputs[0],mix.inputs[1]);nt.links.new(p.outputs[0],mix.inputs[2]);nt.links.new(mix.outputs[0],nt.nodes['Material Output'].inputs['Surface'])

# One sinuous translucent veil bends the rear-left corner into a small light chamber.
vs=[];fs=[];N=56;K=30
for j in range(K+1):
    t=j/K;z=.075+t*2.61
    for i in range(N+1):
        u=i/N
        x=-1.43+.58*u+.013*math.sin(t*math.pi)*math.sin(u*5)
        y=1.385-.44*math.sin(u*math.pi/2)+.022*math.sin(u*math.pi*8)+.022*math.sin(t*math.pi)
        vs.append((x,y,z+.04*math.sin(u*math.pi)*t))
for j in range(K):
    for i in range(N):q=j*(N+1)+i;fs.append((q,q+1,q+N+2,q+N+1))
o=mesh('ART_SIGNAL_VEIL',vs,fs,veil,.0008);o['PURPOSE']='A translucent light surface reveals silhouette and depth at the edge of the audience space.'
line('ART_VEIL_TOP_EDGE',[vs[K*(N+1)+i] for i in range(0,N+1,4)],.006,copper)
line('ART_VEIL_WEIGHTED_HEM',[vs[i] for i in range(0,N+1,4)],.006,copper)
for i in [5,50]:
    pt=vs[K*(N+1)+i];line(f'ART_VEIL_SUSPENSION_{i}',[pt,(pt[0],pt[1],2.965)],.0025,steel)

# Curved ribs are a continuous spatial rhythm and receive shadows from the raised arms.
for j in range(11):
    y=-1.25+j*.242;vs=[];fs=[];height=2.42+.18*math.sin(j*.47)
    for k in range(45):
        t=k/44;z=.05+t*height;x=1.472-.22*math.sin(math.pi*t)**1.3
        for dy in [-.022,.022]:vs.append((x,y+dy+.07*math.sin(t*math.pi*1.4+j*.08),z))
    for k in range(44):q=k*2;fs.append((q,q+1,q+3,q+2))
    o=mesh(f'ART_ECHO_RIB_{j:02}',vs,fs,copper if j in [2,6,9] else dark,.012);o['PURPOSE']='Bowed metal fins shape the side boundary and cast repeated shadows.'

# Rear projection is an open circular trace rather than a bank of fake interfaces.
for j,(start,end) in enumerate([(-167,-58),(-43,66),(82,174)]):
    vs=[];fs=[]
    for k in range(61):
        a=math.radians(start+(end-start)*k/60)
        for r in [.661,.682]:vs.append((-.08+r*math.cos(a),1.467,1.985+r*math.sin(a)))
    for k in range(60):q=k*2;fs.append((q,q+1,q+3,q+2))
    o=mesh(f'ART_RESPONSE_TRACE_{j}',vs,fs,orange,.002)
    o['PURPOSE']='One illuminated arc per audience member; strength follows its right-shoulder movement in the visualization.'
    # Each sector has an independent material driven by the corresponding robot.
    m=orange.copy();m.name=f'MAT_RESPONSE_SECTOR_{j}';o.data.materials[0]=m
    emission=m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'];drv=emission.driver_add('default_value').driver
    v=drv.variables.new();v.name='angle';v.type='SINGLE_PROP';v.targets[0].id=bpy.data.objects[['ROBOT_PRIMARY_A01__RIG_ROOT','ROBOT_PRIMARY_A02__RIG_ROOT','ROBOT_PRIMARY_B01__RIG_ROOT'][j]];v.targets[0].data_path='pose.bones["SHOULDER_RAISE_R"].rotation_euler[0]'
    drv.expression='.45 + 2.0 * max(0,min(1,(angle+1.3962634)/2.7925268))'
    ring=bpy.data.objects[f'SET_RING_PRACTICAL_{j}'];ring.data.materials[0]=m

# A grazing amber source makes the veil luminous while retaining the approved palette.
d=bpy.data.lights.new('LIGHT_ART_VEIL_DATA','AREA');d.energy=19;d.color=(1,.20,.018);d.shape='RECTANGLE';d.size=.30;d.size_y=1.55
o=bpy.data.objects.new('LIGHT_ART_VEIL',d);C.objects.link(o);o.location=(-1.40,1.465,1.46);o.rotation_euler=(Vector((-.88,.50,1.25))-o.location).to_track_quat('-Z','Y').to_euler()
for o in bpy.data.objects:
    if o.name.startswith(('ROOM_PLANT','ROOM_LEAF_')):o.hide_render=True;o.hide_viewport=True
# The console, stop, microphone, cables and three robotic bodies retain actual roles.
C['DESIGN_INTENT']='Three separated kinetic figures, one operator console, a response halo, a translucent veil and shadow ribs. Orange light is the principal spatial material.'
C['LIGHT_CONTROL_NOTE']='Animated art-light response is a Blender visualization. Physical lighting requires a separate venue lighting controller; the servo PCB does not power the lights.'
for s in bpy.data.scenes:
    s['SOURCE_SHA256']=hashlib.sha256((ROOT/'robotic_audience_blender_design_brief.md').read_bytes()).hexdigest();s.use_fake_user=True
brief=bpy.data.texts['READ_ME_DESIGN'];brief.clear();brief.write((ROOT/'robotic_audience_blender_design_brief.md').read_text())
bpy.context.window.scene=bpy.data.scenes['SCENE_CINEMATIC'];bpy.context.scene.frame_set(125)
result={'scene':'SCENE_CINEMATIC','art_objects':len(C.objects),'robot_centre_spacing_m':[1.342,1.35,1.342],'palette':'dark orange / charcoal','side_boxes_removed':True}
