"""Re-closed record ring, any fold (2 -> 6 bodies, 4 -> 12): drop the A<->C link glue, put a symmetric RB on the A
copies (searched: cells within 2 of A's glue that clear every power error), rip up the C copies (victim cells, sources
and hard-powered glue stay), route C copies + pads on the A copies with the ring rotation as tie.  Candidates are
computed on segment 0 only and mapped to the other segments (the design is symmetric).
python ringk.py FOLD CY2 CZ2 [CAP] [MARGIN]      (env OUT=file.pkl)"""
import sys, os, time, collections, pickle
from rec6 import *
sys.path.insert(0, str(ROOT / 'tools'))
from spacetime_route import route, candidates
from spacetime import add
T0 = time.time()
fold, cy2, cz2 = map(int, sys.argv[1:4]); cap = int(sys.argv[4]) if len(sys.argv) > 4 else 16
m = int(sys.argv[5]) if len(sys.argv) > 5 else 1
k = 4 // fold; n = 3 * fold; pt, dr = rot(k, cy2, cz2)
def hard(e): return [x for x in e if x[0] not in ('no_carrier', 'power')]
def imgs(c):
    out = [c]
    for _ in range(fold - 1): out.append(pt(out[-1]))
    return out
def tie(b, p): i = int(b[1:]); return (f'X{(i + 3) % n}', pt(p))
def pmap(nm): a, s = nm.rsplit('_', 1); return f'{a}_{(int(s) + 1) % fold}'
d = ring(fold, cy2, cz2, drop=DROP)
h0 = len(hard(d.check()))
A0 = d.bodies['X2']; gl = [c for c, kd in A0.cells.items() if kd[0] == 'G']
rb = None
for c in sorted({r for c in gl for q in nb(c) for r in nb(q) + [q] if r not in A0.cells}, key=lambda c: c != (6, 2, 4)):
    for s, q in enumerate(imgs(c)): d.bodies[f'X{3 * s + 2}'].cells[q] = ('R',)
    e = d.check()
    if len(hard(e)) <= h0 and not any(x[0] == 'power' for x in e): rb = c; break
    for s, q in enumerate(imgs(c)): del d.bodies[f'X{3 * s + 2}'].cells[q]
print('RB', rb, '%.1fs' % (time.time() - T0), flush=True)
if rb is None: sys.exit()
P = d.instantiate(); ORIG = {}
for s in range(fold):
    b = f'X{3 * s}'; B = d.bodies[b]; keep = set()
    for p in P:
        if p.victim != b: continue
        t = p.f
        cell = sx(p.P[t], 1) if not p.sticky else sx(p.P[(t + 1) % 6], -2)
        tt = t if not p.sticky else (t + 1) % 6
        keep.add(sx(cell, -B.D[tt]))
    ORIG[b] = dict(B.cells)
    for c, kd in list(B.cells.items()):
        if kd[0] == 'G' and c not in keep: del B.cells[c]
    for bb in d.bodies.values():
        for c, kd in list(bb.cells.items()):
            if kd[0] == 'O':
                for t in range(6):
                    c0 = sx(add(bb.pos(c, t), DIRS[kd[1]]), -B.D[t])
                    if c0 in ORIG[b] and c0 not in B.cells and ORIG[b][c0][0] == 'G': B.cells[c0] = ('G',)
e = d.check(); print('base', collections.Counter(x[0] for x in e), '%.1fs' % (time.time() - T0), flush=True)
cand = {}
for b, cs in (('X0', list(ORIG['X0'])), ('X2', list(d.bodies['X2'].cells))):
    mm = m if b == 'X0' else 1
    bx = tuple((min(c[i] for c in cs) - mm, max(c[i] for c in cs) + mm) for i in range(3))
    c0 = candidates(d, b, bx); print(b, len(c0), '%.1fs' % (time.time() - T0), flush=True)
    for kk, got in c0.items():
        g = got
        for s in range(fold):
            cand[kk] = g; kk = tie(*kk); g = {(pmap(nm), t) for nm, t in g}
conn = sorted({b for b, _ in cand})
sol = route(d, {}, budget=max(0.5, 4.75 - (time.time() - T0)), conn=conn, cand=cand, tie=tie,
            caps={f'X{3 * s}': cap for s in range(fold)}, verbose=True)
print('route', sol and {kk: len(v) for kk, v in sol.items()}, '%.1fs' % (time.time() - T0))
if sol:
    for b, cs in sol.items():
        for c in cs: d.bodies[b].cells[c] = ('G',)
    print({b: len(B.cells) for b, B in d.bodies.items()})
    print('errors', collections.Counter(x[0] for x in d.check()))
    L = d.loads(); print('max load', max(v[0] + v[1] for v in L.values()))
    pickle.dump(d, open(os.environ.get('OUT', f'ring{fold}_{cy2}_{cz2}.pkl'), 'wb'))
