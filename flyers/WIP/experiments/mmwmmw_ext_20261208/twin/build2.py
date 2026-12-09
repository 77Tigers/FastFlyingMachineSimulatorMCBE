"""Build a twin-engine flyer from a gen.py candidate dict.  python build2.py gen_HOST.pkl I OUT [LIMIT]"""
import sys, pickle
sys.path.insert(0, '../../../../..'); sys.path.insert(0, '.')
from fastflyer import Flyer, Kind, Block
from gen import S, Twin, add, X
def build(c, out, limit=22, clamps=True):
    T = Twin(c['host']); Y2, Z2 = c['Y2'], c['Z2']; fE, fO = T.fE, T.fO
    R = lambda q: (q[0], Y2 - q[1], Z2 - q[2])
    E = Flyer.load('eng.flyer'); fb = dict(E.blocks()); assert set(fb) == set(S[0])
    O6 = Flyer.load('eng_t6.flyer'); ob = dict(O6.blocks())
    mins = lambda P: tuple(min(q[i] for q in P) for i in range(3))
    off = tuple(a - b for a, b in zip(mins(S[6]), mins(ob)))
    O6.mirror('y'); O6.mirror('z'); nO = len(ob)
    E.paste(O6, (off[0] + T.xo, Y2 - off[1], Z2 - off[2]), overwrite=False)
    assert len(list(E.blocks())) == len(fb) + nO, 'E/O overlap'
    if clamps:
        hm = Block(Kind.HONEY if T.mat == 2 else Kind.SLIME)
        pg = Block(Kind.SLIME if T.mat == 2 else Kind.HONEY)
        for q in c['stub']:
            for w in (q, T.ohost(q, 0, Y2, Z2)):
                assert E.get(w).kind == Kind.AIR if hasattr(E.get(w), 'kind') else E.get(w) is None, ('stub on block', w)
                E.set(w, hm)
        for q, st in c['Ep']:
            E.set(add(q, X, T.DE[0] - T.DE[fE]), Block.piston(1 if st else 0, sticky=st))
            E.set(add(R(q), X, T.DP[fO] - T.DP[fE] + T.DO[0] - T.DO[fO]), Block.piston(1 if st else 0, sticky=st))
        for q, k in c['plate'].items():
            E.set(add(q, X, T.DP[0] - T.DP[fE]), Block(Kind.REDSTONE_BLOCK) if k == 'R' else pg)
    E.push_limit = limit; E.save(out)
if __name__ == '__main__':
    ok = pickle.load(open(sys.argv[1], 'rb')); i = int(sys.argv[2])
    build(ok[i], sys.argv[3], int(sys.argv[4]) if len(sys.argv) > 4 else 22); print(ok[i]['k'], ok[i]['stub'], ok[i]['Y2'], ok[i]['Z2'])
