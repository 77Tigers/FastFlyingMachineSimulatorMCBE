"""Which record glue serves the A <-> C link (A carries C's stickies + their RB, C carries A's pushers)?
Cells of A touching a moving piston of victim C in a slot where A moves, cells of C touching a moving piston of
victim A in a slot where C moves."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / 'ptower'))
from pt1 import base
from spacetime import nb
def link_cells(d, a='A', c='C'):
    P = d.instantiate(); out = {a: set(), c: set()}
    for t in range(6):
        occ, _ = d.state(P, t)
        for host, vic in ((a, c), (c, a)):
            H = d.bodies[host]
            if not H.word[t]: continue
            for p in P:
                if p.victim != vic or p.frozen(t): continue
                for q in nb(p.P[t]):
                    it = occ.get(q)
                    if it and it[0] == 'B' and it[1] == host and it[2][0] == 'G':
                        out[host].add((q[0] - H.D[t], q[1], q[2]))
    return out
if __name__ == '__main__':
    d, _ = base([])
    L = link_cells(d); print(L)
    for b in 'AB':
        pass
    for b, cs in L.items():
        for c in cs: del d.bodies[b].cells[c]
    del d.bodies['A'].cells[(6, 2, 4)]
    e = d.check()
    print(sorted({x[0] for x in e}), sorted((x[0], x[2] if x[0] == 'no_carrier' else x[2], x[1]) for x in e))
