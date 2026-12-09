"""Which cell of a body touches / pushes which rider, per slot.  python touch.py PKL BODY"""
import pickle, sys
sys.path.insert(0, '.'); import gen2
from spacetime import nb, sx
d = pickle.load(open(sys.argv[1], 'rb')); b = d.bodies[sys.argv[2]]; P = d.instantiate()
for t in range(6):
    if not b.word[t]: continue
    occ, _ = d.state(P, t)
    for p0, kind in sorted(b.cells.items()):
        pos = b.pos(p0, t)
        for q in nb(pos):
            o = occ.get(q)
            if o and o[0] == 'P' and d.moves(o, t) and o[1] != b.name:
                print(t, p0, kind[0], ('glue' if kind[0] == 'G' else '-'), o[1], 'push' if q == sx(pos, 1) else 'side')
