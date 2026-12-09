"""Build the twin-engine flyer for one clamp candidate (k, h0, p, s, stub, (Y2, Z2)) and save it."""
import sys, collections
sys.path.insert(0, '../../../../..'); sys.path.insert(0, '.')
from fastflyer import Flyer, Kind, Block
from occw import S
X = (1, 0, 0)
def add(a, b, k=1): return (a[0] + k * b[0], a[1] + k * b[1], a[2] + k * b[2])
SL, HO_, RB = Block(Kind.SLIME), Block(Kind.HONEY), Block(Kind.REDSTONE_BLOCK)
def build(c, out, limit=22, plate_mat='S', clamps=True):
    k, h0, p, s, stub, (Y2, Z2) = c
    h = add(h0, X, 4); r = add(add(h, p, -1), s, -1)
    R = lambda q: (q[0], Y2 - q[1], Z2 - q[2])
    plate = {r: RB}
    PG = SL if plate_mat == 'S' else HO_
    for kk in (1, -1, -2, -3): plate[add(r, X, kk)] = PG
    c1 = add(add(r, p), X); c2 = add(add(r, s), X, -3)
    for q in (c1, c2, R(c1), R(c2)): plate[q] = PG
    E = Flyer.load('eng.flyer')
    # eng.flyer coords == run coords at tick 0?  align with S[0]
    fb = dict(E.blocks()); assert set(fb) == set(S[0]), 'eng.flyer frame differs from snapshots'
    O6 = Flyer.load('eng_t6.flyer'); ob = dict(O6.blocks())
    mins = lambda P: tuple(min(q[i] for q in P) for i in range(3))
    off = tuple(a - b for a, b in zip(mins(S[6]), mins(ob)))
    assert {add(q, off) for q in ob} == set(S[6]), 'tick-6 frame'
    O6.mirror('y'); O6.mirror('z')
    nO = len(list(O6.blocks()))
    E.paste(O6, (off[0] - 2, Y2 - off[1], Z2 - off[2]), overwrite=False)
    assert len(list(E.blocks())) == len(fb) + nO, 'E/O overlap'
    if not clamps: E.push_limit = limit; E.save(out); return
    # stubs (honey of B11 at tick 0) and pistons at tick 0
    for q in stub:
        E.set(q, HO_)
        E.set(R(add(q, X, 3 - 2)), HO_)        # B11' at tick 0 = B11 at tick 6 (+3) mirrored, x-2
    for q, st in ((add(r, p), False), (add(r, s), True)):
        E.set(add(q, X, -4), Block.piston(1 if st else 0, sticky=st))
        E.set(add(R(q), X, -2 - 1), Block.piston(1 if st else 0, sticky=st))
    for q, b in plate.items(): E.set(add(q, X, -2), b)
    E.push_limit = limit
    E.save(out)
if __name__ == '__main__':
    import pickle
    ok = pickle.load(open(sys.argv[1], 'rb'))
    i = int(sys.argv[2]); build(ok[i], sys.argv[3], int(sys.argv[4]) if len(sys.argv) > 4 else 22)
    print(ok[i])
