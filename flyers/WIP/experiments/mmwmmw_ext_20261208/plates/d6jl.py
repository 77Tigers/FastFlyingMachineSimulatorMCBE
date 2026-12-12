"""Joint carrier choice with a load objective (d6joint2 + riders): minimise max over (body, move slot) of
cells + chosen carriers + riders (moving pistons next to the body's glue, as spacetime.loads counts them, without
chains), then the distance-weighted carrier cost.  No connectivity, so L is a lower estimate.  < 5 s.
   python d6jl.py PICK"""
import sys, time
from d6s import *
from d6joint2 import tie, BW
from spacetime_route import NB6
from spacetime import nb as _nb
from ortools.sat.python import cp_model
RES = {}
def mst_extra(cells):
    """Manhattan MST over the cells, sum of (edge - 1): extra glue a Steiner connection needs (estimate)."""
    cs = list(cells)
    if len(cs) < 2: return 0
    D = lambda a, b: sum(abs(a[i] - b[i]) for i in range(3))
    inT = {cs[0]}; best = {c: D(c, cs[0]) for c in cs[1:]}; tot = 0
    while best:
        c = min(best, key=best.get); tot += best.pop(c) - 1; inT.add(c)
        for o in best: best[o] = min(best[o], D(o, c))
    return tot
CONN = float(__import__('os').environ.get('D6CONN', '1'))
def jointL(mods, budget=2.0, Lmax=None):
    A = build(mods); d = A.d
    P = d.pistons
    base = d.check(); bk = {repr(e) for e in base}
    need = {(e[2], e[1]) for e in base if e[0] == 'no_carrier'}
    cells = set()
    for p in d.pistons:
        for t in range(6):
            if p.frozen(t) or (p.name, t) not in need: continue
            for q in _nb(p.P[t]) + [sx(p.P[t], -1)]:
                for b, B in d.bodies.items():
                    if B.word[t]: cells.add((b, sx(q, -B.D[t])))
    cand = {}
    for (b, c) in cells:
        B = d.bodies[b]
        if c in B.cells: continue
        B.cells[c] = ('G',); e = d.check(); del B.cells[c]
        if any(repr(x) not in bk for x in e): continue
        got = need - {(x[2], x[1]) for x in e if x[0] == 'no_carrier'}
        if got: cand[(b, c)] = got
    items = list(cand)
    def pos(b, c, t): return sx(c, d.bodies[b].D[t])
    conf = set()
    for t in range(6):
        where = {}
        for k in items: where.setdefault(pos(*k, t), []).append(k)
        for (b, c) in items:
            Pp = pos(b, c, t); mat = d.bodies[b].mat; mv = d.bodies[b].word[t]
            for k2 in where.get(Pp, []):
                if k2[0] != b: conf.add(tuple(sorted([(b, c), k2])))
            for dd in NB6:
                for k2 in where.get(add(Pp, dd), []):
                    if k2[0] == b: continue
                    if d.bodies[k2[0]].mat == mat or (mv and dd == (1, 0, 0)): conf.add(tuple(sorted([(b, c), k2])))
    m = cp_model.CpModel(); x = {k: m.NewBoolVar('') for k in items}
    for a, c in conf: m.AddBoolOr([x[a].Not(), x[c].Not()])
    for k in items:
        k2 = tie(*k)
        if k2 != k: m.Add(x[k] == x[k2]) if k2 in x else m.Add(x[k] == 0)
    for nd in need:
        fx = [x[k] for k in items if nd in cand[k]]
        m.AddBoolOr(fx) if fx else m.AddBoolOr([])
    L = m.NewIntVar(0, 200, 'L'); loads = {}
    for b, B in d.bodies.items():
        glue = [c for c, kk in B.cells.items() if kk[0] == 'G']
        mine = [k for k in items if k[0] == b]
        fx = list(B.cells); extra = int(CONN * mst_extra(fx))
        dk = {k: min(sum(abs(k[1][i] - q[i]) for i in range(3)) for q in fx) - 1 for k in mine}
        for t in range(6):
            if not B.word[t]: continue
            fixed = {pos(b, c, t) for c in glue}
            r0, zs = 0, []
            for p in P:
                if p.frozen(t): continue
                ad = set(_nb(p.P[t]))
                if ad & fixed: r0 += 1; continue
                ks = [x[k] for k in mine if pos(*k, t) in ad]
                if ks:
                    z = m.NewBoolVar('')
                    for v in ks: m.AddImplication(v, z)
                    zs.append(z)
            ld = len(B.cells) + extra + sum((1 + int(CONN * dk[k])) * x[k] for k in mine) + r0 + sum(zs)
            m.Add(L >= ld); loads[(b, t)] = ld
    if Lmax: m.Add(L <= Lmax)
    def w(k):
        b, c = k; g = [q for q, kk in d.bodies[b].cells.items() if kk[0] == 'G']
        return (1 + 3 * (min(sum(abs(c[i] - q[i]) for i in range(3)) for q in g) - 1)) * BW.get(b, 1)
    m.Minimize(1000 * L + sum(w(k) * v for k, v in x.items()))
    s = cp_model.CpSolver(); s.parameters.max_time_in_seconds = budget
    r = s.Solve(m)
    if r not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        return (False if r == cp_model.INFEASIBLE else None), None, None
    RES['loads'] = {k: s.Value(v) for k, v in loads.items()}
    return True, [k for k in items if s.Value(x[k])], s.Value(L)
if __name__ == '__main__':
    import importlib
    T = time.time(); mods = importlib.import_module(sys.argv[1]).MODS
    ok, sol, L = jointL(mods, budget=3.0)
    print(ok, L, len(sol or []), round(time.time() - T, 1))
    if ok:
        for b in ('P', 'Q', 'T1', 'T4'):
            print(b, [RES['loads'].get((b, t)) for t in range(6)])
