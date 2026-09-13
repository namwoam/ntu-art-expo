"""Cinematic view of the same three-robot installation; no image backdrop."""
import bpy,math
from mathutils import Vector
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
base=bpy.data.scenes['SCENE_INSTALLATION_3']
if not base.get('CINEMATIC_DIRECTION'):
    # Relocate the broadcast trolley beyond every arm sweep, retain a clear aisle.
    for o in bpy.data.objects:
        if o.name.startswith(('ROOM_TROLLEY_','ROOM_CRT_','ROOM_ARCHIVE_','ROOM_AMP_')):o.location+=Vector((1.36,.24,0))
        if o.name.startswith(('ROOM_PLANT','ROOM_LEAF_')):o.location+=Vector((-.02,-.41,0))
        if o.name.startswith('ROOM_CLOCK_'):
            # Move the largest clock away from the practical light housing.
            part=o.name.split('_');j=int(part[3])
            shifts=[(.29,.05),(.12,-.09),(.18,-.02)]
            o.location.y+=shifts[j][0];o.location.z+=shifts[j][1]
    for n,power in [('LIGHT_CEILING_L',40),('LIGHT_CEILING_R',22),('LIGHT_ENTRY_FILL',8),('LIGHT_CUTAWAY_SOFTBOX',100)]:bpy.data.objects[n].data.energy=power
    # Key light animation retains its exact 35 percent shout boost.
    for name,factor in [('LIGHT_FRONT_WHITE',.55),('LIGHT_REAR_WARNING_RED',.32)]:
        action=bpy.data.objects[name].data.animation_data.action
        for layer in action.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    for fc in bag.fcurves:
                        for k in fc.keyframe_points:k.co.y*=factor
    p=bpy.data.materials['MAT_PROJECTION_COOL'].node_tree.nodes['Principled BSDF']
    p.inputs['Base Color'].default_value=(.018,.050,.047,1);p.inputs['Emission Color'].default_value=(.040,.16,.14,1);p.inputs['Emission Strength'].default_value=.85
    bpy.data.worlds['WORLD_GALLERY'].node_tree.nodes['Background'].inputs['Strength'].default_value=.065
    base['CINEMATIC_DIRECTION']=True
def area(name,loc,target,power,color,size):
    d=bpy.data.lights.new(name+'_DATA','AREA');d.energy=power;d.color=color;d.shape='RECTANGLE';d.size=size;d.size_y=size*.7
    o=bpy.data.objects.new(name,d);bpy.data.collections['COLL_LIGHTS'].objects.link(o);o.location=loc;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler();return o
area('LIGHT_CRT_BOUNCE',(.87,.985,.99),(.62,.46,1.38),3,(.20,.62,.45),.27)
camd=bpy.data.cameras.new('CAM_CINEMATIC_35MM_DATA');camd.lens=35;camd.sensor_width=36;camd.clip_start=.03
cam=bpy.data.objects.new('CAM_CINEMATIC_35MM',camd);bpy.data.collections['COLL_CAMERAS'].objects.link(cam)
cam.location=(-1.02,-3.35,1.47);target=Vector((.12,.49,1.27));cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
focus=bpy.data.objects.new('CINEMATIC_FOCUS',None);bpy.data.collections['COLL_CAMERAS'].objects.link(focus);focus.location=(.14,.34,1.31)
camd.dof.use_dof=True;camd.dof.focus_object=focus;camd.dof.aperture_fstop=4;camd.dof.aperture_blades=7
base.camera=cam
cine=base.copy();cine.name='SCENE_CINEMATIC';cine.use_fake_user=True;cine.camera=cam
cine.render.resolution_x=2400;cine.render.resolution_y=1350;cine.render.resolution_percentage=100
cine.render.film_transparent=False;cine.render.image_settings.color_mode='RGB';cine.render.engine='CYCLES';cine.cycles.samples=128;cine.cycles.use_denoising=True
cine.cycles.volume_bounces=2;cine.view_settings.view_transform='AgX';cine.view_settings.look='AgX - Medium High Contrast';cine.view_settings.exposure=-.35
# Haze is a rendering layer, not a specification to use theatrical fog on site.
atm=bpy.data.collections.new('COLL_CINEMATIC_ATMOSPHERE');cine.collection.children.link(atm)
m=bpy.data.materials.new('MAT_CINEMATIC_AIR');m.use_nodes=True;nt=m.node_tree;nt.nodes.clear();out=nt.nodes.new('ShaderNodeOutputMaterial');scatter=nt.nodes.new('ShaderNodeVolumeScatter')
scatter.inputs['Color'].default_value=(.68,.77,.73,1);scatter.inputs['Density'].default_value=.012;scatter.inputs['Anisotropy'].default_value=.35;nt.links.new(scatter.outputs[0],out.inputs['Volume'])
verts=[(x,y,z) for x in [-1.49,1.49] for y in [-1.49,1.49] for z in [.01,2.99]]
faces=[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]
me=bpy.data.meshes.new('CINEMATIC_AIR_VOLUME_DATA');me.from_pydata(verts,[],faces);me.update();ob=bpy.data.objects.new('CINEMATIC_AIR_VOLUME',me);atm.objects.link(ob);me.materials.append(m);ob['RENDER_ONLY']=True
ld=bpy.data.lights.new('LIGHT_PROJECTOR_BEAM_DATA','SPOT');ld.energy=38;ld.color=(.47,.77,.71);ld.spot_size=math.radians(39);ld.spot_blend=.18;ld.shadow_soft_size=.025
o=bpy.data.objects.new('LIGHT_PROJECTOR_BEAM',ld);atm.objects.link(o);o.location=(0,-.94,2.78);o.rotation_euler=(Vector((0,1.46,2.08))-o.location).to_track_quat('-Z','Y').to_euler()
cine.frame_set(125);cine['PRIMARY_DESIGN']=True;cine['VISUAL_DIRECTION']='Movie-set staging: 35 mm eye-level camera, practical-light motivation, asymmetric key/fill, subdued projection, soft volumetric beam.'
for sc in [base,cine]:sc['SOURCE_SHA256']=__import__('hashlib').sha256((ROOT/'robotic_audience_blender_design_brief.md').read_bytes()).hexdigest()
bpy.context.window.scene=cine
result={'scene':cine.name,'camera':cam.name,'robots':3,'resolution':[2400,1350],'renderer':'Cycles'}
