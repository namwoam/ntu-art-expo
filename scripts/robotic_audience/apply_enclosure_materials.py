"""Transparent L enclosure and white external panels; no concrete finish."""
import bpy,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
ENV=bpy.data.collections['COLL_ENVIRONMENT']
C=bpy.data.collections.get('COLL_ENCLOSURE_MATERIALS')
if not C:C=bpy.data.collections.new('COLL_ENCLOSURE_MATERIALS');ENV.children.link(C)
for o in list(C.objects):bpy.data.objects.remove(o,do_unlink=True)
def mat(n,col,rough,metal=0):
    m=bpy.data.materials.get(n) or bpy.data.materials.new(n);m.use_nodes=True;p=m.node_tree.nodes['Principled BSDF'];p.inputs['Base Color'].default_value=(*col,1);p.inputs['Roughness'].default_value=rough;p.inputs['Metallic'].default_value=metal;return m
clear=mat('MAT_CLEAR_POLYCARBONATE',(.96,.97,.96),.025)
p=clear.node_tree.nodes['Principled BSDF'];p.inputs['Transmission Weight'].default_value=1;p.inputs['IOR'].default_value=1.49
white=mat('MAT_WHITE_EXTERIOR_PANEL',(.78,.78,.755),.49)
inner=bpy.data.materials['MAT_ART_CHARCOAL']
def panel(n,loc,dims,materials):
    o=bpy.data.objects.get(n)
    if not o:
        d=bpy.data.meshes.new(n+'_DATA');o=bpy.data.objects.new(n,d);C.objects.link(o)
    x,y,z=[v/2 for v in dims]
    vs=[(a*x,b*y,c*z) for a,b,c in [(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)]]
    o.data.clear_geometry();o.data.from_pydata(vs,[],[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]);o.data.update();o.location=loc;o.rotation_euler=(0,0,0);o.scale=(1,1,1)
    o.data.materials.clear()
    for m in materials:o.data.materials.append(m)
    for mod in o.modifiers:
        if mod.type=='BEVEL':mod.width=min(.002,min(dims)/4)
    return o
left=panel('ROOM_WALL_NEG_X',(-1.503,.75,1.5),(.006,1.5,3.0),[clear])
for c in list(left.users_collection):c.objects.unlink(left)
ENV.objects.link(left)
back=panel('ROOM_WALL_POS_Y',(.75,1.525,1.5),(1.5,.05,3.0),[white,inner])
back.data.polygons[2].material_index=1 # inward -Y
panel('ENCLOSURE_CLEAR_REAR_RETURN',(-.75,1.503,1.5),(1.5,.006,3.0),[clear])
front=panel('ENCLOSURE_OPAQUE_LEFT_FRONT',(-1.525,-.75,1.5),(.05,1.5,3.0),[white,inner]);front.data.polygons[3].material_index=1
for c in list(front.users_collection):c.objects.unlink(front)
bpy.data.collections['COLL_CUTAWAY_REMOVABLE_SHELL'].objects.link(front)
right=bpy.data.objects['ROOM_WALL_POS_X'];right.data.materials.clear();right.data.materials.append(white);right.data.materials.append(inner)
for p in right.data.polygons:p.material_index=1 if p.normal.x<-.5 else 0
ceiling=bpy.data.objects['ROOM_CEILING'];ceiling.data.materials.clear();ceiling.data.materials.append(white);ceiling.data.materials.append(inner)
for p in ceiling.data.polygons:p.material_index=1 if p.normal.z<-.5 else 0
# Narrow perimeter posts express panel construction rather than a thick glass block.
for j,y in enumerate([0,1.49]):panel(f'ENCLOSURE_CLEAR_POST_{j}',(-1.513,y,1.5),(.026,.026,3.0),[white])
for j,z in enumerate([.016,2.984]):
    panel(f'ENCLOSURE_CLEAR_RAIL_{j}',(-1.513,.75,z),(.026,1.5,.032),[white])
    panel(f'ENCLOSURE_RETURN_RAIL_{j}',(-.75,1.506,z),(1.5,.026,.032),[white])
panel('ENCLOSURE_RETURN_END_POST',(0,1.506,1.5),(.026,.026,3.0),[white])
for o in bpy.data.objects:
    if o.name.startswith(('ROOM_LEFT_','SET_FLOOR_ARC_','ART_RESPONSE_TRACE_',
                          'ROOM_TEAL_','ART_SIGNAL_VEIL','ART_VEIL_',
                          'ROOM_CURTAIN','ENTRY_CURTAIN_')):
        o.hide_render=True;o.hide_viewport=True
        o['RETIRED_DESIGN']=True
for n in ['LIGHT_ROOM_TEAL','LIGHT_ART_VEIL','LIGHT_CURTAIN_WARM','LIGHT_PROJECTION']:
    o=bpy.data.objects.get(n)
    if o:
        o.hide_render=True;o.hide_viewport=True;o.data.energy=0
# Presentation fill should illuminate the figures without appearing as floating
# rectangular luminaires in the newly exposed transparent panels.
for n in ['LIGHT_FRONT_WHITE','LIGHT_CUTAWAY_SOFTBOX','LIGHT_ENTRY_FILL']:
    bpy.data.objects[n].data.specular_factor=0
for o in bpy.data.objects:
    if o.type=='LIGHT' and o.data.type=='AREA':
        o.visible_transmission=False
        o.data.transmission_factor=0
bpy.data.collections['COLL_ABSTRACT_INSTALLATION']['DESIGN_INTENT']='Three separated kinetic figures, one operator console, a suspended response light and shadow ribs. The transparent L remains clear of curtains and side light bars.'
for n,z in [('CENTRAL_CONTROL_ENCLOSURE',.23),('EXTERNAL_6V_SUPPLY',.46)]:
    o=bpy.data.objects[n];o.location=(-.17,1.045,z);o.hide_render=True;o.hide_viewport=True;o['MOUNTING']='Inside podium service cavity; verify purchased enclosure fit.'
for o in bpy.data.objects:
    if o.name.endswith('_FLOOR_BRANCH') and o.type=='CURVE':
        sp=o.data.splines[0]
        if sp.type=='POLY' and len(sp.points)>=5:sp.points[-1].co=(.98,1.05,.009,1)
o=panel('ENCLOSURE_PODIUM_CABLE_COVER',(.405,1.05,.010),(1.18,.035,.020),[inner]);o['PURPOSE']='Low covered cable route from the existing right-side trunk to the podium service cavity.'
clear['PROPOSED_MATERIAL']='6 mm clear polycarbonate infill with perimeter framing; final sheet support and fixing details by fabricator.'
white['PROPOSED_MATERIAL']='Smooth white painted sheet panels on exterior faces; no concrete cladding or concrete texture.'
C['L_SHAPE']='Left rear half 1.5 m + rear left half 1.5 m; 50 percent of each 3 m wall.'
for sc in bpy.data.scenes:sc['SOURCE_SHA256']=hashlib.sha256((ROOT/'robotic_audience_blender_design_brief.md').read_bytes()).hexdigest();sc.use_fake_user=True
brief=bpy.data.texts['READ_ME_DESIGN'];brief.clear();brief.write((ROOT/'robotic_audience_blender_design_brief.md').read_text())
result={'transparent_L_m':[1.5,1.5],'exterior':'smooth white panels','concrete_removed':True,'floor_and_background_rings_removed':True,'floor_box_relocated':True,'glass_side_bar_light_removed':True,'curtains_removed':True}
