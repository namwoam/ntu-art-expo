# -*- coding: utf-8 -*-
"""Shop drawings for the NT$10,000 physical build.

Separate from build_design_diagrams.py, which documents the Blender art
proposal. These four sheets carry the corrected geometry agreed for
fabrication: 1.35 m standing shoulder, STS3215 bus servos, twin 608
bearings with an Oldham coupling, and the counterbalance spring.

Dimensions are millimetres unless marked. Run with plain CPython.
"""
from pathlib import Path
from html import escape
from math import asin, sin, cos, radians, degrees

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'robotic_audience' / 'fabrication'
OUT.mkdir(parents=True, exist_ok=True)

# ---------------------------------------------------------------- invariants
L_UPPER = L_FORE = 300.0
X_SHOULDER = 248.0
FOLD_DEG = degrees(asin(X_SHOULDER / L_FORE))            # 55.758
R_SAGITTAL = L_UPPER + L_FORE * cos(radians(FOLD_DEG))   # 468.808
H_SHOULDER_STAND = 1350.0      # corrected from 1470 (165 cm subject)
H_SHOULDER_SEAT = 1040.0
SEAT_H = 450.0
Z_HAND_FLOOR = H_SHOULDER_SEAT - R_SAGITTAL              # 571.2, -90 deg limit
EVA_MM = 10.0
SERVO = (45.2, 24.7, 35.0)                               # Feetech STS3215
SPRING_K = 173.0                                         # N/m
SPRING_A = SPRING_B = 85.0                               # anchor / arm offsets

REST_R, REST_L = 12.0, 6.0
OPEN_R, OPEN_L = 54.0, 36.0
CLOSE_R, CLOSE_L = 45.95, 44.05
RAISE_R = 80.0

assert abs(L_FORE * sin(radians(FOLD_DEG)) - X_SHOULDER) < 0.01
assert abs(R_SAGITTAL - 468.808) < 0.01
assert abs(Z_HAND_FLOOR - 571.192) < 0.01

def elev(control):
    """Brief 15.2 / MotionCore.h: physical shoulder elevation in degrees."""
    return 2.0 * control - 90.0

assert elev(5) == -80 and elev(85) == 80

# ------------------------------------------------------------------- helpers
def start(w, h, title, subtitle, sheet):
    return [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">',
            '<rect width="100%" height="100%" fill="#f6f4ee"/>',
            '<defs><marker id="a" markerWidth="8" markerHeight="8" refX="4" refY="4" orient="auto-start-reverse">'
            '<path d="M8,4 L0,0 L0,8Z" fill="#a7491a"/></marker></defs>',
            '<style>text{font-family:Arial,sans-serif;fill:#282822} .dim{stroke:#a7491a;stroke-width:1.4;'
            'marker-start:url(#a);marker-end:url(#a)} .ctr{stroke:#a7491a;stroke-width:1;stroke-dasharray:12 4 3 4}</style>',
            f'<text x="55" y="58" font-size="27" font-weight="bold">{escape(title)}</text>',
            f'<text x="55" y="86" font-size="15">{escape(subtitle)}</text>',
            f'<text x="{w-55}" y="58" font-size="20" font-weight="bold" text-anchor="end">{escape(sheet)}</text>',
            f'<line x1="55" y1="100" x2="{w-55}" y2="100" stroke="#282822" stroke-width="2"/>']

def label(svg, x, y, t, size=15, anchor='start', weight='normal', fill='#282822'):
    svg.append(f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" text-anchor="{anchor}" '
               f'font-weight="{weight}" fill="{fill}">{escape(t)}</text>')

def line(svg, x1, y1, x2, y2, color='#282822', width=2, extra=''):
    svg.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" '
               f'stroke="{color}" stroke-width="{width}" {extra}/>')

def rect(svg, x, y, w, h, fill='#ddd8cb', stroke='#282822', r=0, width=2):
    svg.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{r}" '
               f'fill="{fill}" stroke="{stroke}" stroke-width="{width}"/>')

def circle(svg, x, y, r, fill='#c5926a', stroke='#282822', width=2):
    svg.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.1f}" fill="{fill}" '
               f'stroke="{stroke}" stroke-width="{width}"/>')

def dimv(svg, x, y1, y2, text, side='left', off=0):
    """Vertical dimension with witness-free arrow line and rotated caption."""
    line(svg, x, y1, x, y2, extra='class="dim"')
    ym = (y1 + y2) / 2
    svg.append(f'<text transform="translate({x + (off or (-7 if side=="left" else 7)):.1f},{ym:.1f}) rotate(-90)" '
               f'font-size="14" text-anchor="middle" fill="#a7491a">{escape(text)}</text>')

def dimh(svg, y, x1, x2, text, above=True):
    line(svg, x1, y, x2, y, extra='class="dim"')
    label(svg, (x1 + x2) / 2, y - 7 if above else y + 17, text, 14, 'middle', fill='#a7491a')

def notes(svg, x, y, rows, lead=23, size=14):
    for i, t in enumerate(rows):
        bold = t.endswith(':') or (t.isupper() and t.strip())
        label(svg, x, y + i * lead, t, size + (1 if bold else 0), weight='bold' if bold else 'normal')
    return y + len(rows) * lead

def save(svg, name):
    body = '\n'.join(svg + ['</svg>'])
    (OUT / name).write_text(body, encoding='utf-8')
    return name

# --------------------------------------------------------------- kinematics
def arm_front(sz, control, side):
    """Front view (X horizontal, Z up). Upper arm holds X; forearm folds to X=0."""
    e = radians(elev(control))
    return ((side * X_SHOULDER, sz),
            (side * X_SHOULDER, sz + L_UPPER * sin(e)),
            (0.0, sz + R_SAGITTAL * sin(e)))

def arm_side(sz, control):
    """Side view (Y horizontal toward podium, Z up). Straight radial linkage."""
    e = radians(elev(control))
    return ((0.0, sz),
            (L_UPPER * cos(e), sz + L_UPPER * sin(e)),
            (R_SAGITTAL * cos(e), sz + R_SAGITTAL * sin(e)))

# =========================================================== SHEET 1 of 4
S = 0.30                      # drawing px per mm
GND = 960.0

def fx(mm, cx):  return cx + mm * S
def fz(mm):      return GND - mm * S

def draw_arms(svg, cx, sz, cr, cl, color='#826e57', w=9, glove='#efe9dd'):
    for side, ctl in ((1, cr), (-1, cl)):
        (sx, s_z), (ex, e_z), (wx, w_z) = arm_front(sz, ctl, side)
        line(svg, fx(sx, cx), fz(s_z), fx(ex, cx), fz(e_z), color, w)
        line(svg, fx(ex, cx), fz(e_z), fx(wx, cx), fz(w_z), color, w)
        circle(svg, fx(sx, cx), fz(s_z), 6, '#a7491a')
        circle(svg, fx(ex, cx), fz(e_z), 4.5, '#6a6459')
        circle(svg, fx(wx, cx), fz(w_z), 7, glove)

s = start(1480, 1120, 'GENERAL ARRANGEMENT / THREE ROBOTIC AUDIENCE MEMBERS',
          'Physical build revision A · 165 cm subject · mm unless marked · standing shoulder corrected 1470 to 1350',
          'SHEET 1/4')

# ---- standing A01 -------------------------------------------------------
CX = 270.0
label(s, CX, 132, 'A01  STANDING  (front elevation)', 17, 'middle', 'bold')
line(s, CX, 150, CX, GND + 18, extra='class="ctr"')
rect(s, fx(-300, CX), fz(40), 600 * S, 40 * S, '#8b8578', '#282822', 2)       # ballast base
rect(s, fx(-10, CX), fz(H_SHOULDER_STAND), 20 * S, (H_SHOULDER_STAND - 40) * S, '#b9b3a6')  # 2020 spine
rect(s, fx(-X_SHOULDER - 20, CX), fz(H_SHOULDER_STAND + 13), (2 * X_SHOULDER + 40) * S, 25 * S, '#d4cabb')
rect(s, fx(-85, CX), fz(1620), 170 * S, 220 * S, '#3c3832', '#26241f', 4)     # head
label(s, CX, fz(1510) + 4, 'HEAD', 11, 'middle', fill='#f6f4ee')
rect(s, fx(-190, CX), fz(190), 380 * S, 150 * S, '#6f6a5e', '#282822', 2)     # ballast mass, drawn last
label(s, CX, fz(95) + 5, 'BALLAST 15 kg', 11, 'middle', fill='#f6f4ee')
draw_arms(s, CX, H_SHOULDER_STAND, REST_R, REST_L)
line(s, fx(-330, CX), GND, fx(330, CX), GND, '#282822', 3)
dimv(s, fx(-330, CX) - 30, fz(H_SHOULDER_STAND), GND, '1350 = 165 cm shoulder')
dimv(s, fx(330, CX) + 32, fz(1620), GND, '1620 overall')
dimh(s, GND + 40, fx(-300, CX), fx(300, CX), '600 base')

# ---- seated A02 / B01 ---------------------------------------------------
CX2 = 640.0
label(s, CX2, 132, 'A02 / B01  SEATED  (front elevation)', 17, 'middle', 'bold')
line(s, CX2, 150, CX2, GND + 18, extra='class="ctr"')
rect(s, fx(-220, CX2), fz(SEAT_H), 440 * S, 60 * S, '#8b8578', '#282822', 2)  # seat
for lx in (-190, 150):                                                        # chair legs
    rect(s, fx(lx, CX2), fz(SEAT_H - 60), 40 * S, (SEAT_H - 60) * S, '#6f6a5e')
rect(s, fx(-220, CX2), fz(900), 40 * S, 450 * S, '#6f6a5e')                   # backrest post
rect(s, fx(-10, CX2), fz(H_SHOULDER_SEAT), 20 * S, (H_SHOULDER_SEAT - SEAT_H) * S, '#b9b3a6')
rect(s, fx(-X_SHOULDER - 20, CX2), fz(H_SHOULDER_SEAT + 13), (2 * X_SHOULDER + 40) * S, 25 * S, '#d4cabb')
rect(s, fx(-85, CX2), fz(1310), 170 * S, 220 * S, '#3c3832', '#26241f', 4)
label(s, CX2, fz(1200) + 4, 'HEAD', 11, 'middle', fill='#f6f4ee')
# P12 thigh platform: structure top at the -90 deg hand floor, EVA lifts contact to left park
rect(s, fx(-230, CX2), fz(Z_HAND_FLOOR), 460 * S, 18 * S, '#9a9385', '#282822', 2)
rect(s, fx(-230, CX2), fz(Z_HAND_FLOOR + EVA_MM), 460 * S, EVA_MM * S, '#c9b9a0', '#282822', 1)
draw_arms(s, CX2, H_SHOULDER_SEAT, REST_R, REST_L)
line(s, fx(-330, CX2), GND, fx(330, CX2), GND, '#282822', 3)
dimv(s, fx(-330, CX2) - 30, fz(H_SHOULDER_SEAT), GND, '1040 = seated shoulder')
dimv(s, fx(330, CX2) + 32, fz(SEAT_H), GND, '450 seat')
dimv(s, fx(268, CX2), fz(Z_HAND_FLOOR + EVA_MM), fz(SEAT_H), '131 clear')
label(s, CX2, fz(Z_HAND_FLOOR) + 42, 'P12 + 10 mm EVA', 12, 'middle')


# ---- floor plan inset ---------------------------------------------------
PCX, PCY, PS = 1080.0, 835.0, 90.0
def pp(x, y): return PCX + x * PS, PCY - y * PS
label(s, 915, 690, 'FLOOR PLAN  (m, +Y toward podium)', 15, weight='bold')
rect(s, PCX - 1.5 * PS, PCY - 1.5 * PS, 3 * PS, 3 * PS, '#e9e4d8', '#b9b3a6')
line(s, *pp(-1.5, 1.5), *pp(1.5, 1.5), '#282822', 7)
line(s, *pp(1.5, 1.5), *pp(1.5, -1.5), '#282822', 7)
line(s, *pp(-1.5, 1.5), *pp(-1.5, 0), '#282822', 7)
for nm, x, y, stand in (('A01', 0, -1.04, True), ('A02', -.61, -.30, False), ('B01', .61, -.30, False)):
    ax, ay = pp(x, y)
    rect(s, ax - 22, ay - 16, 44, 36, '#d4cabb' if stand else '#c3bbab', '#6e675b', 4)
    circle(s, ax, ay + 2, 7)
    label(s, ax, ay + 34, nm, 11, 'middle')
ax, ay = pp(-.17, 1.045); rect(s, ax - 30, ay - 12, 60, 24, '#b9ab98', '#282822', 2)
label(s, ax, ay + 5, 'PODIUM', 9, 'middle')
label(s, PCX, pp(0, -1.5)[1] + 22, '3.00 m OPEN ENTRANCE', 12, 'middle')

# ---- notes --------------------------------------------------------------
notes(s, 900, 140, [
    'CORRECTED FOR THIS BUILD:',
    'Standing shoulder axis 1470 -> 1350.',
    '1470 implies a 180 cm subject; the seated',
    '1040 already matches 165 cm, so the two',
    'no longer disagree.',
    '',
    'HAND / SEAT CLEARANCE (defect 4):',
    'Lowest reachable hand, -90 deg hard limit,',
    'Z = 1040 - 468.808 = 571.2.',
    'Seat is 450, so the hand never reaches it.',
    'P12 structure top sits at 571; 10 mm EVA',
    'lifts the contact face to 581, which is',
    'exactly the left park height (control 6,',
    '-78 deg). The right arm rests at 612 and',
    'keeps 31 mm for the idle breathing motion.',
    '',
    'ARMS SHOWN AT REST:',
    'Right control 12 = -66 deg.',
    'Left park control 6 = -78 deg.',
    '',
    'The upper arm points forward, so it appears',
    'vertical here. The forearm carries the whole',
    '248 inward offset. See sheet 2 for true shape.',
])
label(s, 55, 1085, 'Prototype design. Structural load, tipping, electrical construction and site safety are not certified by this drawing.', 13)
print('wrote', save(s, 'sheet1_general_arrangement.svg'))

# =========================================================== SHEET 2 of 4
def polyarc(svg, cx, cy, r, a0, a1, color='#a7491a', width=1.6, dash='6 5', n=90):
    pts = []
    for i in range(n + 1):
        a = radians(a0 + (a1 - a0) * i / n)
        pts.append(f'{cx + r * cos(a):.1f},{cy - r * sin(a):.1f}')
    svg.append(f'<polyline points="{" ".join(pts)}" fill="none" stroke="{color}" '
               f'stroke-width="{width}" stroke-dasharray="{dash}"/>')

def ray(svg, cx, cy, r0, r1, deg, color, width, label_txt=None, lsize=12):
    a = radians(deg)
    x0, y0 = cx + r0 * cos(a), cy - r0 * sin(a)
    x1, y1 = cx + r1 * cos(a), cy - r1 * sin(a)
    line(svg, x0, y0, x1, y1, color, width)
    if label_txt:
        label(svg, cx + (r1 + 14) * cos(a), cy - (r1 + 14) * sin(a) + 4, label_txt, lsize, fill=color)

s = start(1480, 1220, 'ARM MECHANISM / SINGLE-AXIS SHOULDER WITH FIXED INWARD FOLD',
          'One servo per arm drives both the wave and the clap · mm unless marked · Feetech STS3215 bus servo',
          'SHEET 2/4')
S2 = 0.55

# ---- panel A: front view at rest ---------------------------------------
AX, AZ = 280.0, 210.0
def ax_(mm): return AX + mm * S2
def az_(mm): return AZ - mm * S2
label(s, 90, 132, 'A · FRONT VIEW, ARMS AT REST', 16, weight='bold')
line(s, AX, 165, AX, 470, extra='class="ctr"')
rect(s, ax_(-X_SHOULDER - 22), az_(14), (2 * X_SHOULDER + 44) * S2, 26 * S2, '#d4cabb')
label(s, ax_(0), az_(34), '2020 shoulder crossbar, 536 long', 11, 'middle')
for side, ctl, nm in ((1, REST_R, 'R rest 12'), (-1, REST_L, 'L park 6')):
    (sx, sz), (ex, ez), (wx, wz) = arm_front(0.0, ctl, side)
    line(s, ax_(sx), az_(sz), ax_(ex), az_(ez), '#826e57', 10)
    line(s, ax_(ex), az_(ez), ax_(wx), az_(wz), '#9c8466', 10)
    circle(s, ax_(sx), az_(sz), 6, '#a7491a')
    circle(s, ax_(ex), az_(ez), 5, '#6a6459')
    circle(s, ax_(wx), az_(wz), 8, '#efe9dd')
    label(s, ax_(sx) + (16 if side > 0 else -16), az_(sz) - 12, nm, 11, 'start' if side > 0 else 'end')
dimh(s, az_(-500), ax_(-X_SHOULDER), ax_(0), '248', False)
dimh(s, az_(-500), ax_(0), ax_(X_SHOULDER), '248', False)
label(s, AX, az_(-560), 'Both palms land on X = 0', 13, 'middle', 'bold')

# ---- panel B: true shape of the fixed fold ------------------------------
label(s, 90, 640, 'B · FIXED FOLD, TRUE SHAPE', 16, weight='bold')
EB = (280.0, 700.0)
SH = (EB[0] - L_UPPER * S2, EB[1])
WR = (EB[0] + L_FORE * cos(radians(FOLD_DEG)) * S2, EB[1] + L_FORE * sin(radians(FOLD_DEG)) * S2)
line(s, SH[0], SH[1], EB[0], EB[1], '#826e57', 10)
line(s, EB[0], EB[1], WR[0], WR[1], '#9c8466', 10)
line(s, EB[0], EB[1], WR[0], EB[1], '#8b8578', 1.4, 'stroke-dasharray="6 4"')
line(s, WR[0], EB[1], WR[0], WR[1], '#8b8578', 1.4, 'stroke-dasharray="6 4"')
circle(s, SH[0], SH[1], 6, '#a7491a'); circle(s, EB[0], EB[1], 5, '#6a6459'); circle(s, *WR, 8, '#efe9dd')
polyarc(s, EB[0], EB[1], 46, 0, -FOLD_DEG, '#a7491a', 1.4, '5 4', 40)
label(s, EB[0] + 56, EB[1] + 26, '55.758°', 13, fill='#a7491a')
label(s, (SH[0] + EB[0]) / 2, EB[1] - 14, '300 upper', 12, 'middle')
label(s, (EB[0] + WR[0]) / 2 - 14, (EB[1] + WR[1]) / 2 + 4, '300 forearm', 12, 'end')
dimh(s, EB[1] - 40, EB[0], WR[0], '168.808 along axis')
dimv(s, WR[0] + 34, EB[1], WR[1], '248 across')
notes(s, 90, 878, [
    'fold = asin(248 / 300) = 55.758°   ·   R = 300 + 300·cos(fold) = 468.808',
    'The fold is out of the swing plane, so the 248 inward offset is',
    'identical at every elevation — rotation about X never changes arm X.',
], 22, 13)

# ---- panel C: swing arc -------------------------------------------------
label(s, 520, 132, 'C · SIDE VIEW, SWING ARC ABOUT LOCAL X', 16, weight='bold')
PX, PY = 620.0, 420.0
RU, RW = L_UPPER * S2, R_SAGITTAL * S2
polyarc(s, PX, PY, RW, -90, 85)
line(s, PX - 40, PY, PX + RW + 60, PY, '#a7491a', 1, 'stroke-dasharray="12 4 3 4"')
label(s, PX + 150, PY + 20, '0° datum', 12, fill='#a7491a')
for deg, col, wid, txt in ((elev(RAISE_R), '#2f6b4f', 7, 'RAISE  80 → +70°'),
                           (elev(OPEN_R), '#a7491a', 5, 'CLAP open 54 → +18°'),
                           (elev(CLOSE_R), '#8a3d16', 5, 'CLAP close 45.95 → +1.9°'),
                           (elev(REST_R), '#826e57', 7, 'REST 12 → −66°'),
                           (elev(REST_L), '#5d5145', 5, 'PARK 6 → −78°'),
                           (-90, '#b9b3a6', 2, None)):
    ray(s, PX, PY, 0, RW, deg, col, wid, txt)
label(s, PX - 14, PY + RW + 20, 'hard limit −90°', 12, 'end', fill='#b9b3a6')
circle(s, PX, PY, 8, '#a7491a')
circle(s, PX + RU * cos(radians(elev(REST_R))), PY - RU * sin(radians(elev(REST_R))), 6, '#6a6459')
label(s, PX - 46, PY - 14, 'shoulder', 12, 'end')
label(s, 520, 734, 'Elbow at 300; wrist at 468.808 on the same ray — straight in this view.', 13)
label(s, 520, 756, 'Palms meet when both arms reach ±1.9°; the 0.066 mm digital', 13)
label(s, 520, 778, 'clearance is a pose marker, not a production tolerance.', 13)

# ---- panel D: control scale --------------------------------------------
label(s, 1050, 132, 'D · CONTROL SCALE', 16, weight='bold')
label(s, 1050, 162, 'elevation = 2 × control − 90', 14, weight='bold', fill='#a7491a')
rect(s, 1050, 178, 380, 26, '#ded8ca', '#282822', 0, 1)
for cx_, t in ((1062, 'ACTION'), (1225, 'CONTROL'), (1330, 'ELEVATION')):
    label(s, cx_, 196, t, 12, weight='bold')
for i, (a, c, e) in enumerate([('Right rest', '12', '−66°'), ('Left park', '6', '−78°'),
                               ('Raise (wave)', '76 … 84', '+62 … +78°'),
                               ('Clap open R / L', '54 / 36', '+18 / −18°'),
                               ('Clap close R / L', '45.95 / 44.05', '+1.9 / −1.9°'),
                               ('Software clamp', '5 … 85', '−80 … +80°'),
                               ('Hard limit', '0 / 88', '−90 / +86°')]):
    y = 204 + i * 27
    rect(s, 1050, y, 380, 27, '#f2eee4' if i % 2 else '#e9e4d8', '#c9c3b5', 0, 1)
    label(s, 1062, y + 18, a, 12)
    label(s, 1225, y + 18, c, 12)
    label(s, 1330, y + 18, e, 12)
notes(s, 1050, 421, [
    'SERVO — Feetech STS3215:',
    '45.2 × 24.7 × 35, 55 g, 12 V',
    '30 kg·cm stall, 0.222 s/60° no load',
    '1 Mbps half-duplex TTL bus, 12-bit encoder',
    '',
    'Carrier window is 45.4 × 24.9 (0.2 clearance).',
    'The old 41 × 21 window fits a DS3218 only.',
    '',
    'CLAP is the torque case, not the raise: both',
    'arms hold near horizontal ~2.3 s at full gravity',
    'moment; HOLD at +80° is nearly unloaded.',
], 22, 13)

# ---- panel E: counterbalance -------------------------------------------
label(s, 1050, 679, 'E · COUNTERBALANCE SPRING', 16, weight='bold')
SS = 0.9
PVX, PVY = 1120.0, 790.0
ANX, ANY = PVX, PVY - SPRING_A * SS
aa = radians(-40)
ATX, ATY = PVX + SPRING_B * SS * cos(aa), PVY - SPRING_B * SS * sin(aa)
line(s, PVX, PVY, PVX + 100 * cos(aa), PVY - 100 * sin(aa), '#826e57', 9)
line(s, PVX, PVY, ANX, ANY, '#b9b3a6', 3, 'stroke-dasharray="5 4"')
svgspring = []
for i in range(11):
    t0 = i / 10.0
    svgspring.append(f'{ANX + (ATX - ANX) * t0 + (7 if i % 2 else -7):.1f},{ANY + (ATY - ANY) * t0:.1f}')
s.append(f'<polyline points="{" ".join(svgspring)}" fill="none" stroke="#2f6b4f" stroke-width="2.5"/>')
circle(s, PVX, PVY, 7, '#a7491a'); circle(s, ANX, ANY, 5, '#2f6b4f'); circle(s, ATX, ATY, 5, '#2f6b4f')
label(s, ANX - 12, ANY - 10, 'anchor 85 above axis, on C12 post', 12, 'end')
label(s, ATX + 12, ATY + 16, 'b = 85 along arm', 12)
notes(s, 1050, 894, [
    'k·a·b = m·g·r  balances gravity at every angle',
    '173 × 0.085 × 0.085 = 1.250 N·m  ≈  m·g·r',
    'Mandatory, not optional: without it the servo',
    'holds ~14.7 kg·cm through the whole clap.',
], 21, 13)

# ---- panel F: assembly order -------------------------------------------
label(s, 90, 950, 'F · SHOULDER ASSEMBLY ORDER  (axis horizontal = robot local X)', 16, weight='bold')
AY = 1060.0
line(s, 120, AY, 1420, AY, '#a7491a', 1.2, 'stroke-dasharray="12 4 3 4"')
stack = [(70, 118, 'P01 carrier', '#d4cabb'), (100, 92, 'STS3215', '#34322c'),
         (26, 70, 'P10a hub', '#c2b49c'), (26, 84, 'P10b disc', '#e0d6c3'), (26, 70, 'P10c hub', '#c2b49c'),
         (30, 62, '608', '#a7a397'), (84, 110, 'P03 arm hub', '#d4cabb'), (30, 62, '608', '#a7a397'),
         (210, 34, 'Ø16×1 alu tube', '#b58e6b')]
x = 150.0
spans = {}
for w, h, nm, fill in stack:
    rect(s, x, AY - h / 2, w, h, fill, '#282822', 3)
    label(s, x + w / 2, AY + h / 2 + 22, nm, 12, 'middle',
          fill='#f6f4ee' if fill == '#34322c' else '#282822')
    spans[nm] = (x, x + w)
    x += w + 34
b0, b1 = spans['608'][0], spans['Ø16×1 alu tube'][0] - 34
rect(s, b0 - 12, AY - 132, (b1 - b0) + 24, 34, '#e9e4d8', '#282822', 3)
label(s, (b0 + b1) / 2, AY - 110, 'P02 twin-bearing housing', 13, 'middle')
line(s, b0 - 12, AY - 98, b0 - 12, AY - 36, '#282822', 1.4, 'stroke-dasharray="5 4"')
line(s, b1 + 12, AY - 98, b1 + 12, AY - 36, '#282822', 1.4, 'stroke-dasharray="5 4"')
dimh(s, AY - 152, b0, b1, 'bearing centres ≥ 30 apart')
line(s, spans['P10a hub'][0] - 8, AY, spans['Ø16×1 alu tube'][0], AY, '#6a6459', 7)
label(s, 150, 1176, 'Oldham coupling absorbs print-tolerance misalignment so the servo carries torque only; the twin 608 pair takes all arm bending.', 13)
print('wrote', save(s, 'sheet2_arm_mechanism.svg'))

# =========================================================== SHEET 3 of 4
EXT_KG_PER_M = 0.45           # 2020 T-slot, typical
BASE_W, BASE_D = 700.0, 600.0
BALLAST_KG = 15.0
SPINE_STAND = H_SHOULDER_STAND - 20.0     # sits on the 20 mm base frame
SPINE_SEAT = H_SHOULDER_SEAT - SEAT_H     # 590, the CLAUDE.md worked example
SPINE_GAP = 160.0                         # fore-aft spacing of the twin uprights

CUTS = [
    ('C1', '2020', BASE_W, 2, 0, 'Base frame, fore-aft rails'),
    ('C2', '2020', BASE_D - 40, 2, 0, 'Base frame, cross rails'),
    ('C3', '2020', SPINE_STAND, 2, 0, 'Twin uprights, 160 apart'),
    ('C4', '2020', SPINE_GAP - 40, 3, 0, 'Upright cross members'),
    ('C5', '2020', SPINE_SEAT, 0, 2, 'Seated twin uprights'),
    ('C6', '2020', SPINE_GAP - 40, 0, 2, 'Seated cross members'),
    ('C7', '2020', 320.0, 0, 1, 'Chair clamp rail'),
    ('C8', 'Ø16×1 alu tube', L_UPPER, 2, 2, 'Upper arm'),
    ('C9', 'Ø16×1 alu tube', L_FORE, 2, 2, 'Forearm'),
    ('C10', '2020', 2 * X_SHOULDER + 40, 1, 1, 'Shoulder crossbar, carries both shoulders'),
    ('C11', 'Ø8 shaft', 70.0, 2, 2, 'Shoulder axle'),
    ('C12', '2020', 120.0, 2, 2, 'Spring anchor post, above each shoulder'),
]
ext_len = sum(c[2] * (c[3] + 2 * c[4]) for c in CUTS if c[1] == '2020') / 1000.0
frame_kg = ext_len * EXT_KG_PER_M
# Standing robot mass and tipping resistance, computed rather than asserted.
stand_ext_kg = sum(c[2] * c[3] for c in CUTS if c[1] == '2020') / 1000.0 * EXT_KG_PER_M
stand_kg = stand_ext_kg + BALLAST_KG + 2 * 0.356 + 2 * 0.055 + 0.60
cog_h = (BALLAST_KG * 0.12 + (stand_kg - BALLAST_KG) * 0.80) / stand_kg
tip_N = stand_kg * 9.81 * (BASE_D / 2000.0) / (H_SHOULDER_STAND / 1000.0)

s = start(1480, 1180, 'FRAME, CUT LIST AND STANDING STABILITY',
          '2020 throughout the load path · arms are Ø16×1 aluminium tube · mm unless marked',
          'SHEET 3/4')
S3 = 0.32
GA, GB = 600.0, 1080.0        # ground lines: standing above, seated below

def az3(mm): return GA - mm * S3
def bz3(mm): return GB - mm * S3

def spine_pair(svg, cx, zf, top_mm, bot_mm, rungs):
    """Twin 2020 uprights seen face-on, with their cross members."""
    for dx in (-SPINE_GAP / 2, SPINE_GAP / 2):
        rect(svg, cx + dx * S3 - 10 * S3, zf(top_mm), 20 * S3, (top_mm - bot_mm) * S3,
             '#b9b3a6', '#282822', 0, 2)
    for zz in rungs:
        rect(svg, cx - SPINE_GAP / 2 * S3, zf(zz), SPINE_GAP * S3, 20 * S3, '#cfc9bb', '#282822', 0, 1.5)

# ---- A01 standing, front ------------------------------------------------
FCX = 200.0
label(s, 62, 132, 'A01 STANDING FRAME · front', 16, weight='bold')
rect(s, FCX - BASE_W / 2 * S3, az3(20), BASE_W * S3, 20 * S3, '#b9b3a6', '#282822', 0, 2)
spine_pair(s, FCX, az3, H_SHOULDER_STAND, 20.0, (320, 820, 1300))
rect(s, FCX - (X_SHOULDER + 20) * S3, az3(H_SHOULDER_STAND + 13), (2 * X_SHOULDER + 40) * S3, 25 * S3, '#d4cabb')
rect(s, FCX - 190 * S3, az3(200), 380 * S3, 160 * S3, '#6f6a5e', '#282822', 0, 2)
label(s, FCX, az3(112), 'BALLAST 15 kg', 11, 'middle', fill='#f6f4ee')
line(s, FCX - 130, GA, FCX + 130, GA, '#282822', 3)
dimv(s, FCX - BASE_W / 2 * S3 - 26, az3(H_SHOULDER_STAND), GA, '1350 shoulder')
dimh(s, GA + 40, FCX - BASE_W / 2 * S3, FCX + BASE_W / 2 * S3, '700 base width', False)
label(s, FCX + BASE_W / 2 * S3 + 14, az3(H_SHOULDER_STAND + 4), 'C10 shoulder crossbar', 11)

# ---- A01 standing, side -------------------------------------------------
SCX = 470.0
label(s, 380, 132, '· side, showing the 160 spine spacing', 16, weight='bold')
rect(s, SCX - BASE_D / 2 * S3, az3(20), BASE_D * S3, 20 * S3, '#b9b3a6', '#282822', 0, 2)
spine_pair(s, SCX, az3, H_SHOULDER_STAND, 20.0, (320, 820, 1300))
line(s, SCX - SPINE_GAP / 2 * S3, az3(320), SCX + SPINE_GAP / 2 * S3, az3(1300), '#8b8578', 4)
label(s, SCX + SPINE_GAP / 2 * S3 + 10, az3(780), 'diagonal brace', 11)
line(s, SCX - 120, GA, SCX + 120, GA, '#282822', 3)
dimh(s, GA + 40, SCX - BASE_D / 2 * S3, SCX + BASE_D / 2 * S3, '600 base depth', False)
dimh(s, az3(H_SHOULDER_STAND + 46), SCX - SPINE_GAP / 2 * S3, SCX + SPINE_GAP / 2 * S3, '160')

# ---- A02 / B01 seated, front --------------------------------------------
QCX = 200.0
label(s, 62, 706, 'A02 / B01 SEATED FRAME · front', 16, weight='bold')
rect(s, QCX - 220 * S3, bz3(SEAT_H), 440 * S3, 55 * S3, '#8b8578', '#282822', 0, 2)
for lx in (-195, 155):
    rect(s, QCX + lx * S3, bz3(SEAT_H - 55), 40 * S3, (SEAT_H - 55) * S3, '#6f6a5e', '#282822', 0, 1.5)
spine_pair(s, QCX, bz3, H_SHOULDER_SEAT, SEAT_H, (780,))
rect(s, QCX - (X_SHOULDER + 20) * S3, bz3(H_SHOULDER_SEAT + 13), (2 * X_SHOULDER + 40) * S3, 25 * S3, '#d4cabb')
rect(s, QCX - 230 * S3, bz3(Z_HAND_FLOOR), 460 * S3, 18 * S3, '#9a9385', '#282822', 0, 2)
line(s, QCX - 150, GB, QCX + 150, GB, '#282822', 3)
dimv(s, QCX - 220 * S3 - 26, bz3(H_SHOULDER_SEAT), bz3(SEAT_H), '590 spine')
dimv(s, QCX + 230 * S3 + 30, bz3(Z_HAND_FLOOR), GB, '571 P12 top')
label(s, QCX, GB + 26, 'salvaged chair, seat 450 AFF', 12, 'middle')

# ---- chair modification note --------------------------------------------
label(s, 380, 706, 'CHAIR MODIFICATION', 16, weight='bold')
notes(s, 380, 736, [
    'The seat itself is not cut. The original brief called',
    'for a 130 × 235 U recess so resting fingers could drop',
    'into it — but the hand stops 121 mm above the seat at',
    'every elevation, so that recess was never reachable.',
    '',
    'Instead, C7 clamps a 2020 rail across the chair frame',
    'and P12 carries the thigh platform at 571. Ten mm of',
    'EVA on top puts the contact face at 581, the left park',
    'height, so the parked glove touches padding rather',
    'than hanging in air.',
    '',
    'Reuse the recess opening, if the chair already has one,',
    'for cable egress only.',
], 22, 13)

# ---- cut list -----------------------------------------------------------
label(s, 780, 132, 'CUT LIST  (three robots: 1 standing + 2 seated)', 16, weight='bold')
COLS = ((790, 'REF'), (838, 'PROFILE'), (962, 'LEN'), (1032, 'A01'), (1078, 'SEAT'), (1136, 'TOTAL'), (1196, 'PURPOSE'))
rect(s, 780, 148, 650, 26, '#ded8ca', '#282822', 0, 1)
for cx_, t in COLS:
    label(s, cx_, 166, t, 11, weight='bold')
yy = 174
for i, (ref, prof, ln, qs, qt, note) in enumerate(CUTS):
    rect(s, 780, yy, 650, 25, '#f2eee4' if i % 2 else '#e9e4d8', '#c9c3b5', 0, 1)
    for cx_, t in zip([c[0] for c in COLS],
                      [ref, prof, f'{ln:.0f}', str(qs) if qs else '–', str(qt) if qt else '–',
                       str(qs + 2 * qt), note]):
        label(s, cx_, yy + 17, t, 11)
    yy += 25
label(s, 780, yy + 26, f'2020 extrusion required: {ext_len:.2f} m total  ({frame_kg:.1f} kg)', 14, weight='bold')
label(s, 780, yy + 48, 'Cut square, deburr, and tap or use T-nuts; no lathe or mill work anywhere in this list.', 12)

# ---- stability ----------------------------------------------------------
label(s, 780, yy + 92, 'STANDING STABILITY  (defect 6)', 16, weight='bold')
notes(s, 780, yy + 120, [
    f'Estimated standing mass  {stand_kg:.1f} kg  (ballast {BALLAST_KG:.0f} kg)',
    f'Centre of gravity height  {cog_h * 1000:.0f} mm',
    f'Base {BASE_W:.0f} × {BASE_D:.0f}; overturn resistance at the shoulder',
    f'F = m·g·(d/2)/h = {tip_N:.0f} N  ≈ {tip_N / 9.81:.1f} kgf',
    '',
    'THIS IS NOT ENOUGH ON ITS OWN.',
    'A casual shove exceeds it. Ballast cannot fix a',
    '1.35 m free-standing figure on a 0.6 m base —',
    'the fix is circulation, not mass:',
    '  · keep visitors 1.2 m clear of A01, or',
    '  · tether the frame to a wall or floor point.',
    '',
    'Lowering the shoulder from 1470 to 1350 improves',
    f'this by 9%; it does not make it safe unattended.',
], 22, 13)
label(s, 55, 1150, 'Concept dimensions for a one-evening exhibition run. Joint design, anchorage and load rating remain the fabricator’s responsibility.', 13)
print('wrote', save(s, 'sheet3_frame_and_cutlist.svg'))

# =========================================================== SHEET 4 of 4
ROBOTS = [('A01', 'standing', 'BUS-A'), ('A02', 'seated', 'BUS-B'), ('B01', 'seated', 'BUS-C')]

s = start(1480, 1180, 'ELECTRICAL / THREE INDEPENDENT BUS SEGMENTS',
          'One ATmega32U4 board per robot - Feetech STS3215 on 1 Mbps half-duplex TTL - motor power never enters a board',
          'SHEET 4/4')

# ---- panel A: power distribution ---------------------------------------
label(s, 90, 132, 'A - POWER DISTRIBUTION', 16, weight='bold')
rect(s, 100, 160, 150, 56, '#d4cabb', '#282822', 3)
label(s, 175, 184, 'AC MAINS', 12, 'middle')
label(s, 175, 202, 'in its own enclosure', 10, 'middle')
rect(s, 290, 160, 175, 56, '#b9ab98', '#282822', 3)
label(s, 377, 184, '12 V 15 A PSU', 12, 'middle', 'bold')
label(s, 377, 202, '180 W, set 12.0 V first', 10, 'middle')
line(s, 250, 188, 290, 188, '#282822', 3)
rect(s, 505, 160, 118, 56, '#8a3d16', '#282822', 3)
label(s, 564, 182, 'DISCONNECT', 11, 'middle', fill='#f6f4ee')
label(s, 564, 200, 'min 20 A DC', 10, 'middle', fill='#f6f4ee')
line(s, 465, 188, 505, 188, '#282822', 3)
rect(s, 100, 258, 523, 40, '#cfc9bb', '#282822', 2)
label(s, 112, 283, 'TB1  +12 V star   -   TB2  0 V star   -   crimped ferrules, covered', 13)
line(s, 564, 216, 564, 258, '#282822', 3)
for i, (nm, kind, bus) in enumerate(ROBOTS):
    bx = 110 + i * 175
    line(s, bx + 60, 298, bx + 60, 340, '#282822', 3)
    rect(s, bx, 340, 120, 34, '#e0d6c3', '#282822', 3)
    label(s, bx + 60, 362, 'F{0}  T5 A'.format(i + 1), 12, 'middle')
    line(s, bx + 60, 374, bx + 60, 410, '#282822', 3)
    rect(s, bx, 410, 120, 54, '#d4cabb', '#282822', 3)
    label(s, bx + 60, 432, nm, 13, 'middle', 'bold')
    label(s, bx + 60, 452, bus + ' - 2 servos', 10, 'middle')
notes(s, 100, 500, [
    'Servo bus power runs PSU to TB1 to branch fuse to the servo 3-pin connector.',
    'It shares only 0 V with the boards. Nothing else is common.',
    'The disconnect breaks 12 V mechanically; its auxiliary contact tells',
    'the firmware to detach. Firmware detach alone is not isolation.',
], 21, 13)

# ---- panel B: one branch in detail -------------------------------------
label(s, 90, 640, 'B - ONE ROBOT BRANCH - half-duplex conversion', 16, weight='bold')
rect(s, 90, 676, 140, 92, '#4a463e', '#282822', 4)
label(s, 160, 706, 'ATmega32U4', 13, 'middle', 'bold', '#ffffff')
label(s, 160, 726, 'Pro Micro / Leonardo', 10, 'middle', fill='#e6e0d2')
label(s, 160, 748, 'USB to host', 10, 'middle', fill='#e6e0d2')
label(s, 234, 700, 'D1 TX', 12)
label(s, 234, 752, 'D0 RX', 12)
line(s, 230, 694, 296, 694, '#282822', 2.5)
rect(s, 296, 680, 50, 28, '#e9e4d8', '#282822', 2)
label(s, 321, 699, '1 k', 12, 'middle')
line(s, 346, 694, 380, 694, '#282822', 2.5)
line(s, 230, 746, 380, 746, '#282822', 2.5)
line(s, 380, 694, 380, 746, '#282822', 2.5)
circle(s, 380, 746, 4, '#282822', '#282822', 1)
line(s, 380, 694, 430, 694, '#a7491a', 3)
label(s, 380, 668, 'BUS DATA', 11, 'middle', fill='#a7491a')
for j2 in range(2):
    sx = 430 + j2 * 170
    rect(s, sx, 660, 145, 100, '#6f6a5e', '#282822', 4)
    label(s, sx + 72, 694, 'STS3215', 13, 'middle', 'bold', '#ffffff')
    label(s, sx + 72, 714, 'ID {0} - {1}'.format(j2 + 1, 'right' if j2 == 0 else 'left'), 11, 'middle', fill='#e6e0d2')
    label(s, sx + 72, 736, '0 V / 12 V / DATA', 9, 'middle', fill='#e6e0d2')
line(s, 575, 694, 600, 694, '#a7491a', 3)
line(s, 380, 746, 430, 746, '#282822', 2.5)
line(s, 575, 746, 600, 746, '#282822', 2.5)
label(s, 587, 784, 'daisy-chained', 11, 'middle', fill='#a7491a')
notes(s, 90, 822, [
    'TX drives the single bus wire through 1 k; RX taps it directly, so a servo',
    'can pull the line low against an idle-high TX. The board hears its own',
    'transmission and the SCServo library discards that echo.',
    '',
    'PSU 0 V must reach the board GND — without that reference the bus will',
    'not read. A 74HC126 tri-state driver is the robust upgrade if it misreads.',
], 21, 13)

# ---- panel C: connection table -----------------------------------------
label(s, 760, 132, 'C - CONNECTIONS', 16, weight='bold')
rect(s, 760, 148, 670, 26, '#ded8ca', '#282822', 0, 1)
for cx_, t in ((770, 'ROBOT'), (838, 'BOARD'), (918, 'BUS'), (990, 'SERVO IDs'), (1104, 'FUSE'), (1170, 'SIGNAL PINS')):
    label(s, cx_, 166, t, 11, weight='bold')
for i, (nm, kind, bus) in enumerate(ROBOTS):
    y = 174 + i * 27
    rect(s, 760, y, 670, 27, '#f2eee4' if i % 2 else '#e9e4d8', '#c9c3b5', 0, 1)
    for cx_, t in ((770, nm), (838, 'U{0} 32U4'.format(i + 1)), (918, bus), (990, '1 right / 2 left'),
                   (1104, 'F{0} T5A'.format(i + 1)), (1170, 'D1 TX / D0 RX')):
        label(s, cx_, y + 18, t, 11)
notes(s, 760, 288, [
    'SHARED ON EVERY BOARD:',
    'D2  STOP_NC   disconnect auxiliary, INPUT_PULLUP',
    'D3  ARM_N     local arm button, INPUT_PULLUP',
    'D5  WS2812B   lighting data, 330 ohm in series',
    'A0  MIC       fitted on A01 only',
    'USB           host heartbeat, 115200 baud console',
    '',
    'Serial1 runs at 1000000 baud, SERIAL_8N1.',
    'Each bus is electrically separate, so servo IDs',
    '1 and 2 repeat on all three robots.',
], 22, 13)

# ---- panel D: cautions --------------------------------------------------
label(s, 760, 640, 'D - BEFORE POWERING ANYTHING', 16, weight='bold')
rect(s, 760, 660, 670, 180, '#f0e2d8', '#8a3d16', 4, 2)
notes(s, 776, 686, [
    'Never connect 12 V to a board VIN, VCC or RAW pin.',
    'Boards take power from host USB only.',
    'PSU 0 V and board GND must be bonded, or the bus',
    'will not read. This is the only shared conductor.',
    'Set a servo ID with only that servo on the bus.',
    'Two servos sharing an ID collide and neither answers.',
], 25, 13)
notes(s, 760, 878, [
    'COMMISSIONING ORDER:',
    '1  Set and label servo IDs one at a time.',
    '2  Verify 12.0 V at the far connector, loaded.',
    '3  Bench the shoulder with no arm fitted.',
    '4  Fit the arm and the counterbalance spring.',
    '5  Only then run CLAP, and watch servo temperature.',
], 22, 13)
label(s, 55, 1150, 'Prototype wiring intent. Conductor sizing, fault behaviour and enclosure ratings need checking against the parts actually purchased.', 13)
print('wrote', save(s, 'sheet4_electrical.svg'))
