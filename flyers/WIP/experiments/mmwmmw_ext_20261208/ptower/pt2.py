"""Combine one-cell power options (pt1) into towers: python pt2.py DROP [same]
For each lost (piston, slot) collect the one-cell options that fix exactly it with no new error; then check pairs /
combos jointly, on one tower body (same word) or on separate towers.  < 5 s."""
import sys, time, itertools
from pt1 import *

T0 = time.time()
drop = sys.argv[1].split(','); same = len(sys.argv) > 2
d, gone = base(drop)
e0 = d.check(); print('dropped', gone, 'errors', e0)
need = sorted({(x[2], x[1]) for x in e0 if x[0] == 'power' and x[3] == 'off'})
byname = {p.name: p for p in d.instantiate()}
opts = {n: [] for n in need}
for w in WORDS:
    D = [sum(w[:t]) for t in range(7)]
    for pn, f in need:
        p = byname[pn]; pos = p.P[f]; front = sx(pos, p.face); cs = set()
        for q in nb(pos):
            if q != front: cs.add((('R',), sx(q, -D[f])))
        for di, dd in enumerate(DIRS):
            cs.add((('O', di), sx(add(pos, tuple(-x for x in dd)), -D[f])))
        for kind, c0 in cs:
            for mat in ('H',):
                e = try_tower(d, w, kind, c0, mat)
                rest = [x for x in e if x not in e0]
                if not rest and len(e) == len(e0) - 1 and (pn, f) not in {(x[2], x[1]) for x in e if x[0] == 'power'}:
                    opts[(pn, f)].append((w, kind, c0))
for n in need: print(n, len(opts[n]))
ok = []
for combo in itertools.product(*[opts[n] for n in need]):
    if same and len({c[0] for c in combo}) > 1: continue
    if time.time() - T0 > 4.5: print('time cap'); break
    for i, (w, kind, c0) in enumerate(combo):
        if same and i: d.bodies['T'].cells[c0] = kind; continue
        t = d.body(f'T{i}' if not same else 'T', w, 'H'); t.cells[c0] = kind
    e = d.check()
    for i in range(len(combo)): d.bodies.pop(f'T{i}', None)
    d.bodies.pop('T', None)
    if not e: ok.append(combo)
print('clean combos', len(ok))
for c in ok[:20]: print([(ws(w), k, c0) for w, k, c0 in c])
print('%.1fs' % (time.time() - T0))
