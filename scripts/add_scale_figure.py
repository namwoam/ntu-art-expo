"""Add an original 1.70 m architectural scale person without altering the installation.

Standalone Blender/MCP script; also called by the scene builder. All dimensions are m.
"""
import bpy
import math
from pathlib import Path
from mathutils import Vector

ROOT=Path(__file__).resolve().parents[1]
S=bpy.context.scene
if not S.name.startswith('AFTERIMAGE'):
    raise RuntimeError('Open the AFTERIMAGE exhibition before adding its scale figure.')
NAME='14 | Human scale · 170 cm visitor'
c=bpy.data.collections.get(NAME)
if c:
    for o in list(c.objects):bpy.data.objects.remove(o,do_unlink=True)
else:
    c=bpy.data.collections.new(NAME);S.collection.children.link(c)

def material(name,color,rough=.6,cloth=False):
    m=bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.diffuse_color=(*color,1);m.use_nodes=True
    p=m.node_tree.nodes.get('Principled BSDF')
    p.inputs['Base Color'].default_value=(*color,1);p.inputs['Roughness'].default_value=rough
    if cloth and not m.node_tree.nodes.get('Fine woven texture'):
        t=m.node_tree.nodes.new('ShaderNodeTexNoise');t.name='Fine woven texture';t.inputs['Scale'].default_value=320
        b=m.node_tree.nodes.new('ShaderNodeBump');b.inputs['Strength'].default_value=.12;b.inputs['Distance'].default_value=.0003
        m.node_tree.links.new(t.outputs['Fac'],b.inputs['Height']);m.node_tree.links.new(b.outputs[0],p.inputs['Normal'])
        p.inputs['Sheen Weight'].default_value=.2
    return m

skin=material('VISITOR / warm neutral clay skin',(.40,.31,.24),.64)
shirt=material('VISITOR / stone cotton jersey',(.56,.55,.49),.78,True)
pants=material('VISITOR / slate twill trousers',(.11,.135,.137),.77,True)
shoe=material('VISITOR / charcoal casual shoes',(.028,.033,.032),.63)
sole=material('VISITOR / warm grey rubber soles',(.16,.17,.155),.82)
hair=material('VISITOR / sculpted dark hair',(.034,.032,.027),.78)
detail=material('VISITOR / recessed facial detail',(.15,.115,.082),.76)
eye=material('VISITOR / neutral eyes',(.36,.33,.28),.54)

root=bpy.data.objects.new('VISITOR | standing adult · exact height 1.700 m',None)
c.objects.link(root);root.empty_display_size=.10
root['Standing height m']=1.70
root['Purpose']='Architectural human scale reference'
root['Placement']='Left side of the cinema row, facing the display installation'
root['Appearance']='Original modeled adult with neutral clothing; no external human asset'
root['Visibility']='Toggle collection 14 to show/hide the entire figure'

def finish(o,name,mat,parent=root):
    for col in list(o.users_collection):col.objects.unlink(o)
    c.objects.link(o);o.name='Visitor / '+name
    if mat:o.data.materials.append(mat)
    o.parent=parent
    if o.type=='MESH':
        for p in o.data.polygons:p.use_smooth=True
    return o

def ellipsoid(name,loc,scale,mat):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=40,ring_count=24,location=loc)
    o=bpy.context.object;o.scale=scale
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    return finish(o,name,mat)

def mesh(name,verts,faces,mat,sub=1):
    me=bpy.data.meshes.new('Visitor / '+name);me.from_pydata(verts,[],faces);me.update()
    o=bpy.data.objects.new('Visitor / '+name,me);c.objects.link(o);o.parent=root;me.materials.append(mat)
    for p in me.polygons:p.use_smooth=True
    if sub:
        mod=o.modifiers.new('Soft anatomical surface','SUBSURF');mod.levels=sub;mod.render_levels=sub
    return o

def loft(name,rings,mat,segments=48,sub=1,ripple=0):
    # Each section is (centre_x, centre_y, z, half_width, half_depth).
    verts=[];faces=[]
    for k,(x,y,z,rx,ry) in enumerate(rings):
        for j in range(segments):
            a=j*math.tau/segments
            fold=ripple*(math.sin(a*7+k*.5)+.4*math.sin(a*13-k*.6))
            verts.append((x+(rx+fold)*math.cos(a),y+(ry+fold)*math.sin(a),z))
    faces.append(tuple(range(segments-1,-1,-1)))
    for k in range(len(rings)-1):
        for j in range(segments):
            a=k*segments+j;b=k*segments+(j+1)%segments;faces.append((a,b,b+segments,a+segments))
    faces.append(tuple((len(rings)-1)*segments+j for j in range(segments)))
    return mesh(name,verts,faces,mat,sub)

def tube(name,centres,radii,mat,sub=1):
    verts=[];faces=[];count=32
    for i,p in enumerate(centres):
        tangent=Vector(centres[min(i+1,len(centres)-1)])-Vector(centres[max(0,i-1)])
        tangent.normalize()
        u=tangent.cross(Vector((0,1,0))).normalized();v=tangent.cross(u).normalized()
        rx,ry=radii[i] if isinstance(radii[i],tuple) else (radii[i],radii[i])
        for j in range(count):
            a=j*math.tau/count
            verts.append(tuple(Vector(p)+u*(rx*math.cos(a))+v*(ry*math.sin(a))))
    faces.append(tuple(range(count-1,-1,-1)))
    for i in range(len(centres)-1):
        for j in range(count):
            a=i*count+j;b=i*count+(j+1)%count;faces.append((a,b,b+count,a+count))
    faces.append(tuple((len(centres)-1)*count+j for j in range(count)))
    return mesh(name,verts,faces,mat,sub)

def line(name,pts,r,mat):
    d=bpy.data.curves.new('Visitor / '+name,'CURVE');d.dimensions='3D';d.resolution_u=12;d.bevel_depth=r;d.bevel_resolution=3
    sp=d.splines.new('BEZIER');sp.bezier_points.add(len(pts)-1)
    for p,co in zip(sp.bezier_points,pts):p.co=co;p.handle_left_type='AUTO';p.handle_right_type='AUTO'
    o=bpy.data.objects.new('Visitor / '+name,d);c.objects.link(o);o.parent=root;d.materials.append(mat);return o

# Two shoes, with a small offset for a relaxed weight-bearing stance.
for side,x,dy in [('L',-.088,-.025),('R',.115,.065)]:
    loft(side+' / moulded shoe sole',[(x,dy+.045,.004,.065,.133),(x,dy+.045,.013,.068,.137),(x,dy+.045,.028,.066,.134),(x,dy+.044,.033,.060,.128)],sole,sub=1)
    loft(side+' / shoe upper',[(x,dy+.041,.024,.061,.127),(x,dy+.043,.049,.062,.122),(x,dy+.035,.078,.051,.101),(x,dy+.001,.102,.037,.053),(x,dy-.002,.108,.031,.033)],shoe,sub=2)
    for j in range(4):
        yy=dy+.026+j*.016
        line(side+' / shoelace',[(x-.020,yy,.090-j*.003),(x,yy+.008,.094-j*.003),(x+.020,yy,.090-j*.003)],.001,sole)
    line(side+' / heel seam',[(x,dy-.082,.034),(x,dy-.073,.065),(x,dy-.047,.093)],.0011,sole)

# Full trouser legs with believable knee, calf and ankle volumes.
loft('left trouser leg',[(-.088,-.025,.091,.039,.045),(-.088,-.025,.112,.046,.051),(-.092,-.018,.185,.050,.055),(-.099,-.003,.32,.057,.066),(-.101,.01,.49,.060,.063),(-.094,.006,.55,.065,.069),(-.085,-.012,.70,.075,.088),(-.077,-.018,.85,.083,.096),(-.073,-.013,.935,.080,.094)],pants,sub=2,ripple=.0009)
loft('right trouser leg',[(.115,.065,.094,.039,.045),(.115,.064,.116,.045,.051),(.115,.055,.19,.049,.055),(.116,.025,.33,.057,.067),(.115,-.005,.495,.061,.064),(.112,-.009,.55,.066,.071),(.105,-.014,.70,.078,.091),(.092,-.018,.85,.084,.096),(.086,-.014,.935,.079,.094)],pants,sub=2,ripple=.0009)
loft('tailored trouser pelvis',[(.005,-.018,.815,.105,.079),(.005,-.013,.855,.140,.092),(.005,-.015,.93,.151,.101),(.005,-.012,1.015,.145,.094),(.005,-.010,1.037,.139,.090)],pants,sub=2)
for side in [-1,1]:
    line('trouser side seam',[(side*.141,-.013,.97),(side*.163,-.015,.80),(side*.162,.008,.60),(side*.16,.023,.44),(side*.15,.037,.26)],.0008,sole)
    line('rear welt pocket',[(side*.04,-.108,.976),(side*.105,-.11,.976)],.0012,shoe)

# Cotton T-shirt with a gentle shoulder slope and short sleeves.
loft('cotton shirt body',[(.005,-.010,1.006,.145,.095),(.005,-.008,1.025,.150,.098),(.003,-.005,1.075,.145,.095),(0,0,1.16,.151,.102),(-.004,.002,1.265,.170,.113),(-.006,.0,1.342,.189,.111),(-.006,-.005,1.393,.191,.095),(-.006,-.004,1.421,.130,.075),(-.006,-.002,1.440,.059,.054)],shirt,sub=2,ripple=.0015)
for side in [-1,1]:
    shoulder=(side*.170-.006,0,1.382)
    elbow=(side*.231,.003 if side<0 else .017,1.155)
    tube(('left' if side<0 else 'right')+' short sleeve',[shoulder,(side*.193-.006,0,1.35),(side*.216-.006,.004,1.292),(side*.224-.006,.006,1.26)],[(.071,.083),(.072,.079),(.060,.067),(.055,.061)],shirt,sub=2)
    # Bare arm tapered from upper arm to wrist, relaxed close to the body.
    wrist=(side*.255, .026 if side<0 else .071,.965)
    tube(('left' if side<0 else 'right')+' bare arm',[(side*.218-.006,.006,1.282),(side*.225,.006,1.24),elbow,(side*.245,.019 if side<0 else .045,1.08),wrist],[(.046,.051),(.043,.048),(.038,.041),(.036,.043),(.026,.030)],skin,sub=2)
    # A small cuff seam makes the sleeve construction visible at close range.
    ring=[]
    for j in range(49):
        a=j*math.tau/48
        ring.append((side*.224-.006+.053*math.cos(a),.006+.060*math.sin(a),1.268))
    line('short sleeve cuff',ring,.0012,shirt)
    hx,hy,hz=wrist
    palm=ellipsoid('relaxed palm',(hx+side*.002,hy+.004,hz-.043),(.025,.030,.053),skin)
    # Four distinct fingers with a natural curl, and an opposable thumb.
    for j in range(4):
        fy=hy-.021+j*.014
        length=[.052,.065,.062,.048][j]
        fx=hx+side*(.004+j*.001)
        tube('relaxed finger',[(fx,fy,hz-.070),(fx+side*.003,fy+.001,hz-.095),(fx+side*.002,fy+.013,hz-.07-length),(fx,fy+.021,hz-.067-length)], [.0073,.007,.006,.0038],skin,sub=2)
    tube('opposable thumb',[(hx-side*.017,hy+.016,hz-.018),(hx-side*.036,hy+.030,hz-.045),(hx-side*.034,hy+.044,hz-.068)],[.012,.010,.005],skin,sub=2)

# Neck, collar, anatomically tapered head, ears and discreet facial landmarks.
loft('neck',[(-.006,-.002,1.414,.047,.048),(-.006,-.002,1.448,.046,.047),(-.006,-.001,1.482,.044,.046),(-.006,.002,1.507,.050,.052)],skin,sub=2)
collar=[]
for j in range(65):
    a=j*math.tau/64;collar.append((-.006+.058*math.cos(a),.001+.054*math.sin(a),1.432-.013*max(0,math.sin(a))))
line('ribbed crew-neck collar',collar,.006,shirt)
loft('head and jaw',[(-.006,.023,1.485,.030,.032),(-.006,.017,1.495,.044,.042),(-.006,.007,1.521,.061,.057),(-.006,-.001,1.560,.072,.071),(-.006,-.003,1.601,.077,.077),(-.006,-.007,1.641,.077,.078),(-.006,-.010,1.675,.067,.068),(-.006,-.011,1.698,.044,.046),(-.006,-.01,1.707,.012,.014)],skin,sub=2)
for side in [-1,1]:
    ellipsoid('ear',(side*.075-.006,-.001,1.577),(.012,.021,.029),skin)
    line('ear relief',[(side*.083-.006,.008,1.592),(side*.086-.006,.013,1.575),(side*.082-.006,.008,1.560)],.002,detail)
    ellipsoid('eye socket',(side*.029-.006,.068,1.597),(.020,.007,.007),detail)
    ellipsoid('neutral eye',(side*.029-.006,.073,1.598),(.013,.003,.004),eye)
    ellipsoid('pupil',(side*.029-.006,.076,1.598),(.0025,.001,.003),hair)
    line('eyebrow',[(side*.013-.006,.073,1.614),(side*.030-.006,.076,1.618),(side*.047-.006,.067,1.614)],.0027,hair)
loft('nose bridge',[(-.006,.071,1.552,.012,.010),(-.006,.088,1.558,.014,.016),(-.006,.090,1.567,.012,.016),(-.006,.081,1.585,.009,.012),(-.006,.073,1.610,.007,.008)],skin,sub=2)
line('mouth',[(-.028,.067,1.534),(-.014,.074,1.532),(-.006,.075,1.533),(.003,.074,1.532),(.017,.067,1.534)],.0015,detail)

# Scalp shell follows the head and descends farther at the nape than the fringe.
verts=[];faces=[];N=64
for k in range(13):
    t=k/12
    for j in range(N):
        a=j*math.tau/N
        boundary=1.60+.034*max(0,math.sin(a))-.053*max(0,-math.sin(a))
        phi=(1-t)*math.acos(max(-1,min(1,(boundary-1.608)/.105)))
        verts.append((-.006+.079*math.sin(phi)*math.cos(a),-.008+.081*math.sin(phi)*math.sin(a),1.608+.105*math.cos(phi)))
for k in range(12):
    for j in range(N):
        a=k*N+j;b=k*N+(j+1)%N;faces.append((a,b,b+N,a+N))
mesh('sculpted short hair',verts,faces,hair,sub=1)
for j in range(10):
    x=-.059+j*.012
    z=1.613+.10*math.sqrt(max(.04,1-((x+.006)/.083)**2))
    line('subtle swept hair strand',[(x,.007,z),(x+.007,-.025,z-.005),(x+.011,-.053,z-.026)],.0015,hair)

# Normalize evaluated geometry to exactly 1.700 m above the floor.
bpy.context.view_layer.update()
deps=bpy.context.evaluated_depsgraph_get()
points=[o.evaluated_get(deps).matrix_world @ Vector(v) for o in c.objects if o.type in {'MESH','CURVE'} for v in o.evaluated_get(deps).bound_box]
z0=min(p.z for p in points);z1=max(p.z for p in points)
factor=1.7/(z1-z0)
root.scale=(factor,)*3
root.location=(-1.015,-.265,-z0*factor)
root.rotation_euler.z=math.radians(-8)
bpy.context.view_layer.update()
S['Human scale']='One 1.700 m standing visitor beside the cinema seats, collection 14'
note=bpy.data.texts.get('READ ME · AFTERIMAGE')
if note and 'HUMAN SCALE REFERENCE' not in note.as_string():
    note.write('\nHUMAN SCALE REFERENCE\nCollection 14 contains one original modeled adult, exactly 1.700 m standing height. The visitor stands to the left of the cinema row facing the screens. Toggle the collection to hide the person, or move its VISITOR parent Empty to change position.\n')
source=bpy.data.texts.get('SOURCE / add_scale_figure.py') or bpy.data.texts.new('SOURCE / add_scale_figure.py')
source.clear();source.write((ROOT/'scripts/add_scale_figure.py').read_text())
bpy.ops.object.select_all(action='DESELECT')
result={'human_height_m':1.7,'collection':c.name,'objects_added':len(c.objects),'parent':root.name}
print('HUMAN_SCALE_ADDED',result,flush=True)
