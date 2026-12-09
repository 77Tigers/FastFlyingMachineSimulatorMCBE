"""Which glue cell of which body carries which piston in which slot (PL19 6-ring), and body connectivity."""
import sys, pickle, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[5] / 'tools'))
from spacetime import nb, sx

def carry_map(d):
    P = d.instantiate()
    out = {}
    for t in range(6):
        occ, _ = d.state(P, t)
        for p in P:
            if p.frozen(t): continue
            for q in nb(p.P[t]):
                o = occ.get(q)
                if o and o[0] == 'B' and o[2][0] == 'G' and d.bodies[o[1]].word[t]:
                    b = d.bodies[o[1]]
                    c0 = sx(q, -b.D[t])
                    out.setdefault((o[1], c0), []).append((p.name, (t - p.f) % 6))
    return out

def connected(cells):
    cells = set(cells)
    if not cells: return True
    seen, st = set(), [next(iter(cells))]
    while st:
        c = st.pop()
        if c in seen: continue
        seen.add(c); st += [q for q in nb(c) if q in cells]
    return seen == cells

if __name__ == '__main__':
    d = pickle.load(open(sys.argv[1], 'rb'))
    for (b, c), L in sorted(carry_map(d).items()):
        print(b, c, d.bodies[b].cells[c][0], sorted(L))
