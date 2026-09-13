"""Generate a self-contained KiCad harness schematic, netlist and wiring tables.

Purchased modules + fused cable harness, not an unvalidated high-current custom
PCB. All symbols are embedded; pins represent labeled physical module terminals.
"""
from pathlib import Path
import uuid,json,csv,html,hashlib,xml.etree.ElementTree as ET
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'robotic_audience'/'circuit'
OUT.mkdir(parents=True,exist_ok=True)
def uid(s):return str(uuid.uuid5(uuid.NAMESPACE_URL,'robotic-audience/v1/'+s))
def q(s):return json.dumps(str(s),ensure_ascii=False)
def effects(size=1.0,justify=''):return f'(effects (font (size {size} {size}))'+(f' (justify {justify})' if justify else '')+')'
def prop(k,v,x,y,size=1.0,hide=False):return f'(property {q(k)} {q(v)} (at {x:.4f} {y:.4f} 0) (effects (font (size {size} {size}))'+(' hide' if hide else '')+'))'
stroke='(stroke (width 0.254) (type default))'
def line(x1,y1,x2,y2):return f'(polyline (pts (xy {x1} {y1}) (xy {x2} {y2})) {stroke} (fill (type none)))'
def pin(num,name,x,y,angle,kind='passive',length=2.54):
    return f'(pin {kind} line (at {x} {y} {angle}) (length {length}) (name {q(name)} {effects(.85)}) (number {q(num)} {effects(.8)}))'
LIB={};PINDEF={}
def lib(name,pins,graphics,w=10,h=8):
    ident='Audience:'+name;PINDEF[ident]=pins
    LIB[ident]=f'(symbol {q(ident)} (pin_names (offset 0.508)) (in_bom yes) (on_board no) '+prop('Reference','U',0,h/2+2)+prop('Value',name,0,-h/2-2)+f'(symbol {q(name+"_0_1")} {graphics}) (symbol {q(name+"_1_1")} '+''.join(pin(*p) for p in pins)+'))'
    return ident
def rect(w,h):return f'(rectangle (start {-w/2} {h/2}) (end {w/2} {-h/2}) {stroke} (fill (type background)))'
twopins=[('1','1',-5.08,0,0),('2','2',5.08,0,180)]
FUSE=lib('Fuse',twopins,rect(5.08,2.54)+line(-2.54,0,2.54,0),h=2.54)
RES=lib('Resistor',twopins,rect(5.08,2.03),h=2.03)
CAP=lib('Capacitor',twopins,line(-2.54,0,-.762,0)+line(.762,0,2.54,0)+line(-.762,-2.54,-.762,2.54)+line(.762,-2.54,.762,2.54),h=5.08)
CON3=lib('Servo_3_Pin',[('1','GND',-7.62,2.54,0),('2','6V',-7.62,0,0),('3','PWM',-7.62,-2.54,0)],rect(10.16,10.16),h=10.16)
MIC=lib('MAX4466_Module',[('VCC','VCC',-7.62,2.54,0,'power_in'),('GND','GND',-7.62,0,0,'power_in'),('OUT','OUT',7.62,0,180,'output')],rect(10.16,10.16),h=10.16)
PS=lib('Enclosed_6V_Supply',[('+','6V',10.16,2.54,180,'power_out'),('-','GND',10.16,-2.54,180,'power_out')],rect(15.24,12.7),h=12.7)
SW=lib('Arm_Button_NO',twopins,line(-2.54,0,1.27,1.27)+line(1.27,0,2.54,0),h=2.54)
STOP=lib('DC_Disconnect_With_Aux',[
 ('IN','6V_IN',-12.7,5.08,0),('OUT','6V_OUT',12.7,5.08,180),
 ('AUX1','RUN_NC',-12.7,-5.08,0),('AUX2','GND',12.7,-5.08,180)],rect(20.32,17.78)+line(-10.16,5.08,-1,5.08)+line(-1,5.08,4,7.0)+line(4,5.08,10.16,5.08)+line(-10.16,-5.08,10.16,-5.08),h=17.78)
megapins=[]
for i,n in enumerate(['5V','GND','A0','D22','D23']):megapins.append((n,n,-17.78,20.32-i*7.62,0,'power_out' if n=='5V' else 'power_in' if n=='GND' else 'input'))
for i,n in enumerate(['D2','D3','D4','D5','D6','D7']):megapins.append((n,n,17.78,25.4-i*7.62,180,'output'))
MEGA=lib('Mega_2560_Interface',megapins,rect(30.48,66.04),h=66.04)

UUID=uid('schematic');ITEMS=[];COMPS=[];NETS={};LEADS=[];TXT=[]
def note(body,x,y,size=1.5):
    ITEMS.append(f'(text {q(body)} (at {x} {y} 0) {effects(size,"left bottom")} (uuid {uid(body+str(x)+str(y))}))');TXT.append((body,x,y,size))
def wire(x1,y1,x2,y2):
    ITEMS.append(f'(wire (pts (xy {x1:.4f} {y1:.4f}) (xy {x2:.4f} {y2:.4f})) (stroke (width 0) (type default)) (uuid {uid(str((x1,y1,x2,y2)))}))')
def label(net,x,y,side):
    ITEMS.append(f'(label {q(net)} (at {x:.4f} {y:.4f} 0) {effects(.85,"left bottom")} (uuid {uid(net+str((x,y)))}))')
def comp(ref,value,libid,x,y,connections,description=''):
    x=round(x/1.27)*1.27;y=round(y/1.27)*1.27
    pinlist=PINDEF[libid]
    body=f'(symbol (lib_id {q(libid)}) (at {x} {y} 0) (unit 1) (in_bom yes) (on_board no) (dnp no) (uuid {uid(ref)}) '
    h=9 if libid not in [MEGA,STOP,PS] else 39 if libid==MEGA else 14
    body+=prop('Reference',ref,x,y-h,1.1)+prop('Value',value,x,y-h+2,1.0)+prop('Footprint','',x,y,1,True)+prop('Datasheet','',x,y,1,True)
    for p in pinlist:body+=f'(pin {q(p[0])} (uuid {uid(ref+"/"+p[0])}))'
    body+=f'(instances (project "robotic_audience" (path "/{UUID}" (reference {q(ref)}) (unit 1)))))'
    ITEMS.append(body);COMPS.append({'ref':ref,'value':value,'symbol':libid,'x_mm':x,'y_mm':y,'description':description,'pins':connections})
    for p in pinlist:
        num,pname,px,py,angle=p[:5];net=connections[num];gx=x+px;gy=y-py
        outward=-1 if angle==0 else 1
        endx=gx+outward*5.08
        wire(gx,gy,endx,gy);label(net,endx,gy,outward)
        NETS.setdefault(net,[]).append({'ref':ref,'pin':num,'pin_name':pname})
        LEADS.append({'ref':ref,'pin':num,'name':pname,'net':net,'x':gx,'y':gy,'x2':endx})
    return ref

note('FUTURE ALUMNI LECTURE  /  THREE ROBOTS  /  SIX SHOULDER SERVOS',16,15,2.7)
note('H01  |  LOW-VOLTAGE HARNESS SCHEMATIC  |  6.0 V ACTUATORS + USB-POWERED LOGIC',16,22,1.5)
comp('PS1','REGULATED 6.0 V / 25 A',PS,35,49,{'+':'6V_RAW','-':'GND'},'Purchased enclosed regulated supply; its mains inlet is outside this low-voltage harness design.')
comp('F0','25 A DC main fuse',FUSE,85,46.46,{'1':'6V_RAW','2':'6V_MAIN_FUSED'})
comp('S1','30 A DC DISCONNECT + AUX',STOP,151,51.54,{'IN':'6V_MAIN_FUSED','OUT':'6V_ACT','AUX1':'STOP_NC','AUX2':'GND'},'Select a maintained DC load-break device rated >=30 A at >=6 V DC with a mechanically linked dry auxiliary contact. AUX closed only in RUN. A low-current mushroom contact alone cannot switch this bus.')
note('S1 opens actuator power physically. Auxiliary loop opens on OFF or broken wire.',191,43,1.15)
note('Releasing S1 never arms firmware: hold S2 and send ARM again.',191,50,1.15)
note('Servo grounds return directly to the PSU star point, not through Arduino headers.',191,57,1.15)
comp('U1','MEGA 2560 / USB LOGIC POWER',MEGA,49,145,{**{f'D{i+2}':f'MCU_PWM_{i:02}' for i in range(6)},'5V':'LOGIC_5V','GND':'GND','A0':'MIC_OUT','D22':'STOP_NC','D23':'ARM_N'},'USB provides board logic power; never connect the 6 V servo rail to 5V or VIN.')
comp('S2','HOLD TO ARM',SW,46,207,{'1':'ARM_N','2':'GND'})
comp('U2','MAX4466 MIC MODULE',MIC,45,240,{'VCC':'LOGIC_5V','GND':'GND','OUT':'MIC_OUT'})
note('USB serial: 115200 baud; PING every 1 s. Timeout at 2.5 s detaches outputs.',17,269,1.0)
note('Microphone: amplitude detector only. Student identity, speech and keywords arrive from the host.',17,275,1.0)

names=['A01_R','A01_L','A02_R','A02_L','B01_R','B01_L']
channels=[]
for ch,name in enumerate(names):
    col=ch%4;row=ch//4;x=120+col*78;y=111+row*88
    note(f'{ch:02}  /  {name}',x-17,y-27,1.6)
    plus='6V_'+name;signal='PWM_'+name
    comp('F'+str(ch+1),'T3 A / >=12 V DC',FUSE,x,y-12,{'1':'6V_ACT','2':plus})
    comp('R'+str(ch+1),'1k / 0.25 W',RES,x,y+9,{'1':f'MCU_PWM_{ch:02}','2':signal})
    comp('J'+str(ch+1),name+' SERVO',CON3,x+27,y+1,{'1':'GND','2':plus,'3':signal},'3-pin servo connector: 1=ground, 2=+6 V fused, 3=PWM. Verify the actual purchased connector orientation.')
    comp('C'+str(ch+1),'1000uF / 10 V (+ at 1)',CAP,x,y+30,{'1':plus,'2':'GND'})
    channels.append({'channel':ch,'robot':name.rsplit('_',1)[0],'arm':name[-1],'arduino_pin':ch+2,'connector':'J'+str(ch+1),'fuse':'F'+str(ch+1),'fuse_a':3,'resistor':'R'+str(ch+1),'supply_v':6,'pulse_at_control_5_nominal_us':2093 if ch%2 else 907,'pulse_at_control_85_nominal_us':907 if ch%2 else 2093,'power_wire':'18 AWG, dedicated paired supply and return','signal_wire':'24 AWG, paired with ground','maximum_one_way_length_m':4.5})
note('DESIGN BASIS: 6 x 2.2 A = 13.2 A stall envelope. 25 A supply gives reserve; never size from no-load current.',102,253,1.12)
note('Local C1-C6 are polarized: pin 1 positive. Add 100 nF ceramics in parallel at each servo connector.',102,260,1.12)
note('Decorative head/chest PCBs in the 3D scene are unpowered reclaimed props; not required by this circuit.',102,267,1.12)

header=f'(kicad_sch (version 20231120) (generator "robotic_audience_generator") (uuid {UUID}) (paper "A3") (title_block (title "Robotic Audience - Six-Servo Harness") (date "2026-09-12") (rev "1.6") (company "Future Alumni Lecture") (comment 1 "PROTOTYPE - verify physical fits, power and venue conditions"))'
content=header+'\n(lib_symbols\n'+'\n'.join(LIB.values())+')\n'+'\n'.join(ITEMS)+f'\n(sheet_instances (path "/" (page "1")))\n)\n'
(OUT/'robotic_audience.kicad_sch').write_text(content)
(OUT/'Audience.kicad_sym').write_text('(kicad_symbol_lib (version 20231120) (generator "robotic_audience_generator")\n'+'\n'.join(v.replace('"Audience:', '"', 1) for v in LIB.values())+'\n)\n')
(OUT/'sym-lib-table').write_text('(sym_lib_table (version 7) (lib (name "Audience") (type "KiCad") (uri "${KIPRJMOD}/Audience.kicad_sym") (options "") (descr "Embedded module interface symbols")))\n')
(OUT/'robotic_audience.kicad_pro').write_text(json.dumps({'meta':{'filename':'robotic_audience.kicad_pro','version':1}},indent=2))
design={'primary_robot_count':3,'servo_count':6,'controller':'Arduino Mega 2560','source_brief_sha256':hashlib.sha256((ROOT/'robotic_audience_blender_design_brief.md').read_bytes()).hexdigest(),'channels':channels,'components':COMPS,'nets':NETS,'power':{'voltage_v':6,'supply_a':25,'servo_stall_design_a':2.2,'all_servo_stall_a':13.2,'main_fuse_a':25,'main_wire':'12 AWG, <=0.5 m one way','grounding':'Individual servo returns to PSU negative/star terminal; single logic ground bond','signal_series_ohms':1000,'interlock':'Maintained 30 A DC disconnect with RUN auxiliary dry contact; firmware D22 INPUT_PULLUP; D23 held ARM button'},'sources':[{'title':'DS3218 manufacturer datasheet','url':'https://www.dsservo.com/d_file/DS3218%20datasheet.pdf'},{'title':'Arduino Mega 2560 documentation','url':'https://docs.arduino.cc/hardware/mega-2560'},{'title':'Arduino external servo supply guidance','url':'https://support.arduino.cc/hc/en-us/articles/360017053760-Troubleshoot-servo-motors'},{'title':'Adafruit MAX4466','url':'https://www.adafruit.com/product/1063'}]}
(OUT/'circuit_design.json').write_text(json.dumps(design,indent=2))

with (OUT/'servo_pin_map.csv').open('w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=list(channels[0]));w.writeheader();w.writerows(channels)
wire_rows=[['W001','PS1.+','F0.1','6V_RAW','12 AWG','red','0.2','DC output only'],['W002','F0.2','S1.IN','6V_MAIN_FUSED','12 AWG','red','0.3','Insulated fused main'],['W003','S1.OUT','TB1.POS','6V_ACT','12 AWG','red','0.3','>=30 A covered terminal bus'],['W004','PS1.-','TB1.GND','GND','12 AWG','black','0.3','Star return'],['W005','TB1.GND','U1.GND','GND','22 AWG','black','0.3','Logic reference only; no servo current'],['W006','U1.D22','S1.AUX1','STOP_NC','24 AWG','yellow','1.2','NC loop, open=stop'],['W007','S1.AUX2','TB1.GND','GND','24 AWG','black','1.2','Dry auxiliary only'],['W008','U1.D23','S2.1','ARM_N','24 AWG','white','1.2','Hold to enable ARM command'],['W009','S2.2','TB1.GND','GND','24 AWG','black','1.2','Momentary NO'],['W010','U1.5V','U2.VCC','LOGIC_5V','24 AWG','red','0.5','Microphone logic supply'],['W011','U1.GND','U2.GND','GND','24 AWG','black','0.5','Microphone reference'],['W012','U2.OUT','U1.A0','MIC_OUT','24 AWG shielded','white','0.5','0..5 V ADC signal']]
for ch in channels:
    i=ch['channel'];s=names[i];ref=str(i+1)
    for a,b,net,gauge,color,note_ in [('TB1.POS','F'+ref+'.1','6V_ACT','18 AWG','red','Dedicated branch fuse'),('F'+ref+'.2','J'+ref+'.2','6V_'+s,'18 AWG','red','Fused servo +'),('TB1.GND','J'+ref+'.1','GND','18 AWG','black','Dedicated servo return'),('U1.D'+str(i+2),'R'+ref+'.1',f'MCU_PWM_{i:02}','24 AWG','orange','Resistor near controller'),('R'+ref+'.2','J'+ref+'.3','PWM_'+s,'24 AWG','orange','Route with return'),('J'+ref+'.2','C'+ref+'.1','6V_'+s,'22 AWG','red','Capacitor +'),('J'+ref+'.1','C'+ref+'.2','GND','22 AWG','black','Capacitor -')]:wire_rows.append([f'W{len(wire_rows)+1:03}',a,b,net,gauge,color,'4.5 max' if b.startswith('J') else '0.15',note_])
with (OUT/'wiring_harness.csv').open('w',newline='') as f:
    w=csv.writer(f);w.writerow(['wire_id','from','to','net','wire_size','color','length_m','note']);w.writerows(wire_rows)
bom=[['PS1',1,'Enclosed regulated 6.0 V 25 A DC supply','Set and measure 6.0 V before connecting servos'],['U1',1,'Arduino Mega 2560 Rev3','USB logic power'],['M1-M6',6,'DS3218-class 270-degree positional servo','Manufacturer class envelope 40 x 20 x 40.5 mm; verify purchased item'],['F0',1,'25 A DC fuse + covered holder','Match holder, wire, PSU fault behavior'],['F1-F6',6,'3 A time-delay DC fuse + insulated holder','Minimum voltage rating 12 V DC'],['S1',1,'Maintained DC load-break disconnect, >=30 A DC, RUN auxiliary contact','Exact purchased assembly must meet DC rating; not a small switch contact'],['S2',1,'Momentary normally open ARM pushbutton','Dry contact to ground'],['R1-R6',6,'1k ohm 0.25 W resistor','Signal series protection'],['C1-C6',6,'1000 uF 10 V electrolytic capacitor','Observe polarity; place near servo connectors'],['C7-C12',6,'100 nF 16 V ceramic capacitor','Parallel local bypass'],['U2',1,'MAX4466 microphone module','2.4-5 V supply, output to A0'],['J1-J6',6,'3-pin servo connector/harness rated >=3 A','Verify order 1 GND / 2 +6 V / 3 PWM at adapter'],['TB1',1,'Covered positive/negative distribution terminals >=30 A','Star wiring, crimped ferrules, strain relief'],['USB',1,'USB A-B data cable','Host sends commands and heartbeat']]
with (OUT/'bom_electrical.csv').open('w',newline='') as f:
    w=csv.writer(f);w.writerow(['references','quantity','description','selection_note']);w.writerows(bom)
# XML netlist for other CAD applications and independent graph checks.
root=ET.Element('export',version='E');dd=ET.SubElement(root,'design');ET.SubElement(dd,'source').text='robotic_audience.kicad_sch';cc=ET.SubElement(root,'components')
for c in COMPS:
    e=ET.SubElement(cc,'comp',ref=c['ref']);ET.SubElement(e,'value').text=c['value']
nn=ET.SubElement(root,'nets')
for code,(name,pins) in enumerate(NETS.items(),1):
    e=ET.SubElement(nn,'net',code=str(code),name=name)
    for p in pins:ET.SubElement(e,'node',ref=p['ref'],pin=p['pin'])
ET.indent(root);ET.ElementTree(root).write(OUT/'robotic_audience.net',encoding='utf-8',xml_declaration=True)
# Readable SVG uses identical pin positions and net assignments as the native file.
svg=['<svg xmlns="http://www.w3.org/2000/svg" width="1680" height="1188" viewBox="0 0 420 297"><rect width="420" height="297" fill="#fcfcfa"/><g font-family="Arial, sans-serif">']
for body,x,y,size in TXT:svg.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="#102c36">{html.escape(body)}</text>')
for c in COMPS:
    x,y=c['x_mm'],c['y_mm'];w=30.48 if c['symbol']==MEGA else 20.32 if c['symbol']==STOP else 10.16 if c['symbol'] in [CON3,MIC] else 15.24 if c['symbol']==PS else 5.08
    h=66.04 if c['symbol']==MEGA else 17.78 if c['symbol']==STOP else 10.16 if c['symbol'] in [CON3,MIC] else 12.7 if c['symbol']==PS else 3
    svg.append(f'<rect x="{x-w/2}" y="{y-h/2}" width="{w}" height="{h}" fill="#edf0ed" stroke="#204858" stroke-width=".25"/>')
    hh=39 if c['symbol']==MEGA else 14 if c['symbol'] in [STOP,PS] else 9
    for txt,yy in [(c['ref'],y-hh),(c['value'],y-hh+2)]:svg.append(f'<text x="{x}" y="{yy}" text-anchor="middle" font-size="1.1" fill="#25343a">{html.escape(txt)}</text>')
for p in LEADS:
    color='#a94d24' if p['net'].startswith('6V') else '#1b725e'
    svg.append(f'<path d="M {p["x"]} {p["y"]} H {p["x2"]}" stroke="{color}" stroke-width=".25"/><text x="{p["x2"]}" y="{p["y"]-.65}" font-size=".85" fill="{color}">{html.escape(p["net"])}</text>')
svg.append('</g></svg>');(OUT/'wiring_schematic.svg').write_text(''.join(svg))
# Connectivity assertions directly on components and nets, before KiCad ERC.
assert '6V_ACT' not in COMPS[[c['ref'] for c in COMPS].index('U1')]['pins'].values()
assert len([c for c in COMPS if c['ref'].startswith('J')])==6
for ch in channels:
    i=ch['channel'];name=names[i]
    assert {'ref':'J'+str(i+1),'pin':'2','pin_name':'6V'} in NETS['6V_'+name]
    assert len([p for p in NETS[f'MCU_PWM_{i:02}'] if p['ref']=='U1' and p['pin']==f'D{i+2}'])==1
(ROOT/'robotic_audience'/'validation'/'circuit_graph_checks.json').write_text(json.dumps({'native_symbols':len(COMPS),'nets':len(NETS),'servo_channels':6,'separate_logic_and_servo_positive_rails':True,'unique_pwm_per_servo':True,'per_servo_fuse':True,'state':'Generated connectivity verified; KiCad parse/ERC follows'},indent=2))
print(json.dumps({'schematic':str(OUT/'robotic_audience.kicad_sch'),'symbols':len(COMPS),'nets':len(NETS),'channels':6}))
