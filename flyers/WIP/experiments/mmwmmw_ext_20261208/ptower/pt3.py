"""Per lost (piston, slot): the one-cell options on tower words (mmmmww rotations unless ALLW=1).  python pt3.py DROP"""
import sys, os, time
from pt1 import *
T0 = time.time()
drop = sys.argv[1].split(','); d, gone = base(drop)
e0 = d.check(); print('dropped', gone)
need = sorted({(x[2], x[1]) for x in e0 if x[0] == 'power' and x[3] == 'off'})
print('lost', need, 'other errors', [x for x in e0 if not (x[0] == 'power' and x[3] == 'off')])
byname = {p.name: p for p in d.instantiate()}
TW = [w for w in WORDS if os.environ.get('ALLW') or ws(w) in ('mmmmww', 'wmmmmw', 'wwmmmm', 'mwwmmm', 'mmwwmm', 'mmmwwm')]
for pn, f in need:
    out = []
    for w in TW:
        D = [sum(w[:t]) for t in range(7)]
        p = byname[pn]; pos = p.P[f]; front = sx(pos, p.face); cs = set()
        for q in nb(pos):
            if q != front: cs.add((('R',), sx(q, -D[f])))
        for di, dd in enumerate(DIRS):
            cs.add((('O', di), sx(add(pos, tuple(-x for x in dd)), -D[f])))
        for kind, c0 in cs:
            e = try_tower(d, w, kind, c0, 'H')
            rest = [x for x in e if x not in e0]
            if not rest and (pn, f) not in {(x[2], x[1]) for x in e if x[0] == 'power'}:
                out.append((ws(w), kind, c0, len(e0) - len(e)))
    print(pn, f, 'pos', byname[pn].P[f], len(out), sorted(out, key=lambda o: -o[3])[:12])
print('%.1fs' % (time.time() - T0))
