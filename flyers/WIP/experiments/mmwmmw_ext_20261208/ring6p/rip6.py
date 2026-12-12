"""Re-closed record 6-ring (rec6.ring, fold 2) with the C copies ripped up: keep each C copy's victim cells, sources
and hard-powered glue, RB on the A copies at the record cell (6,2,4), then route C copies + pads on the A copies
with the ring rotation as tie (candidates computed on segment 0, mapped to segment 1).
python rip6.py CY2 CZ2 [CAP] [MARGIN] [RIP=C or C,A]"""
import sys, os, time, collections
from rec6 import *
sys.path.insert(0, str(ROOT / 'tools'))
from spacetime_route import route, candidates
from spacetime import add
T0 = time.time()
cy2, cz2 = int(sys.argv[1]), int(sys.argv[2]); cap = int(sys.argv[3]) if len(sys.argv) > 3 else 16
m = int(sys.argv[4]) if len(sys.argv) > 4 else 1; RIP = (sys.argv[5] if len(sys.argv) > 5 else 'C').split(',')
fold, n = 2, 6; pt, dr = rot(2, cy2, cz2)
if os.environ.get('BASE'):
    import pickle; d = pickle.load(open(os.environ['BASE'], 'rb'))
else:
    d = ring(fold, cy2, cz2, drop=DROP)
    for s in range(2): d.bodies[f'X{3 * s + 2}'].cells[pt((6, 2, 4)) if s else (6, 2, 4)] = ('R',)
P = d.instantiate()
idx = {b: ORDER.index(b) for b in ORDER}
ORIG = {}
for r in RIP:
    for s in range(2):
        b = f'X{3 * s + idx[r]}'; B = d.bodies[b]; keep = set()
        for p in P:
            if p.victim != b: continue
            t = p.f
            cell = sx(p.P[t], 1) if not p.sticky else sx(p.P[(t + 1) % 6], -2)
            tt = t if not p.sticky else (t + 1) % 6
            keep.add(sx(cell, -B.D[tt]))
        ORIG[b] = dict(B.cells)
        for c, k in list(B.cells.items()):
            if k[0] == 'G' and c not in keep: del B.cells[c]
        for bb in d.bodies.values():
            for c, k in list(bb.cells.items()):
                if k[0] == 'O':
                    for t in range(6):
                        c0 = sx(add(bb.pos(c, t), DIRS[k[1]]), -B.D[t])
                        if c0 in ORIG[b] and c0 not in B.cells and ORIG[b][c0][0] == 'G': B.cells[c0] = ('G',)
e = d.check(); print('base', collections.Counter(x[0] for x in e), '%.1fs' % (time.time() - T0))
def tie(b, p): i = int(b[1:]); return (f'X{(i + 3) % n}', pt(p))
def pmap(nm): a, s = nm.rsplit('_', 1); return f'{a}_{1 - int(s)}'
cand = {}
seg0 = [f'X{idx[r]}' for r in RIP] + (['X2'] if 'A' not in RIP and not os.environ.get('BASE') else [])
for b in seg0:
    cs = list(ORIG.get(b, d.bodies[b].cells))
    if b == 'X2' and 'A' not in RIP: cs = [(6, 2, 4), (5, 4, 2), (5, 6, 0), (5, 7, 1), (5, 5, 3)]   # RB + pads (fix6 diagnosis)
    bx = tuple((min(c[i] for c in cs) - m, max(c[i] for c in cs) + m) for i in range(3))
    c0 = candidates(d, b, bx); print(b, bx, len(c0), '%.1fs' % (time.time() - T0), flush=True)
    for k, got in c0.items():   # the design is symmetric: the image candidate carries the image needs
        cand[k] = got; cand[tie(*k)] = {(pmap(nm), t) for nm, t in got}
print('candidates', len(cand), '%.1fs' % (time.time() - T0))
conn = sorted({b for b, _ in cand})
caps = {b: cap for b in ORIG}
sol = route(d, {}, budget=max(0.5, 4.75 - (time.time() - T0)), conn=conn, cand=cand, tie=tie, caps=caps, verbose=True,
            minload=bool(os.environ.get('MINLOAD')))
print('route', sol and {k: len(v) for k, v in sol.items()}, '%.1fs' % (time.time() - T0))
if sol:
    for b, cs in sol.items():
        for c in cs: d.bodies[b].cells[c] = ('G',)
    print({b: len(B.cells) for b, B in d.bodies.items()})
    print('errors', collections.Counter(x[0] for x in d.check()))
    print('loads', d.loads())
    import pickle; pickle.dump(d, open(os.environ.get('OUT', f'rip6_{cy2}_{cz2}.pkl'), 'wb'))
