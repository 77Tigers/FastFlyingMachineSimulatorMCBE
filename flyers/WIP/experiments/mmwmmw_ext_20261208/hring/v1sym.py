"""Symmetric version of v1add: pusher pairs (X_i, X_i+3) get image helper cells under (x, y, z) -> (x, 5-y, 2-z).
Options per pair: separate helpers (any materials) or one merged helper when the two cells touch."""
import sys, pickle, pathlib, copy, itertools
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[5] / 'tools'))
from spacetime import nb, sx
from v1 import wrot
from v1add import cand_cells, errset
HERE = pathlib.Path(__file__).resolve().parent
def img(c): return (c[0], 5 - c[1], 2 - c[2])
def W(f): return tuple(1 if c == 'm' else 0 for c in wrot(f))

def options(d, p, q):
    for c0 in cand_cells(d, p):
        c1 = img(c0)
        if c1 in nb(c0):
            for m in 'SH': yield [('h_' + p.name, W(p.f), m, [c0, c1])]
        else:
            for m0, m1 in itertools.product('SH', 'SH'):
                yield [('h_' + p.name, W(p.f), m0, [c0]), ('h_' + q.name, W(q.f), m1, [c1])]

def apply(d, opt):
    d2 = copy.deepcopy(d)
    for name, w, m, cells in opt:
        d2.body(name, w, m)
        for c in cells: d2.glue(name, c)
    return d2

if __name__ == '__main__':
    d = pickle.load(open(HERE / 'v1_strip.pkl', 'rb'))
    base = errset(d)
    P = {p.name: p for p in d.instantiate()}
    pairs = [(f'X{i}{l}a', f'X{i+3}{l}a') for i in range(3) for l in 'PQ']
    for a, b in pairs:
        best = None
        for opt in options(d, P[a], P[b]):
            e = errset(apply(d, opt))
            score = (len(e - base), -len(base - e))
            if best is None or score < best[0]: best = (score, opt, e - base)
        print(a, b, best[0], best[1], sorted(best[2])[:3])
        if not best[2]:
            d = apply(d, best[1]); base = errset(d)
    from collections import Counter
    errs = d.check()
    print(Counter(e[0] for e in errs))
    for e in errs[:12]: print(e)
    d.report()
    pickle.dump(d, open(HERE / 'v1_sym.pkl', 'wb'))
