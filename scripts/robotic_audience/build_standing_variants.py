"""Two shared standing kits in the primary four-person composition."""
import bpy
from mathutils import Vector
data_cache={};base_kit=[]
def robe_z(z):return -.25+(z-.245)*1.12/.625 if z<.87 else z
def wire_z(z):return .18+(z-.32)*1.24/.67
def changed_data(ob,fn,tag):
    key=(ob.data,tag)
    if key in data_cache:ob.data=data_cache[key];return
    d=ob.data.copy();d.name='STANDING_'+ob.data.name;data_cache[key]=d;ob.data=d
    if ob.type=='MESH':
        for v in d.vertices:v.co.z=fn(v.co.z)
        d.update()
    elif ob.type=='CURVE':
        for s in d.splines:
            for p in s.bezier_points:
                for v in [p.co,p.handle_left,p.handle_right]:v.z=fn(v.z)
            for p in s.points:p.co.z=fn(p.co.z)
for rootname in ['ROBOT_ACCESS_A01','ROBOT_ACCESS_B02','ROBOT_PRIMARY_A01']:
    root=bpy.data.objects[rootname];TARGET=root.users_collection[0];pre=rootname+'__';root['POSTURE']='STANDING';root['SHOULDER_LIFT_M']=.43
    bpy.data.objects[pre+'RIG_ROOT'].location.z+=.43
    bpy.data.objects[pre+'GOWN'].location.z+=.43
    for o in list(TARGET.objects):
        if not o.name.startswith(pre):continue
        part=o.name[len(pre):]
        if part.startswith('CHAIR_') or part.startswith('GOWN_LAP_'):
            o.hide_render=True;o.hide_set(True)
        elif part in ['GOWN_HOLLOW_PLEATED_SHELL'] or part.startswith(('GOWN_STITCH_','GOWN_OPEN_FRONT_FACING_')):
            changed_data(o,robe_z,'ROBE')
        elif part.startswith('GOWN_FRONT_CLOSURE_TAB_'):o.location.z=robe_z(o.location.z)
        elif o.parent==bpy.data.objects[pre+'CABLE_BUNDLE']:
            if o.type=='CURVE':changed_data(o,wire_z,'LOOM')
            elif part.startswith('CABLE_TIE_'):o.location.z=wire_z(o.location.z)
        elif part=='POWER_BOX_6V':o.location.z=.15;o['FUNCTION']='Mounted to standing base cross-member; 6 V branch only'
        elif part.startswith('POWER_BOX_STRAP_'):o.location.z=.197
        elif part=='CTRL_BOX':o.location.z=.21
    if base_kit:
        for src,part in base_kit:
            cp=src.copy();cp.name=pre+part;TARGET.objects.link(cp);cp.parent=root
    else:
        def basebox(n,p,d,m,bevel=.005):
            o=cube(pre+n,Vector(p)+root.location,d,m,bevel,root,c=TARGET);base_kit.append((o,n));return o
        def baserod(n,a,b,r,m):
            o=rod(pre+n,Vector(a)+root.location,Vector(b)+root.location,r,m,root,c=TARGET);base_kit.append((o,n));return o
        o=basebox('STAND_BALLAST_STEEL',(0,-.07,.012),(.46,.50,.012),M['metal'],.006)
        o['FABRICATION']='Purchased/cut steel plate, not printed. Trial ballast and venue-approved anchoring required.'
        basebox('STAND_EDGE_COVER',(0,-.07,.026),(.48,.52,.016),M['servo'],.012)
        for x in [-.12,.12]:
            basebox('STAND_UPRIGHT_'+str(x),(x,-.075,.65),(.022,.022,1.22),M['metal'],.002)
            basebox('STAND_FOOT_BRACKET_'+str(x),(x,-.075,.058),(.085,.12,.06),M['servo'],.005)
            for y in [-.12,-.03]:baserod('STAND_M8_BOLT_'+str(x)+'_'+str(y),(x,y,.062),(x,y,.072),.007,M['metal'])
        for z in [.14,.86,1.24]:basebox('STAND_FRAME_CROSS_'+str(z),(0,-.075,z),(.26,.025,.025),M['metal'],.002)
        baserod('STAND_REAR_BRACE_A',(-.12,-.09,.16),(.12,-.09,.85),.007,M['metal'])
        baserod('STAND_REAR_BRACE_B',(.12,-.10,.16),(-.12,-.10,.85),.007,M['metal'])
        basebox('STAND_SPINE_CLAMP',(0,-.075,1.24),(.06,.05,.06),M['servo'])
for name,_,_ in placements4+placements3:
    if 'POSTURE' not in bpy.data.objects[name]:bpy.data.objects[name]['POSTURE']='SEATED'
result={'standing':['ROBOT_ACCESS_A01','ROBOT_ACCESS_B02'],'seated':['ROBOT_ACCESS_A02','ROBOT_ACCESS_B01'],'standing_shoulder_z_m':1.47,'standing_base_mm':[480,520],'rig_axes_unchanged':True}
