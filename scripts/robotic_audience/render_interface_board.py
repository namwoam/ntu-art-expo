"""Blender render from the exact PCB placement/track coordinates, not a generated photo."""
import bpy,math,json
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'robotic_audience';D=json.loads((OUT/'circuit/interface_board_layout.json').read_text())
sc=bpy.data.scenes.new('SCENE_CIRCUIT_BOARD_REFERENCE');bpy.context.window.scene=sc
sc.unit_settings.system='METRIC';sc.unit_settings.scale_length=1
c=bpy.data.collections.new('COLL_CIRCUIT_BOARD_REFERENCE');sc.collection.children.link(c)
def mat(name,color,rough=.5,metal=0):
    m=bpy.data.materials.new(name);m.use_nodes=True;m.diffuse_color=(*color,1);p=m.node_tree.nodes['Principled BSDF'];p.inputs['Base Color'].default_value=(*color,1);p.inputs['Roughness'].default_value=rough;p.inputs['Metallic'].default_value=metal;return m
green=mat('MAT_PCB_SOLDER_MASK',(.012,.105,.072),.35);edge=mat('MAT_PCB_FR4_EDGE',(.17,.19,.089),.8)
gold=mat('MAT_PCB_ENIG_GOLD',(.55,.32,.075),.3,.78);black=mat('MAT_PCB_CONNECTOR_POLYMER',(.012,.016,.018),.46)
silver=mat('MAT_PCB_TINNED_LEADS',(.5,.56,.57),.25,.86);white=mat('MAT_PCB_SILK_WHITE',(.80,.86,.80),.8)
blue=mat('MAT_PCB_RESISTOR_BODY',(.028,.19,.29),.54);brown=mat('MAT_PCB_RESISTOR_BAND_BROWN',(.12,.047,.022),.7);red=mat('MAT_PCB_RESISTOR_BAND_RED',(.45,.025,.018),.7)
ground=mat('MAT_PCB_STUDIO_BASE',(.035,.047,.059),.84)
def coord(x,y,z=0):return ((x-50)/1000,(33-y)/1000,z/1000)
def finish(o,name,m):
    o.name=name;o.data.name=name+'_DATA'
    for oc in list(o.users_collection):oc.objects.unlink(o)
    c.objects.link(o);o.data.materials.append(m);return o
def box(name,x,y,z,dx,dy,dz,m,bevel=.12):
    bpy.ops.mesh.primitive_cube_add(size=1,location=coord(x,y,z));o=bpy.context.object;o.scale=(dx/1000,dy/1000,dz/1000);bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);finish(o,name,m)
    if bevel:b=o.modifiers.new('EDGE_ROUND','BEVEL');b.width=bevel/1000;b.segments=3
    return o
def cyl(name,x,y,z,r,h,m):
    bpy.ops.mesh.primitive_cylinder_add(vertices=32,radius=r/1000,depth=h/1000,location=coord(x,y,z));o=bpy.context.object;finish(o,name,m)
    for p in o.data.polygons:p.use_smooth=True
    return o
def trace(name,a,b,z,r,m):
    av,bv=Vector(coord(*a,z)),Vector(coord(*b,z));v=bv-av
    bpy.ops.mesh.primitive_cylinder_add(vertices=10,radius=r/1000,depth=v.length,location=(av+bv)/2);o=bpy.context.object;o.rotation_euler=v.to_track_quat('Z','Y').to_euler();return finish(o,name,m)
def text(name,body,x,y,z,size,m):
    d=bpy.data.curves.new(name+'_DATA','FONT');d.body=body;d.size=size/1000;d.align_x='CENTER';d.align_y='CENTER';d.extrude=.000001
    o=bpy.data.objects.new(name,d);c.objects.link(o);o.location=coord(x,y,z);d.materials.append(m);return o
box('PCB_FR4_CORE',50,33,0,100,66,1.6,edge,.3)
box('PCB_TOP_SOLDER_MASK',50,33,.81,99.8,65.8,.035,green,.3)
box('PCB_BOTTOM_SOLDER_MASK',50,33,-.81,99.8,65.8,.035,green,.3)
for i,s in enumerate(D['segments']):
    # Protected traces show subtly through solder mask; exposed metal only at pads.
    trace('PCB_TRACE_'+str(i),s['start'],s['end'],.848 if s['layer']=='F.Cu' else -.848,s['width_mm']/2,green)
for comp in D['components']:
    ref=comp['ref'];x,y=comp['x'],comp['y'];kind=comp['kind']
    if kind=='Mounting_Hole':
        cyl('PCB_'+ref+'_MOUNT_RING',x,y,.87,2.8,.1,silver);cyl('PCB_'+ref+'_DRILL',x,y,.94,1.6,.15,black)
        cyl('PCB_'+ref+'_STANDOFF',x,y,-4.8,2.6,8,silver);continue
    for p in comp['pads']:
        cyl('PCB_'+ref+'_PAD_'+p['pin'],p['x'],p['y'],.875,p['diameter_mm']/2,.07,gold)
        cyl('PCB_'+ref+'_DRILL_'+p['pin'],p['x'],p['y'],.92,p['drill_mm']/2,.05,black)
    if kind.startswith('Header'):
        bx,by,bw,bh=comp['body'];box('PCB_'+ref+'_HOUSING',x+bx,y+by,2.12,bw,bh,2.54,black)
        for p in comp['pads']:box('PCB_'+ref+'_PIN_'+p['pin'],p['x'],p['y'],5,.64,.64,7.2,gold,.05)
        text('PCB_LABEL_'+ref,ref,x+bx,y-4,.9,1.05,white)
    elif kind.startswith('Resistor'):
        trace('PCB_'+ref+'_LEAD', [x,y],[x,y+7.62],1.45,.3,silver)
        body=trace('PCB_'+ref+'_BODY',[x,y+1.4],[x,y+6.2],2.1,1.15,blue)
        for j,m in enumerate([brown,black,red,gold]):trace('PCB_'+ref+'_BAND_'+str(j),[x,y+2+j*.9],[x,y+2.25+j*.9],2.1,1.17,m)
        text('PCB_LABEL_'+ref,ref,x-2.3,y+3.8,.91,.95,white)
    else:
        if ref=='CLOG2':
            cyl('PCB_'+ref+'_CAN',x+1.27,y,4.2,2.5,6.6,black);cyl('PCB_'+ref+'_VENT',x+1.27,y,7.51,2.3,.07,silver)
            text('PCB_'+ref+'_POLARITY','-',x+3.1,y,7.57,.8,white)
        else:box('PCB_'+ref+'_CERAMIC',x+1.27,y,2.8,4.2,1.8,3.6,brown,.3)
        text('PCB_LABEL_'+ref,ref,x+1.27,y+3,.91,.75,white)
for i,t in enumerate(D['silkscreen']):text('PCB_SILK_'+str(i),t['text'],t['x'],t['y'],.90,t['size_mm'],white)
box('PCB_STUDIO_SURFACE',50,33,-9.7,180,145,1,ground,.1)
world=bpy.data.worlds.new('WORLD_PCB_STUDIO');world.use_nodes=True;world.node_tree.nodes['Background'].inputs[0].default_value=(.17,.21,.26,1);world.node_tree.nodes['Background'].inputs[1].default_value=.35;sc.world=world
def lamp(name,loc,energy,size):
    d=bpy.data.lights.new(name+'_DATA','AREA');d.energy=energy;d.shape='DISK';d.size=size;o=bpy.data.objects.new(name,d);c.objects.link(o);o.location=loc;o.rotation_euler=(-o.location).to_track_quat('-Z','Y').to_euler()
lamp('PCB_STUDIO_KEY',(.04,.08,.16),8,.14);lamp('PCB_STUDIO_FILL',(-.09,-.02,.10),4,.10)
def camera(name,loc,target,ortho=None):
    d=bpy.data.cameras.new(name+'_DATA');d.lens=55;d.clip_start=.001;d.clip_end=10
    if ortho:d.type='ORTHO';d.ortho_scale=ortho
    o=bpy.data.objects.new(name,d);c.objects.link(o);o.location=loc;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler();return o
cam=camera('CAM_CIRCUIT_BOARD_3D',(.12,-.145,.15),(0,0,.002))
top=camera('CAM_CIRCUIT_BOARD_TOP',(0,0,.20),(0,0,0),.118)
sc.camera=cam;sc.render.engine='CYCLES';sc.cycles.samples=48;sc.cycles.use_denoising=True
sc.render.resolution_x=1800;sc.render.resolution_y=1250;sc.render.resolution_percentage=100;sc.render.image_settings.file_format='PNG';sc.view_settings.view_transform='AgX'
sc['PURPOSE']=D['purpose'];sc['SOURCE_LAYOUT']='circuit/interface_board_layout.json'
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'circuit'/'interface_board_reference.blend'))
result={'scene':sc.name,'native_pcb':str(OUT/'circuit'/'interface_board.kicad_pcb'),'render_scene_saved':True}
