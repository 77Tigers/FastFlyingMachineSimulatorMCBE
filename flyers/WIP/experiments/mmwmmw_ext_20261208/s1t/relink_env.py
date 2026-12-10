"""Shed a structural ring cell and relink with one new glue cell: for every single-cell shed of ptp/pl19_six.pkl that
lowers its body's worst rider count but splits the body (shed1.py), try each free glue cell next to the body that
reconnects it.  Keep the ones with no new checker errors other than the shed duties (no_carrier) and the same lower
worst rider count, i.e. 13 cells + 5 riders = 18 if a helper takes the shed duties.
usage: python relink.py [BODY ...]"""
import sys, pickle, pathlib, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[5] / 'tools'))
import spacetime
from spacetime import nb
def connected(cells):
    g = [c for c, v in cells.items() if v[0] == 'G']
    if not g: return False
    seen = {g[0]}; st = [g[0]]
    while st:
        x = st.pop()
        for y in nb(x):
            if y in cells and y not in seen and cells[y][0] == 'G': seen.add(y); st.append(y)
    return len(seen) == len(g) and all(any(y in seen for y in nb(c)) for c, v in cells.items() if v[0] != 'G')
t0 = time.time()
d = pickle.load(open(__import__('os').environ.get('RING', '../ptp/pl19_six.pkl'), 'rb'))
base = d.check(); bk = {repr(e) for e in base}
L0 = d.loads()
only = sys.argv[1:]
for n, b in sorted(d.bodies.items()):
    if only and n not in only: continue
    worst = max(r for (bn, t), (o, r, f, rs) in L0.items() if bn == n)
    for c in sorted(b.cells):
        if b.cells[c][0] != 'G': continue
        v = b.cells.pop(c)
        if connected(b.cells): b.cells[c] = v; continue
        L = d.loads(); w2 = max(r for (bn, t), (o, r, f, rs) in L.items() if bn == n)
        if w2 >= worst: b.cells[c] = v; continue
        cand = {q for x in b.cells for q in nb(x)} - set(b.cells) - {c}
        good = []
        for g in sorted(cand):
            b.cells[g] = ('G',)
            if connected(b.cells):
                e = d.check()
                new = [x for x in e if repr(x) not in bk and x[0] != 'no_carrier']
                if not new:
                    L = d.loads(); w3 = max(r for (bn, t), (o, r, f, rs) in L.items() if bn == n)
                    if w3 < worst: good.append(g)
            del b.cells[g]
        b.cells[c] = v
        print(n, 'shed', c, 'relink', good or 'none')
print(f'{time.time() - t0:.1f}s')
