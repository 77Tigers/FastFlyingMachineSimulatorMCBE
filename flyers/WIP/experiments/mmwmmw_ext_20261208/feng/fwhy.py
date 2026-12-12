"""Why does piston PN have no carrier candidate at slot T?  usage: python fwhy.py IN.pkl PN T"""
import sys, pathlib, pickle
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[4] / 'tools'))
from spacetime import nb, sx
from feng3 import allowed as lattice_ok
d = pickle.load(open(sys.argv[1], 'rb')); pn = sys.argv[2]; T = int(sys.argv[3])
P = {p.name: p for p in d.instantiate()}[pn]
print(pn, 'f', P.f, [P.P[t] for t in range(6)])
base = {repr(e) for e in d.check()}
for q in nb(P.P[T]):
    for b, B in d.bodies.items():
        if not B.word[T]: continue
        c = sx(q, -B.D[T])
        if c in B.cells or not lattice_ok(b, c): continue
        B.cells[c] = ('G',); e = [x for x in d.check() if repr(x) not in base and x[0] != 'power']; del B.cells[c]
        print(' ', q, b, c, [x[:4] for x in e][:3])
