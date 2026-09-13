"""Cinema seating module. Executed by build_exhibition.py with its modeling helpers."""
COL=CHAIR
CHAIR.name='08 | Paired cinema seats · burgundy velvet'
velvet=mat('SEATING / burgundy mohair velvet · fine nap',(.235,.022,.037),rough=.64,noise=260,bump=.00038)
vp=velvet.node_tree.nodes.get('Principled BSDF')
vp.inputs['Sheen Weight'].default_value=.38
vp.inputs['Sheen Roughness'].default_value=.65
if 'Sheen Tint' in vp.inputs:vp.inputs['Sheen Tint'].default_value=(.40,.105,.13,1)
thread=mat('SEATING / garnet upholstery thread',(.39,.092,.105),rough=.82)
row=empty('CINEMA ROW A | two seats · 1.36 m overall',(.10,-.57,0))
row['Seat count']=2;row['Seat pitch m']=.62;row['Seat height m']=.47
row['Overall dimensions m']='1.36 W × 0.66 D × 1.16 H'
row['Orientation']='Both seats face +Y toward the monitor installation'

# A continuous beam and three standards create a physically connected row.
cube('Cinema / shared under-seat structural beam',(0,-.12,.285),(1.28,.075,.080),dark,.009,row)
for x in [-.62,0,.62]:
    cube('Cinema / floor mounting shoe',(x,-.07,.025),(.115,.34,.044),dark,.016,row)
    for xx in [-.039,.039]:
        for yy in [-.192,.052]:bolt('Cinema / anchored M10 floor bolt',(x+xx,yy,.050),row,axis='Z',r=.007)
    cube('Cinema / armrest pedestal',(x,-.12,.34),(.068,.19,.59),dark,.02,row)
    cube('Cinema / upholstered side panel',(x,-.12,.434),(.087,.285,.31),velvet,.027,row)
    curve('Cinema / armrest support',[(x,-.25,.42),(x,-.22,.665),(x,.12,.665)],.021,dark,row)
    cushion('Cinema / broad padded armrest',.104,.41,.072,(x,-.04,.690),black,row)
    # Projecting cupholder: hollow opening, rim and visible internal well.
    profile=[(.001,.641),(.028,.641),(.041,.653),(.044,.697),(.049,.705),(.056,.697),(.054,.656),(.035,.636),(.001,.636)]
    verts=[];faces=[]
    for r,z in profile:
        for j in range(64):
            a=j*math.tau/64;verts.append((x+r*math.cos(a),.19+r*math.sin(a),z))
    for k in range(len(profile)-1):
        for j in range(64):
            a=k*64+j;b=k*64+(j+1)%64;faces.append((a,b,b+64,a+64))
    mesh=bpy.data.meshes.new('Cinema / hollow cupholder mesh');mesh.from_pydata(verts,[],faces)
    cup=bpy.data.objects.new('Cinema / deep hollow cupholder',mesh);COL.objects.link(cup);cup.parent=row;mesh.materials.append(black)
    for p in mesh.polygons:p.use_smooth=True
    torus('Cinema / cupholder rounded lip',(x,.19,.706),.048,.007,black,rot=(0,0,0),parent=row)
    for a in [0,math.pi/2,math.pi,3*math.pi/2]:
        curve('Cinema / cupholder grip fin',[(x+.033*math.cos(a),.19+.033*math.sin(a),.705),(x+.043*math.cos(a),.19+.043*math.sin(a),.710)],.002,rubber,row)

for idx,x in enumerate([-.31,.31],1):
    seat=empty(f'CINEMA A{idx:02} | individual seat',(x,0,0));seat.parent=row
    seat['Type']='Fixed cinema seating with flip-up pan, shown occupied/down'
    seat['Upholstery']='Burgundy mohair velvet with stitched channels'
    # Pivots and curved cast side carriers.
    for side in [-1,1]:
        sx=side*.26
        cyl('Cinema / seat pivot axle',(sx-.014,-.15,.42),(sx+.014,-.15,.42),.039,steel,parent=seat)
        cyl('Cinema / pivot endcap',(sx+side*.015,-.15,.42),(sx+side*.020,-.15,.42),.027,dark,parent=seat)
        curve('Cinema / seat pan carrier',[(sx,-.18,.42),(sx,.04,.407),(sx,.21,.45)],.019,dark,seat)
    pan=empty(f'A{idx:02} / folding seat pivot',(0,-.15,.425));pan.parent=seat
    pan['Fold instruction']='Rotate local X about the rear hinge to lift the pan'
    cushion('Cinema / moulded underside pan',.535,.515,.068,(0,.18,.015),dark,pan)
    cushion('Cinema / upholstered seat cushion',.516,.493,.114,(0,.177,.079),velvet,pan)
    # Seat edge piping and fine visible running stitches.
    pts=[]
    for j in range(129):
        a=j*math.tau/128;c=math.cos(a);s=math.sin(a)
        pts.append((math.copysign(abs(c)**.5,c)*.248,math.copysign(abs(s)**.5,s)*.235+.177,.085))
    curve('Cinema / seat welt',pts,.0023,thread,pan,poly=True)
    for j in range(0,128,2):curve('Cinema / seat running stitch',[pts[j],pts[j+1]],.0006,thread,pan,poly=True)
    # Back slopes away from the screen, with a broad, rounded cinema silhouette.
    back=empty(f'A{idx:02} / reclined backrest',(0,-.258,.835),(math.radians(-82),0,0));back.parent=seat
    cushion('Cinema / outer impact-resistant back shell',.566,.648,.075,(0,0,0),dark,back)
    cushion('Cinema / rear upholstered inset',.500,.561,.040,(0,0,-.042),velvet,back)
    cushion('Cinema / plush front backrest',.530,.617,.119,(0,0,.051),velvet,back)
    cushion('Cinema / lumbar roll',.457,.167,.060,(0,.197,.103),velvet,back)
    cushion('Cinema / softly raised headrest',.442,.165,.047,(0,-.186,.108),velvet,back)
    for sidez in [-.057,.081]:
        pts=[]
        for j in range(129):
            a=j*math.tau/128;c=math.cos(a);s=math.sin(a)
            pts.append((math.copysign(abs(c)**.5,c)*(.245 if sidez<0 else .256),math.copysign(abs(s)**.5,s)*(.273 if sidez<0 else .296),sidez))
        curve('Cinema / back perimeter welt',pts,.002,thread,back,poly=True)
        for j in range(0,128,2):curve('Cinema / backrest topstitch',[pts[j],pts[j+1]],.00055,thread,back,poly=True)
    for sx in [-.14,-.047,.047,.14]:
        curve('Cinema / tailored vertical front channel',[(sx,-.105,.116),(sx,0,.121),(sx,.115,.116)],.0012,thread,back)
        curve('Cinema / tailored rear channel',[(sx,-.18,-.062),(sx,0,-.068),(sx,.18,-.062)],.0010,thread,back)
    # Brass back badge, fasteners, and side plates remain visible in the cutaway.
    badge=cube('Cinema / brass row and seat badge',(0,-.367,1.017),(.092,.009,.041),brass,.006,seat)
    text('Cinema / engraved seat number',f'A {idx:02}',(-.029,-.373,1.007),.019,ink,parent=seat,font=MONO)
    for sx in [-.037,.037]:bolt('Cinema / badge pin',(sx,-.374,1.017),seat,r=.0018,material=dark)
    for sx in [-.213,.213]:
        cube('Cinema / back fixing bracket',(sx,-.254,.62),(.038,.035,.17),dark,.007,seat)
        for z in [.58,.66]:bolt('Cinema / back bracket fastener',(sx,-.277,z),seat,r=.006)

# Update any pre-existing design metadata when applied to a saved scene.
S['Seating']='Two cinema-style seats side by side, facing the screen bank'
