"""Greedy: give every pusher of the stripped ring a 1-cell helper (word wrot(f)), choosing a candidate cell and
material that adds no checker error."""
import sys, pickle, pathlib, copy, itertools
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[5] / 'tools'))
from spacetime import nb, sx
from v1 import wrot
HERE = pathlib.Path(__file__).resolve().parent

def errset(d):
    return {repr(e) for e in d.check()}

def cand_cells(d, p):
    w = tuple(1 if c == 'm' else 0 for c in wrot(p.f))
    D = [sum(w[:t]) for t in range(7)]
    res = {}
    for u in (2, 3, 4):
        t = (p.f + u) % 6
        for q in nb(p.P[t]):
            if q[0] != p.P[t][0]: continue
            res.setdefault(sx(q, -D[t]), set()).add(u)
    return [c for c, us in res.items() if {2, 3} <= us]

if __name__ == '__main__':
    d = pickle.load(open(HERE / 'v1_strip.pkl', 'rb'))
    base = errset(d)
    P = d.instantiate()
    chosen = {}
    for p in P:
        if p.sticky: continue
        best = None
        for c0 in cand_cells(d, p):
            for mat in 'SH':
                d2 = copy.deepcopy(d)
                d2.body('h_' + p.name, tuple(1 if c == 'm' else 0 for c in wrot(p.f)), mat)
                d2.glue('h_' + p.name, c0)
                e = errset(d2)
                new = e - base
                fixed = len(base - e)
                score = (len(new), -fixed)
                if best is None or score < best[0]: best = (score, c0, mat, new)
        print(p.name, best[0], best[1], best[2], sorted(best[3])[:4])
        if not best[3]:
            d.body('h_' + p.name, tuple(1 if c == 'm' else 0 for c in wrot(p.f)), best[2]); d.glue('h_' + p.name, best[1])
            base = errset(d); chosen[p.name] = (best[1], best[2])
    from collections import Counter
    errs = d.check()
    print(Counter(e[0] for e in errs))
    for e in errs[:20]: print(e)
    d.report()
    pickle.dump(d, open(HERE / 'v1_help.pkl', 'wb'))
