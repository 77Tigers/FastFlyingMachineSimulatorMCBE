"""Repair the re-closed record ring (rec6.ring) on one axis: (1) symmetric RB on the A copies powering the next C
copy's stickies, (2) symmetric pad glue via spacetime_route with the ring rotation as tie.
python fix6.py FOLD CY2 CZ2 [budget]"""
import sys, time, collections
from rec6 import *
sys.path.insert(0, str(ROOT / 'tools'))
from spacetime_route import route
T0 = time.time()
fold, cy2, cz2 = map(int, sys.argv[1:4]); bud = float(sys.argv[4]) if len(sys.argv) > 4 else 3.0
k = 4 // fold; n = 3 * fold
pt, dr = rot(k, cy2, cz2)
def hard(e): return [x for x in e if x[0] not in ('no_carrier', 'power')]
d = ring(fold, cy2, cz2, drop=DROP)
e0 = d.check(); h0 = len(hard(e0)); p0 = sum(x[0] == 'power' for x in e0)
# 1. RB on each A copy X{3s+2} at the s-th image of cell c (A frame of segment 0)
A0 = d.bodies['X2']
gl = [c for c, kd in A0.cells.items() if kd[0] == 'G']
cands = {r for c in gl for q in nb(c) for r in nb(q) + [q] if r not in A0.cells}
def imgs(c):
    out = [c]
    for _ in range(fold - 1): out.append(pt(out[-1]))
    return out
ok = []
for c in sorted(cands):
    for s, q in enumerate(imgs(c)): d.bodies[f'X{3 * s + 2}'].cells[q] = ('R',)
    e = d.check(); hp = len(hard(e)); pp = sum(x[0] == 'power' for x in e)
    for s, q in enumerate(imgs(c)): del d.bodies[f'X{3 * s + 2}'].cells[q]
    if hp <= h0 and pp == 0: ok.append(c)
print('RB cells (A frame) fixing all power:', ok, '%.1fs' % (time.time() - T0))
if not ok: sys.exit()
c = ok[0]
for s, q in enumerate(imgs(c)): d.bodies[f'X{3 * s + 2}'].cells[q] = ('R',)
print('after RB:', collections.Counter(x[0] for x in d.check()))
def tie(b, p):
    i = int(b[1:]); return (f'X{(i + 3) % n}', pt(p))
CAR = {'S11': 2, 'S8': 2, 'P38': 3, 'P58': 3}   # carrier offset from the victim's segment base
need = collections.defaultdict(list)
for x in d.check():
    if x[0] != 'no_carrier': continue
    t, nm, w = x[1], x[2], x[3]; base_, s = nm.split('_'); s = int(s)
    b = f'X{(3 * s + CAR[base_]) % n}'; need[b].append((w[0] - d.bodies[b].D[t], w[1], w[2]))
need['X2'].append(c)
boxes = {}
for b, cs in need.items():
    lo = [min(q[i] for q in cs) - 2 for i in range(3)]; hi = [max(q[i] for q in cs) + 2 for i in range(3)]
    boxes[b] = tuple(zip(lo, hi))
print('boxes', boxes)
sol = route(d, boxes, budget=max(0.5, 4.7 - (time.time() - T0)), tie=None if os.environ.get('NOTIE') else tie, conn='lazy', verbose=True)
print('route:', sol, '%.1fs' % (time.time() - T0))
if sol:
    for b, cs in sol.items():
        for q in cs: d.bodies[b].cells[q] = ('G',)
    print('check:', collections.Counter(x[0] for x in d.check()))
    print('loads:', d.loads() if True else None)
