import sys
import sys
from d6route import *
from spacetime import nb
def why(d, pname, t, bodies=None):
    p = [q for q in d.pistons if q.name == pname][0]
    pos = p.P[t]; base = {repr(e) for e in d.check()}
    for b, B in d.bodies.items():
        if bodies and b not in bodies: continue
        if not B.word[t]: continue
        for q in nb(pos) + [sx(pos, -1)]:
            c = sx(q, -B.D[t])
            if c in B.cells: print(' ', b, c, 'already'); continue
            B.cells[c] = ('G',); e = [x for x in d.check() if repr(x) not in base and x[0] != 'no_carrier']; del B.cells[c]
            print(' ', b, 'slot0', c, e[:3])
if __name__ == '__main__':
    A = build(C0 + mods()); d = A.d
    why(d, sys.argv[1], int(sys.argv[2]))
