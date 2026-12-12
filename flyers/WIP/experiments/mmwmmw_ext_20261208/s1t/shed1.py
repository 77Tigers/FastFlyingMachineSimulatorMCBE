"""Single ring cells whose removal keeps the ring body connected (glue graph, every RB next to its glue) and lowers
the body's worst-slot rider count, in ptp/pl19_six.pkl.  usage: python shed1.py"""
import sys, pickle, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[5] / 'tools'))
import spacetime
from spacetime import nb
d = pickle.load(open('../ptp/pl19_six.pkl', 'rb'))
def connected(cells):
    g = [c for c, v in cells.items() if v[0] == 'G']
    if not g: return False
    seen = {g[0]}; st = [g[0]]
    while st:
        x = st.pop()
        for y in nb(x):
            if y in cells and y not in seen and cells[y][0] == 'G': seen.add(y); st.append(y)
    return len(seen) == len(g) and all(any(y in seen for y in nb(c)) for c, v in cells.items() if v[0] != 'G')
L0 = d.loads()
for n, b in sorted(d.bodies.items()):
    worst = max(r for (bn, t), (o, r, f, rs) in L0.items() if bn == n)
    for c in sorted(b.cells):
        if b.cells[c][0] != 'G': continue
        v = b.cells.pop(c)
        ok = connected(b.cells)
        L = d.loads(); w2 = max(r for (bn, t), (o, r, f, rs) in L.items() if bn == n)
        lost = sorted({(p, t) for (bn, t), (o, r, f, rs) in L0.items() if bn == n for p in rs} - {(p, t) for (bn, t), (o, r, f, rs) in L.items() if bn == n for p in rs})
        b.cells[c] = v
        if w2 < worst: print(n, c, 'connected' if ok else 'SPLITS', 'worst', worst, '->', w2, 'sheds', lost)
