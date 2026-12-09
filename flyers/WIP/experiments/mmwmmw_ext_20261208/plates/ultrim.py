"""Greedy trim of a Unit L route: drop routed cells (with their tie image) while the checker stays clean and every
body stays glue-connected.  python ultrim.py SOL.json OUT.json   (ULSPEC as for unitL2.py)"""
import sys, json, time
from unitL2 import *
E6 = [(1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1)]
def connected(B):
    g = [c for c, k in B.cells.items() if k[0] == 'G']
    if not g: return False
    seen = {g[0]}; st = [g[0]]
    while st:
        c = st.pop()
        for e in E6:
            q = add(c, e)
            if q in B.cells and B.cells[q][0] == 'G' and q not in seen: seen.add(q); st.append(q)
    if len(seen) != len(g): return False
    return all(any(add(c, e) in seen for e in E6) for c, k in B.cells.items() if k[0] != 'G')
t0 = time.time()
d = base(SPEC); sol = {b: [tuple(c) for c in cs] for b, cs in json.load(open(sys.argv[1])).items()}
for b, cs in sol.items():
    for c in cs: d.bodies[b].cells[c] = ('G',)
assert not d.check() and all(connected(B) for B in d.bodies.values())
changed = True
while changed and time.time() - t0 < 4.3:
    changed = False
    for b in ('X', 'T4'):
        for c in list(sol[b]):
            ib, ic = tie(b, c)
            if c not in d.bodies[b].cells: continue
            k1 = d.bodies[b].cells.pop(c); k2 = d.bodies[ib].cells.pop(ic, None)
            ok = all(connected(B) for B in d.bodies.values()) and not d.check()
            if ok:
                sol[b].remove(c); sol[ib].remove(ic) if ic in sol[ib] else None; changed = True
            else:
                d.bodies[b].cells[c] = k1
                if k2: d.bodies[ib].cells[ic] = k2
print({b: len(v) for b, v in sol.items()}, '%.1fs' % (time.time() - t0)); d.report()
json.dump({b: [list(c) for c in cs] for b, cs in sol.items()}, open(sys.argv[2], 'w'))
