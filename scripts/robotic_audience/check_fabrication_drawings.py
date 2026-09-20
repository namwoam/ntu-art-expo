# -*- coding: utf-8 -*-
"""Structural checks for the fabrication sheets.

Catches the failure mode that matters for a shop drawing: geometry drifting
away from the invariants, or elements silently landing off the canvas where
nobody sees them. It does not judge visual layout.
"""
import sys, xml.etree.ElementTree as ET
from pathlib import Path

OUT = Path(__file__).resolve().parents[2] / 'robotic_audience' / 'fabrication'
COORDS = {'x': 'w', 'x1': 'w', 'x2': 'w', 'cx': 'w', 'y': 'h', 'y1': 'h', 'y2': 'h', 'cy': 'h'}

# Every sheet must still state the numbers the mechanism depends on.
REQUIRED = {
    'sheet1_general_arrangement.svg': ['1350', '1040', '450', '571', '165 cm'],
    'sheet2_arm_mechanism.svg':       ['248', '468.808', '55.758', '45.2', '30 kg·cm', '173'],
    'sheet3_frame_and_cutlist.svg':   ['2020', '1350', 'Ø16', 'CUT LIST'],
    'sheet4_electrical.svg':          ['STS3215', '1 Mbps', '12 V', 'Serial1'],
}

def check(name):
    p = OUT / name
    if not p.exists():
        return [f'{name}: MISSING']
    text = p.read_text(encoding='utf-8')
    root = ET.fromstring(text)
    w, h = (float(v) for v in root.get('viewBox').split()[2:])
    dims = {'w': w, 'h': h}
    errs, n = [], 0
    for el in root.iter():
        n += 1
        for attr, axis in COORDS.items():
            raw = el.get(attr)
            if raw is None:
                continue
            try:
                val = float(raw)
            except ValueError:
                continue
            if val < -5 or val > dims[axis] + 5:
                errs.append(f'{name}: <{el.tag.split("}")[-1]} {attr}="{val:.1f}"> outside 0..{dims[axis]:.0f}')
    for token in REQUIRED.get(name, []):
        if token not in text:
            errs.append(f'{name}: missing required annotation {token!r}')
    print(f'  {name:36s} {w:.0f}x{h:.0f}  {n:4d} elements  {"FAIL" if errs else "ok"}')
    return errs

if __name__ == '__main__':
    targets = sys.argv[1:] or list(REQUIRED)
    print('Checking fabrication sheets:')
    problems = [e for t in targets for e in check(t)]
    for e in problems:
        print('  !', e)
    print(f'{len(problems)} problem(s)')
    sys.exit(1 if problems else 0)
