# -*- coding: utf-8 -*-
"""Verify the RAISE profile against what an STS3215 can actually track.

Mirrors the arithmetic in MotionCore.h case RAISE and reports the commanded
angular rate of every segment. The old 24-frame profile failed this; the check
exists so a future edit cannot quietly reintroduce the problem.
"""
import re, sys
from pathlib import Path

SRC = Path(__file__).resolve().parents[2] / 'robotic_audience/arduino/robotic_audience/MotionCore.h'
text = SRC.read_text(encoding='utf-8')

def const(name):
    m = re.search(rf'{name}\s*=\s*([0-9.]+)f?', text)
    if not m:
        sys.exit(f'constant {name} not found in MotionCore.h')
    return float(m.group(1))

F_END, F1, F2, F3 = const('RAISE_FRAMES'), const('RAISE_F1'), const('RAISE_F2'), const('RAISE_F3')
P1, P2, OVER = const('RAISE_P1'), const('RAISE_P2'), const('RAISE_OVERSHOOT')

NO_LOAD = 0.222          # s/60 deg, manufacturer, unloaded
LOADED = 0.342           # s/60 deg, ~65% of no-load speed under the clap moment
BUDGET = 0.45            # s/60 deg we refuse to command faster than

# Worst case in the firmware. ANTICIPATE dips the right arm 2.5 control units
# below rest before RAISE begins, so the raise actually starts at 9.5, not 12 --
# that dip is part of the travel and was easy to miss. Target 84 is the highest
# of the three. One control unit is 2 degrees.
ANTICIPATE_DIP = 2.5
FROM, TARGET = 12.0 - ANTICIPATE_DIP, 84.0
span = TARGET - FROM
a, b = FROM + span * P1, FROM + span * P2
over = min(TARGET + OVER, 85.0)

segments = [('ease-in', FROM, a, F1 - 0),
            ('main rise', a, b, F2 - F1),
            ('overshoot', b, over, F3 - F2),
            ('settle', over, TARGET, F_END - F3)]

print(f'RAISE over {F_END:.0f} frames, control {FROM:.0f} -> {TARGET:.0f} ({span * 2:.0f} deg of travel)')
print(f'{"segment":12s} {"deg":>7s} {"sec":>6s} {"deg/s":>7s} {"s/60deg":>8s}   verdict')
worst, fails = 0.0, []
for name, c0, c1, fr in segments:
    deg = abs(c1 - c0) * 2.0
    sec = fr / 30.0
    rate = deg / sec if sec else 0.0
    s60 = 60.0 / rate if rate else float('inf')
    worst = max(worst, rate)
    ok = s60 >= BUDGET
    if not ok:
        fails.append((name, s60))
    print(f'{name:12s} {deg:7.1f} {sec:6.3f} {rate:7.1f} {s60:8.3f}   {"ok" if ok else "TOO FAST"}')

peak = 60.0 / worst
print(f'\nfastest commanded segment: {peak:.3f} s/60 deg')
print(f'  servo unloaded {NO_LOAD:.3f}  -> margin {peak / NO_LOAD:.2f}x')
print(f'  servo loaded   {LOADED:.3f}  -> margin {peak / LOADED:.2f}x')
print(f'  budget         {BUDGET:.3f}')
if fails:
    for n, v in fails:
        print(f'  ! {n} commands {v:.3f} s/60 deg, faster than the {BUDGET} budget')
    sys.exit(1)
print('PASS')
