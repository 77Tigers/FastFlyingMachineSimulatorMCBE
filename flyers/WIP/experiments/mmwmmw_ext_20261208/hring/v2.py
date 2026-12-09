"""v2: one helper body per fire slot f (word wrot(f), one material), carrying both pushers fired at f (X_i, X_i+3)
at u2-u4, the two carrier cells joined by a path behind the ring.  Sequential over f, each step <= 5 s."""
import sys, pickle, pathlib, copy, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[5] / 'tools'))
from spacetime import nb, sx
from v1 import wrot
from v1add import cand_cells
from drive import E
from merge import occ_all, free
HERE = pathlib.Path(__file__).resolve().parent
def img(c): return (c[0], 5 - c[1], 2 - c[2])
def W(f): return tuple(1 if c == 'm' else 0 for c in wrot(f))

def path_join(d, name, a, b, budget, xmin=-10):
    """shortest path of new cells (body frame) from cell a to cell b, re-banning failures"""
    t0 = time.time(); base = set(E(d)); ban = set(); D = d.bodies[name].D
    while time.time() - t0 < budget:
        occ = occ_all(d)
        prev = {a: None}; q = [a]; hit = False
        while q and not hit:
            nq = []
            for c in q:
                for n in nb(c):
                    if n in prev or n in ban or n[0] < xmin or n[0] > max(a[0], b[0]): continue
                    if n == b: prev[n] = c; hit = True; break
                    if not free(d, occ, D, n, {name}): continue
                    prev[n] = c; nq.append(n)
                if hit: break
            q = nq
        if not hit: return None
        path = []; c = prev[b]
        while c != a: path.append(c); c = prev[c]
        d2 = copy.deepcopy(d)
        for c in path: d2.glue(name, c)
        bad = set(E(d2)) - base
        if not bad: return d2
        # ban the path cells named in the errors, else all
        named = {c for c in path if any(repr(sx(c, D[t])) in e for e in bad for t in range(6))}
        ban |= named or set(path)
    return None

if __name__ == '__main__':
    d = pickle.load(open(HERE / 'v1_strip.pkl', 'rb'))
    P = {p.name: p for p in d.instantiate()}
    fires = {}
    for p in P.values():
        if not p.sticky: fires.setdefault(p.f, []).append(p.name)
    for f in sorted(fires):
        names = sorted(fires[f]); a = P[names[0]]
        t0 = time.time(); done = False
        base = set(E(d))
        for c0 in cand_cells(d, a):
            for m in 'SH':
                if time.time() - t0 > 5: break
                d2 = copy.deepcopy(d); hn = f'H{f}'
                d2.body(hn, W(f), m); d2.glue(hn, c0); d2.glue(hn, img(c0))
                e = set(E(d2))
                if e - base: continue
                if any(x in e for x in base if f"'{names[0]}'" in x or f"'{names[1]}'" in x and 'no_carrier' in x): pass
                d3 = path_join(d2, hn, c0, img(c0), 5 - (time.time() - t0))
                if d3 is None: continue
                d = d3; done = True; print(f, names, m, c0, 'cells', len(d.bodies[hn].cells)); break
            if done: break
        if not done: print(f, names, 'FAILED')
    errs = d.check()
    from collections import Counter
    print(Counter(e[0] for e in errs)); d.report()
    pickle.dump(d, open(HERE / 'v2.pkl', 'wb'))
