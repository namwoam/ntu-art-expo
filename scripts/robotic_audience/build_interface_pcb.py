"""Routed two-layer, low-current controller interface. Motor power stays in harness."""
from pathlib import Path
import json,uuid,csv,re
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'robotic_audience'/'circuit'
LIB=OUT/'Audience.pretty';LIB.mkdir(exist_ok=True)
def uid(s):return str(uuid.uuid5(uuid.NAMESPACE_URL,'audience-pcb/'+s))
def q(v):return json.dumps(str(v))
nets=['GND','LOGIC_5V','STOP_NC','ARM_N','MIC_OUT']+[f'MCU_PWM_{i:02}' for i in range(8)]+[f'PWM_{i:02}' for i in range(8)]
NET={n:i+1 for i,n in enumerate(nets)}
PCB=['(kicad_pcb (version 20240108) (generator "robotic_audience_generator") (general (thickness 1.6)) (paper "A4")',
 '(layers (0 "F.Cu" signal) (31 "B.Cu" signal) (36 "B.SilkS" user "b.silkscreen") (37 "F.SilkS" user "f.silkscreen") (38 "B.Mask" user) (39 "F.Mask" user) (44 "Edge.Cuts" user) (46 "B.CrtYd" user) (47 "F.CrtYd" user) (48 "B.Fab" user) (49 "F.Fab" user))',
 '(setup (pad_to_mask_clearance 0))','(net 0 "")']
PCB += [f'(net {c} {q(n)})' for n,c in NET.items()]
components=[];segments=[];texts=[];pads=[]
def footprint(ref,value,x,y,kind,pindata,body):
    # Pin coordinates are local; all components use zero rotation.
    bx,by,bw,bh=body
    minx=min([bx-bw/2]+[p[1]-p[5]/2 for p in pindata]);maxx=max([bx+bw/2]+[p[1]+p[5]/2 for p in pindata])
    miny=min([by-bh/2]+[p[2]-p[5]/2 for p in pindata]);maxy=max([by+bh/2]+[p[2]+p[5]/2 for p in pindata])
    rx,ry=(7,0) if ref=='CLOG2' else (bx,miny-1.2)
    h=[f'(footprint {q("Audience:"+kind)} (layer "F.Cu") (uuid {uid(ref)}) (at {x} {y})',f'(property "Reference" {q(ref)} (at {rx} {ry} 0) (layer "F.SilkS") (effects (font (size 1 1) (thickness .15))))',f'(property "Value" {q(value)} (at 0 3 0) (layer "F.Fab") (effects (font (size 1 1) (thickness .15))))','(attr through_hole)']
    h.append(f'(fp_rect (start {bx-bw/2} {by-bh/2}) (end {bx+bw/2} {by+bh/2}) (stroke (width .15) (type default)) (fill none) (layer "F.SilkS"))')
    h.append(f'(fp_rect (start {minx-.25} {miny-.25}) (end {maxx+.25} {maxy+.25}) (stroke (width .05) (type default)) (fill none) (layer "F.CrtYd"))')
    pp=[]
    for num,px,py,net,drill,diam in pindata:
        nc=NET.get(net,0);shape='rect' if str(num)=='1' else 'circle'
        h.append(f'(pad {q(num)} thru_hole {shape} (at {px} {py}) (size {diam} {diam}) (drill {drill}) (layers "*.Cu" "*.Mask") (net {nc} {q(net or "")}))')
        p={'ref':ref,'pin':str(num),'x':x+px,'y':y+py,'net':net,'drill_mm':drill,'diameter_mm':diam};pads.append(p);pp.append(p)
    model,rot={
        'Header_2x08':('PinHeader_2x08_P2.54mm_Vertical',-90),
        'Header_1x08':('PinHeader_1x08_P2.54mm_Vertical',-90),
        'Header_1x03':('PinHeader_1x03_P2.54mm_Vertical',-90),
        'Header_1x02':('PinHeader_1x02_P2.54mm_Vertical',-90),
        'Resistor_Axial_P7_62':('R_Axial_DIN0207_L6.3mm_D2.5mm_P7.62mm_Horizontal',90),
        'Capacitor_Ceramic_P2_50':('C_Disc_D5.0mm_W2.5mm_P2.50mm',0),
        'Capacitor_Radial_P2_50':('CP_Radial_D6.3mm_P2.50mm',0),
    }[kind]
    h.append(f'(model "${{KIPRJMOD}}/models/{model}.step" (offset (xyz 0 0 0)) (scale (xyz 1 1 1)) (rotate (xyz 0 0 {rot})))')
    h.append(')');PCB.extend(h);components.append({'ref':ref,'value':value,'x':x,'y':y,'kind':kind,'body':body,'pads':pp,'model':model+'.step'})
    libtext='\n'.join([f'(footprint {q(kind)} (version 20240108) (generator "robotic_audience_generator") (layer "F.Cu")']+h[1:])
    libtext=re.sub(r'\(net \d+ "[^"]*"\)','',libtext).replace(f'(property "Reference" {q(ref)}', '(property "Reference" "REF**"')
    (LIB/(kind+'.kicad_mod')).write_text(libtext)
def route(net,pts,layer='F.Cu',width=.30):
    for a,b in zip(pts,pts[1:]):
        PCB.append(f'(segment (start {a[0]} {a[1]}) (end {b[0]} {b[1]}) (width {width}) (layer {q(layer)}) (net {NET[net]}) (uuid {uid(str((net,a,b,layer)))}))')
        segments.append({'net':net,'start':a,'end':b,'layer':layer,'width_mm':width})
def text(body,x,y,size=1.0):
    PCB.append(f'(gr_text {q(body)} (at {x} {y}) (layer "F.SilkS") (effects (font (size {size} {size}) (thickness .15))))');texts.append({'text':body,'x':x,'y':y,'size_mm':size})

ctrl=[]
extras=['GND','GND','LOGIC_5V','STOP_NC','ARM_N','MIC_OUT',None,None]
for i in range(8):
    ctrl.append((2*i+1,2.54*i,0,f'MCU_PWM_{i:02}',1,1.8))
    ctrl.append((2*i+2,2.54*i,-2.54,extras[i],1,1.8))
footprint('JCTRL','MEGA HARNESS 2x8',36,17,'Header_2x08',ctrl,(8.89,-1.27,20.6,5.2))
footprint('JOUT','PWM ONLY 1x8',36,57,'Header_1x08',[(i+1,2.54*i,0,f'PWM_{i:02}',1,1.8) for i in range(8)],(8.89,0,20.6,2.7))
cols=[10,21,32,43,54,65,76,87]
for i,x in enumerate(cols):
    footprint('R'+str(i+1),'1k 0.25W',x,36,'Resistor_Axial_P7_62',[(1,0,0,f'MCU_PWM_{i:02}',.8,1.9),(2,0,7.62,f'PWM_{i:02}',.8,1.9)],(0,3.81,2.5,5.0))
    route(f'MCU_PWM_{i:02}',[(36+2.54*i,17),(x,36)])
    route(f'PWM_{i:02}',[(x,43.62),(36+2.54*i,54),(36+2.54*i,57)])
    text(f'{i:02}',x,47,1.1)
footprint('JMIC','MIC GND 5V OUT',7,10,'Header_1x03',[(1,0,0,'GND',1,1.8),(2,2.54,0,'LOGIC_5V',1,1.8),(3,5.08,0,'MIC_OUT',1,1.8)],(2.54,0,7.7,2.7))
footprint('JSTOP','RUN AUX NC',76,10,'Header_1x02',[(1,0,0,'STOP_NC',1,1.8),(2,2.54,0,'GND',1,1.8)],(1.27,0,5.2,2.7))
footprint('JARM','ARM BUTTON',88,10,'Header_1x02',[(1,0,0,'ARM_N',1,1.8),(2,2.54,0,'GND',1,1.8)],(1.27,0,5.2,2.7))
for ref,value,y,kind,body in [('CLOG1','100nF',24,'Capacitor_Ceramic_P2_50',(1.25,0,5,2.5)),('CLOG2','10uF 10V',29.5,'Capacitor_Radial_P2_50',(1.25,0,6.3,6.3))]:
    footprint(ref,value,8,y,kind,[(1,0,0,'LOGIC_5V',.8,1.7),(2,2.50,0,'GND',.8,1.7)],body)
route('LOGIC_5V',[(41.08,14.46),(41.08,6),(9.54,6),(9.54,10)],width=.5)
route('LOGIC_5V',[(9.54,10),(9.54,17),(3,17),(3,24),(8,24)],width=.5)
route('LOGIC_5V',[(3,24),(3,29.5),(8,29.5)],width=.5)
route('MIC_OUT',[(48.7,14.46),(48.7,8),(12.08,8),(12.08,10)],'B.Cu',.3)
route('STOP_NC',[(43.62,14.46),(43.62,10.5),(76,10.5),(76,10)],width=.3)
route('ARM_N',[(46.16,14.46),(46.16,12),(88,12),(88,10)],width=.3)
route('GND',[(38.54,14.46),(36,14.46),(34,14.46),(34,20),(90.54,20)],'B.Cu',.6)
route('GND',[(34,20),(7,20),(7,10)],'B.Cu',.6)
route('GND',[(78.54,20),(78.54,10)],'B.Cu',.6)
route('GND',[(90.54,20),(90.54,10)],'B.Cu',.6)
route('GND',[(14,20),(14,29.5),(10.5,29.5)],'B.Cu',.6)
route('GND',[(14,24),(10.5,24)],'B.Cu',.6)
for x,y in [(5,5),(95,5),(5,61),(95,61)]:
    ref='H'+str(len([c for c in components if c['kind']=='Mounting_Hole'])+1)
    body=f'(property "Reference" "{ref}" (at 0 -2.8) (layer "F.SilkS") (effects (font (size 1 1) (thickness .15)))) (attr exclude_from_pos_files exclude_from_bom) (pad "" np_thru_hole circle (at 0 0) (size 3.2 3.2) (drill 3.2) (layers "*.Cu" "*.Mask")))'
    PCB.append(f'(footprint "Audience:MountingHole_M3" (layer "F.Cu") (at {x} {y}) (uuid {uid(ref)}) '+body)
    (LIB/'MountingHole_M3.kicad_mod').write_text('(footprint "MountingHole_M3" (version 20240108) (generator "robotic_audience_generator") (layer "F.Cu") '+body.replace('"'+ref+'"','"REF**"'))
    components.append({'ref':ref,'value':'M3','x':x,'y':y,'kind':'Mounting_Hole','body':[0,0,3.2,3.2],'pads':[]})
for a,b in [((0,0),(100,0)),((100,0),(100,66)),((100,66),(0,66)),((0,66),(0,0))]:PCB.append(f'(gr_line (start {a[0]} {a[1]}) (end {b[0]} {b[1]}) (stroke (width .05) (type default)) (layer "Edge.Cuts"))')
text('FUTURE ALUMNI  /  INTERFACE 03',51,62,1.4)
text('6 ACTIVE + 2 SPARE  -  MOTOR POWER OFF BOARD',53,65,0.8)
text('1',34,17,.8);text('1',34,57,.8)
text('USB LOGIC 5V ONLY',67,27,1)
text('G  +  A',9.6,13.5,.8)
text('S  G',77.3,13.5,.8);text('S  G',89.3,13.5,.8)
PCB.append(')')
(OUT/'interface_board.kicad_pcb').write_text('\n'.join(PCB))
(OUT/'fp-lib-table').write_text('(fp_lib_table (version 7) (lib (name "Audience") (type "KiCad") (uri "${KIPRJMOD}/Audience.pretty") (options "") (descr "Self-contained audience interface footprints")))')
(OUT/'interface_board.kicad_pro').write_text(json.dumps({'meta':{'filename':'interface_board.kicad_pro','version':1},'board':{'design_settings':{'rules':{'min_clearance':.2,'min_track_width':.25,'min_hole_clearance':.25,'min_through_hole_diameter':.6}}}},indent=2))
design={'board_mm':[100,66,1.6],'purpose':'Low-current signal interface only. 6 V servo supply and all servo current returns are external fused wiring. JOUT has eight PWM signals and no power or ground pins.','nets':NET,'components':components,'segments':segments,'silkscreen':texts,'stackup':'2 layers, FR-4, 1.6 mm, 1 oz copper, green solder mask, white silk','status':'Reference layout; pending KiCad DRC and physical connector check.'}
(OUT/'interface_board_layout.json').write_text(json.dumps(design,indent=2))
with (OUT/'interface_board_pinout.csv').open('w',newline='') as f:
    w=csv.writer(f);w.writerow(['connector','pin','net','connection'])
    for p in pads:
        if p['ref'].startswith('J'):
            net=p['net'] or 'NC'
            if p['ref']=='JOUT':
                i=int(p['pin']);connection=f'Servo J{i} pin 3, PWM only' if i<=6 else 'Spare PWM; unused in the three-robot harness'
            elif net.startswith('MCU_PWM_'):connection='Arduino Mega D'+str(2+int(net.rsplit('_',1)[1]))
            else:connection={'GND':'Logic ground / dry-contact return','LOGIC_5V':'USB-derived logic 5 V only','STOP_NC':'Mega D22 / RUN-closed auxiliary contact','ARM_N':'Mega D23 / normally open ARM button','MIC_OUT':'Mega A0 / microphone output','NC':'Leave unconnected'}[net]
            w.writerow([p['ref'],p['pin'],net,connection])
print(json.dumps({'pcb':str(OUT/'interface_board.kicad_pcb'),'pads':len(pads),'segments':len(segments),'components':len(components)}))
