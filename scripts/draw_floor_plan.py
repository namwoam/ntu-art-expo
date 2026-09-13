"""Create the measured vector floor-plan sheet, using Blender world coordinates."""
from pathlib import Path
from html import escape

ROOT=Path(__file__).resolve().parents[1]
parts=['''<svg xmlns="http://www.w3.org/2000/svg" width="1600" height="1120" viewBox="0 0 1600 1120">
<defs><marker id="arrow" markerWidth="8" markerHeight="8" refX="4" refY="4" orient="auto-start-reverse"><path d="M8 4 0 0 0 8Z" fill="#505a58"/></marker><pattern id="hatch" width="8" height="8" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><line x1="0" y1="0" x2="0" y2="8" stroke="#d5d5cb" stroke-width="2"/></pattern></defs>
<rect width="1600" height="1120" fill="#f4f1e9"/>
<g font-family="Arial,Helvetica,sans-serif" fill="#263732">
<text x="80" y="91" font-size="46" letter-spacing="11">AFTERIMAGE</text>
<text x="82" y="128" font-size="14" letter-spacing="3">TWO OBSERVERS / ELEVEN CHANNELS</text>
<text x="1518" y="89" text-anchor="end" font-size="15" letter-spacing="2">EXHIBITION LAYOUT</text>
<text x="1518" y="124" text-anchor="end" font-size="13">01 / PLAN     ·     Dimensions in millimetres</text>
<line x1="80" y1="154" x2="1520" y2="154" stroke="#b7beb5"/>
''']

def X(x):return 245+(x+1.4)*270
def Y(y):return 270+(1.2-y)*270
def rect(x,y,w,h,fill,stroke='none',rx=0,extra=''):
    parts.append(f'<rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" rx="{rx}" fill="{fill}" stroke="{stroke}" {extra}/>')
def txt(x,y,s,size=14,fill='#263732',extra=''):
    parts.append(f'<text x="{x:.2f}" y="{y:.2f}" font-size="{size}" fill="{fill}" {extra}>{escape(s)}</text>')
def line(x1,y1,x2,y2,color='#53615a',extra=''):
    parts.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" {extra}/>')
def circle(x,y,r,fill,stroke='none'):
    parts.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{fill}" stroke="{stroke}"/>')
def dim(x1,y1,x2,y2,label,tx,ty):
    line(x1,y1,x2,y2,extra='marker-start="url(#arrow)" marker-end="url(#arrow)"')
    txt(tx,ty,label,16,extra='text-anchor="middle"')

# Clear room and sectioned wall construction.
rect(X(-1.4),Y(1.2),2.8*270,2.4*270,'#e6e4db','#53615a')
rect(X(-1.56),Y(1.36),3.12*270,.16*270,'url(#hatch)','#53615a')
rect(X(-1.56),Y(1.2),.16*270,2.4*270,'url(#hatch)','#53615a')
rect(X(1.4),Y(1.2),.16*270,2.4*270,'url(#hatch)','#53615a')
for x in [-.7,0,.7]:line(X(x),Y(1.2),X(x),Y(-1.2),'#d1d2c9')
for y in [-.4,.4]:line(X(-1.4),Y(y),X(1.4),Y(y),'#d1d2c9')

# Projection zone for the vertically staggered equipment bank.
rect(X(-1.29),Y(1.13),2.58*270,.73*270,'#a9bfbc','#65827e',8,extra='fill-opacity=".36" stroke-dasharray="6 5"')
txt(X(0),Y(.58),'SCREEN + SIGNAL APPARATUS',14,extra='text-anchor="middle" letter-spacing="1.6"')
txt(X(0),Y(.47),'Projected equipment zone · mixed mounting heights',11,extra='text-anchor="middle"')
line(X(-1.28),Y(.93),X(1.28),Y(.93),'#6e8883',extra='stroke-width="6"')
for i,x in enumerate([-1.12,-.62,0,.6,1.12],1):
    circle(X(x),Y(.875),.068*270,'#f4f1e9','#526b66')
    circle(X(x),Y(.875),5,'#526b66')
    txt(X(x),Y(.875)+38,f'P{i}',10,extra='text-anchor="middle"')
for x,y in [(-1.14,.58),(.98,.9)]:
    rect(X(x-.1325),Y(y+.1575),.265*270,.315*270,'#c5c5b9','#64716a',3)
    txt(X(x),Y(y)+4,'S',13,extra='text-anchor="middle"')
rect(X(-1.28),Y(1.175),2.56*270,.13*270,'#344b44',rx=3)

# Measured paired cinema seating. Backrests are toward the entrance.
for i,cx in enumerate([-.21,.41],1):
    rect(X(cx-.269),Y(-.29),.538*270,.62*270,'#253a33',rx=22)
    rect(X(cx-.251),Y(-.305),.502*270,.48*270,'#8c303e',rx=20)
    rect(X(cx-.267),Y(-.82),.534*270,.116*270,'#722633',rx=14)
    txt(X(cx),Y(-.83)+21,f'A {i:02}',14,'#f3dbc0',extra='text-anchor="middle"')
    line(X(cx),Y(-.49),X(cx),Y(-.20),'#8c303e',extra='stroke-width="1.5" marker-end="url(#arrow)"')
for x in [-.52,.10,.72]:
    rect(X(x-.052),Y(-.425),.104*270,.41*270,'#263b34',rx=10)
    circle(X(x),Y(-.38),.056*270,'#263b34')
    circle(X(x),Y(-.38),.043*270,'#b8bbae','#263b34')

# Primary dimensions, measured row envelope and side clearances.
for x in [-1.4,1.4]:line(X(x),Y(1.2)-5,X(x),202,'#89978d')
dim(X(-1.4),213,X(1.4),213,'2 800',X(0),201)
for y in [-1.2,1.2]:line(147,Y(y),X(-1.4)-4,Y(y),'#89978d')
line(158,Y(1.2),158,Y(-1.2),extra='marker-start="url(#arrow)" marker-end="url(#arrow)"')
txt(141,(Y(1.2)+Y(-1.2))/2,'2 400',16,extra=f'text-anchor="middle" transform="rotate(-90 141 {(Y(1.2)+Y(-1.2))/2})"')
dim(X(-.5775),Y(-1.035),X(.7775),Y(-1.035),'1 355',X(.10),Y(-1.035)-10)
dim(X(-1.4)+3,Y(-.53),X(-.5775)-3,Y(-.53),'≈ 823',X(-.99),Y(-.53)-12)
dim(X(.7775)+3,Y(-.53),X(1.4)-3,Y(-.53),'≈ 623',X(1.09),Y(-.53)-12)
line(X(-1.4),Y(-1.2),X(1.4),Y(-1.2),'#8c303e',extra='stroke-width="2" stroke-dasharray="9 6"')
txt(X(0),Y(-1.2)+39,'OPEN ENTRY / CUTAWAY FRONT',13,extra='text-anchor="middle" letter-spacing="2"')

# Side notes; no invented construction or compliance claims.
line(1112,205,1112,953,'#b7beb5')
txt(1160,238,'01  /  ROOM',16,extra='letter-spacing="2"')
for j,s in enumerate(['Clear interior: 2.8 × 2.4 m','Clear height: 2.8 m','Floor area: 6.72 m²','Front open for entry']):txt(1160,278+j*28,s,16)
txt(1160,432,'02  /  SEATING',16,extra='letter-spacing="2"')
for j,s in enumerate(['Two cinema seats, side by side','620 mm centre-to-centre','Measured row width: 1 355 mm','Row depth: approximately 665 mm','Both seats face the screens']):txt(1160,472+j*28,s,16)
txt(1160,653,'03  /  APPARATUS',16,extra='letter-spacing="2"')
for j,s in enumerate(['11 mixed-format screens','5 floor-mounted support poles','2 observation cameras','4 concrete speaker enclosures','Exposed signal and power wiring']):txt(1160,693+j*28,s,16)
txt(1160,879,'SPATIAL DESIGN REFERENCE',12,extra='letter-spacing="1.5"')
txt(1160,906,'Equipment zone is a plan projection.',13)
txt(1160,929,'Read with the editable Blender model.',13)
line(80,1011,1520,1011,'#b7beb5')
txt(80,1050,'AFTERIMAGE   /   NTU ART EXPO',13,extra='letter-spacing="2"')
txt(1520,1050,'INTERIOR DIMENSIONS FROM SPEC.TXT   ·   SEATING REVISION: TWO CINEMA SEATS',11,extra='text-anchor="end" letter-spacing="1"')
parts.append('</g></svg>')
(ROOT/'docs/floor_plan.svg').write_text('\n'.join(parts))
print(ROOT/'docs/floor_plan.svg')
