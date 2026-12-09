"""Find, for each pusher of the stripped ring, helper-frame cells (helper word wrot(f)) that carry it at u2,u3,u4
and are free at every slot start."""
import sys, pickle, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[5] / 'tools'))
from spacetime import nb, sx
from ana import connected
from cands import occupied_any
from v1 import wrot
HERE = pathlib.Path(__file__).resolve().parent
d = pickle.load(open(HERE / 'v1_strip.pkl', 'rb'))
for b in d.bodies.values():
    print(b.name, 'connected', connected([c for c, k in b.cells.items() if k[0] == 'G']) )
P = d.instantiate()
occ_t = occupied_any(d, P)
from spacetime import Design
for p in P:
    if p.sticky: continue
    w = tuple(1 if c == 'm' else 0 for c in wrot(p.f))
    D = [sum(w[:t]) for t in range(7)]
    res = {}
    for u in (2, 3, 4):
        t = (p.f + u) % 6
        for q in nb(p.P[t]):
            if q[0] != p.P[t][0]: continue                     # side neighbours only
            res.setdefault(sx(q, -D[t]), set()).add(u)
    good = []
    for c0, us in res.items():
        if not {2, 3} <= us: continue
        ok = True
        for t in range(6):
            pos = sx(c0, D[t]); o = occ_t[t].get(pos)
            if o: ok = False; break
        good.append((c0, sorted(us), ok))
    print(p.name, p.f, wrot(p.f), [g for g in good])
