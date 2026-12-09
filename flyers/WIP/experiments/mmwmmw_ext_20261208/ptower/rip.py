"""Rip up one record body's glue (keep its victim cells and sources) and re-route it with a cell cap (< 5 s).
python rip.py BODY CAP [MARGIN] [DROP]   e.g. rip.py B 16 1  (B now 17 cells: 15 glue + RB + observer)"""
import sys, os, time, pathlib
from pt1 import *
from spacetime_route import route, candidates
T0 = time.time()
bl, cap = sys.argv[1].split(","), int(sys.argv[2]); m = int(sys.argv[3]) if len(sys.argv) > 3 else 1
drop = sys.argv[4].split(',') if len(sys.argv) > 4 else []
d, _ = base(drop)
ORIG = {}
KEEPS = {}
for b in bl:
    B = d.bodies[b]; P = d.instantiate()
    keep = set()
    for p in P:
        if p.victim != b: continue
        t = p.f
        cell = sx(p.P[t], 1) if not p.sticky else sx(p.P[(t + 1) % 6], -2)
        tt = t if not p.sticky else (t + 1) % 6
        keep.add(sx(cell, -B.D[tt]))
    glue = [c for c, k in B.cells.items() if k[0] == 'G']
    print('glue', len(glue), 'victim cells', sorted(keep), 'in glue', all(k in B.cells for k in keep))
    orig = dict(B.cells)
    for c in glue:
        if c not in keep: del B.cells[c]
    e = d.check(); print('base errors', sorted({x[0] for x in e}))
    # glue that observers hard-power must stay: put it back
    for bb in d.bodies.values():
        for c, k in list(bb.cells.items()):
            if k[0] == 'O':
                for t in range(6):
                    tgt = add(bb.pos(c, t), DIRS[k[1]])
                    c0 = sx(tgt, -B.D[t])
                    if c0 in orig and c0 not in B.cells and orig[c0][0] == 'G': B.cells[c0] = ('G',); keep.add(c0)
    e = d.check(); print('base errors after hard-power glue', sorted({x[0] for x in e}), sorted(keep))

    ORIG[b] = orig
cand = {}
for b in bl:
    cs = list(ORIG[b])
    bx = tuple((min(c[i] for c in cs) - m, max(c[i] for c in cs) + m) for i in range(3))
    cand.update(candidates(d, b, bx))
print('candidates', len(cand), '%.1fs' % (time.time() - T0))
sol = route(d, {}, budget=4.7 - (time.time() - T0), conn=bl, cand=cand, carry=True, caps={b: cap for b in bl}, verbose=False, minload=bool(os.environ.get('MINLOAD')))
print('route', sol and {k: len(v) for k, v in sol.items()}, '%.1fs' % (time.time() - T0))
if sol:
    for b in bl:
        B = d.bodies[b]
        for c in sol[b]: B.cells[c] = ('G',)
        print(b, 'cells', len(B.cells)); print(' added', sorted(c for c in B.cells if c not in ORIG[b]), 'removed', sorted(c for c in ORIG[b] if c not in B.cells))
    print('errors', d.check()[:5]); d.report()
