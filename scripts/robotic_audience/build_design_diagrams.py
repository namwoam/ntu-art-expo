"""Vector construction references; dimensions refer to the confirmed brief."""
from pathlib import Path
from html import escape
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'robotic_audience/design'
def start(w,h,title,subtitle):
    return [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">',
            '<rect width="100%" height="100%" fill="#f6f4ee"/>',
            '<defs><marker id="a" markerWidth="8" markerHeight="8" refX="4" refY="4" orient="auto-start-reverse"><path d="M8,4 L0,0 L0,8Z" fill="#a7491a"/></marker></defs>',
            '<style>text{font-family:Arial,sans-serif;fill:#282822} .small{font-size:15px} .dim{stroke:#a7491a;stroke-width:1.5;marker-start:url(#a);marker-end:url(#a)}</style>',
            f'<text x="55" y="60" font-size="29" font-weight="bold">{escape(title)}</text>',
            f'<text x="55" y="91" font-size="16">{escape(subtitle)}</text>']
def label(svg,x,y,t,size=16,anchor='start'):
    svg.append(f'<text x="{x}" y="{y}" font-size="{size}" text-anchor="{anchor}">{escape(t)}</text>')
def line(svg,x1,y1,x2,y2,color='#282822',width=2,extra=''):
    svg.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" stroke-width="{width}" {extra}/>')
def rect(svg,x,y,w,h,fill='#ddd8cb',stroke='#282822',r=0):
    svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}" stroke="{stroke}" stroke-width="2"/>')
def save(svg,name): (OUT/name).write_text('\n'.join(svg+['</svg>']))

s=start(1150,930,'ROBOTIC AUDIENCE / FLOOR PLAN','Primary three-robot arrangement · metres · revision 1.7 · 12 September 2026')
# 200 drawing pixels = 1 metre. +Y is toward the podium (top of drawing).
def p(x,y):return 420+200*x,480-200*y
rect(s,120,180,600,600,'#e9e4d8','#b9b3a6')
line(s,420,180,720,180,width=11);line(s,720,180,720,780,width=11);line(s,120,480,120,780,width=11)
for delta in [-3,3]:
    line(s,120+delta,180,120+delta,480,'#b57947',2)
    line(s,120,180+delta,420,180+delta,'#b57947',2)
line(s,120,140,420,140,extra='class="dim"');label(s,270,129,'1.50 m clear',17,'middle')
line(s,80,180,80,480,extra='class="dim"');label(s,65,340,'1.50 m',16,'end')
line(s,120,830,720,830,extra='class="dim"');label(s,420,859,'3.00 m internal',17,'middle')
line(s,758,180,758,780,extra='class="dim"');s.append('<text transform="translate(785,480) rotate(-90)" font-size="17" text-anchor="middle">3.00 m internal</text>')
label(s,410,810,'OPEN ENTRANCE / −Y',17,'middle')
# Existing right-side cable trunk and low cover terminate at the podium cavity.
line(s,*p(.98,-1.2),*p(.98,1.05),'#8f806b',3)
line(s,*p(.98,1.05),*p(-.17,1.05),'#8f806b',3)
for name,x,y,yaw,standing in [('A01',0,-1.04,14,True),('A02',-.61,-.30,-11,False),('B01',.61,-.30,7,False)]:
    xx,yy=p(x,y)
    s.append(f'<g transform="translate({xx},{yy}) rotate({-yaw})">')
    rect(s,-48,-38,96,104,'#d4cabb','#6e675b',5)
    if not standing:rect(s,-44,25,88,14,'#817866','#38362f',2)
    rect(s,-30,-20,60,52,'#3c3832','#26241f',8)
    s.append('<circle cx="0" cy="2" r="15" fill="#c5926a" stroke="#282822" stroke-width="2"/>')
    line(s,0,-26,0,-57,'#a7491a',2,'marker-end="url(#a)"');s.append('</g>')
    label(s,xx,yy+93,name+' / '+('standing' if standing else 'seated'),15,'middle')
xx,yy=p(-.17,1.045);rect(s,xx-65,yy-30,130,60,'#b9ab98','#282822',3)
label(s,xx,yy+5,'PODIUM',14,'middle')
xx,yy=p(-.17,1.35);s.append(f'<circle cx="{xx}" cy="{yy}" r="23" fill="#bdac93" stroke="#282822" stroke-width="2"/>')
label(s,xx,yy-32,'Participant',15,'middle')
label(s,420,393,'OPEN PARTICIPANT AREA',16,'middle')
for i,t in enumerate(['ROOM / MATERIALS','3.00 m ceiling height','Clear L: 1.50 + 1.50 m','Nominal 6 mm clear infill','Other exterior faces: white','Interior: charcoal / orange','','RETAINED ELEMENTS','Overhead segmented light','Bowed ribs at right wall','Operator podium + microphone','','REMOVED','Curtains and side light bar','Floor and background rings','Freestanding floor control box','','Drawing shows static footprints.','Motion bounds: validation JSON.','Check actual site access and','fabricated assemblies separately.']):
    label(s,830,185+i*29,t,16 if i in [0,7,12] else 15)
label(s,55,906,'Top view · floor footprints are schematic · do not scale for manufacturing; use the dimensioned native scene.',14)
save(s,'floor_plan.svg')

s=start(1200,950,'SHOULDER / FIXED CLAP GEOMETRY','Prototype assembly reference · dimensions in mm unless marked · no powered elbow or wrist')
label(s,55,150,'AXIS ASSEMBLY / ORDER OF COMPONENTS',19)
line(s,70,292,1100,292,'#a7491a',2,'stroke-dasharray="9 6"')
for x,w,h,t,fill in [(95,78,130,'P01 carrier','#d4cabb'),(215,115,88,'Servo','#34322c'),(375,28,84,'Metal horn','#a7a397'),(470,72,145,'P02 bridge','#d4cabb'),(585,34,64,'608 bearing','#a7a397'),(725,90,118,'P03 hub','#d4cabb'),(890,175,55,'Upper arm','#b58e6b')]:
    rect(s,x,292-h/2,w,h,fill,'#282822',3)
    label(s,x+w/2,405,t,15,'middle')
line(s,385,292,803,292,'#6a6459',9)
label(s,605,455,'Purchased 8 mm steel axle; bearing carries the arm bending load.',17,'middle')
label(s,605,482,'Measure shaft offset, spacer lengths and horn adapter before printing the batch.',16,'middle')
label(s,55,555,'NEUTRAL PLAN / FIXED INWARD ELBOWS',19)
# Diagrammatic neutral arms: explicit labels prevent confusing visual scale with drill dimensions.
line(s,155,795,155,645,'#826e57',13);line(s,155,645,330,600,'#826e57',13)
line(s,505,795,505,645,'#826e57',13);line(s,505,645,330,600,'#826e57',13)
for x,y in [(155,795),(505,795),(155,645),(505,645)]:
    s.append(f'<circle cx="{x}" cy="{y}" r="12" fill="#a7491a"/>')
label(s,125,738,'300',16,'end');label(s,195,610,'300',16)
label(s,330,850,'Shoulder axis separation: 496',17,'middle')
label(s,330,878,'P04: 55.758° fixed inward cant',16,'middle')
label(s,660,555,'CONTROL / PHYSICAL ELEVATION',19)
for i,t in enumerate(['Physical elevation = 2 × control − 90°','Control 5…85 → elevation −80°…+80°','','Right rest: 12 → −66°','Left park: 6 → −78°','Clap open: R 54 / L 36 → +18° / −18°','Clap close: R 45.95 / L 44.05 → ±1.9°','','P09 reverses the fixed elbow cant at the wrist.','The two gloves share a 468.808 mm wrist arc.','Glove padding and contact angles need a bench test.']):
    label(s,660,592+i*27,t,16)
label(s,55,931,'Schematic assembly order, not a shop drawing. Consult print_manifest.json and BUILD_NOTES.md for fits and limitations.',14)
save(s,'mechanism_layout.svg')
print('Wrote floor_plan.svg and mechanism_layout.svg')
