"""Power the screw's pistons: for each unpowered piston, an RB (or an observer) on some body beside the piston at its
fire slot (preferring T_{f-2}, slot_closure's rb option, then T_{f-3}'s observer), kept only if it fixes that
piston and adds no other error.  One run < 5 s.  usage: python rb6t.py IN.pkl OUT.pkl"""
import sys, pickle, time, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[5]
sys.path.insert(0, str(ROOT / 'tools'))
from spacetime import nb, sx
from spacetime_route import _key
t0 = time.time(); d = pickle.load(open(sys.argv[1], 'rb'))
DIR = [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)]
def errs(): return d.check()
def bad_power(e): return {x[2] for x in e if x[0] == 'power'}
added = []
for p in d.pistons:
    e = errs()
    if p.name not in bad_power(e): continue
    base = {_key(x) for x in e}
    f = p.f; pos = p.P[f]; front = sx(pos, p.face); done = False
    order = [(f'T{(f - 2) % 6}', 'R'), (f'T{(f - 3) % 6}', 'O')] + [(f'T{w}', k) for w in range(6) for k in 'RO']
    occ = {}
    for n, B in d.bodies.items():
        for c in B.cells: occ[B.pos(c, f)] = n
    for bn, kind in order:
        B = d.bodies[bn]
        for v in DIR:
            q = tuple(a + b for a, b in zip(pos, v))
            if q == front or q in occ: continue
            loc = (q[0] - B.D[f], q[1], q[2])
            B.cells[loc] = ('R',) if kind == 'R' else ('O', DIR.index(tuple(-x for x in v)))
            e2 = errs(); new = {_key(x) for x in e2} - base
            if p.name not in bad_power(e2) and all(k[0] == 'power' and False for k in new) is True or (p.name not in bad_power(e2) and not new):
                added.append((p.name, bn, kind, loc)); done = True; break
            del B.cells[loc]
        if done: break
    if not done: added.append((p.name, 'NONE'))
    if time.time() - t0 > 4.5: print('budget'); break
import collections
e = errs(); print(added); print(collections.Counter(x[0] for x in e), 'unpowered', sorted(bad_power(e)), '%.1fs' % (time.time() - t0))
pickle.dump(d, open(sys.argv[2], 'wb'))
