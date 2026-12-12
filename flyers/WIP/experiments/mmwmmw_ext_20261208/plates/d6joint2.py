"""Joint carrier feasibility of a D6 module set, restricted to cells next to pistons (fast; no connectivity)."""
import sys, time
from d6s import *
from spacetime_route import NB6
from spacetime import nb as _nb
from ortools.sat.python import cp_model
def tie(b, c):
    return SIG[b], sx(S(c), -Dw(word(WORDS[SIG[b]]), 3))
import os as _os, json as _json
BW = _json.loads(_os.environ.get('D6BW', '{}'))
COST = [0]
def joint(mods, verbose=False, budget=2.0):
    A = build(mods); d = A.d
    base = d.check(); bk = {repr(e) for e in base}
    need = {(e[2], e[1]) for e in base if e[0] == 'no_carrier'}
    cells = set()
    for p in d.pistons:
        for t in range(6):
            if p.frozen(t): continue
            if (p.name, t) not in need: continue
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
    def pos(b, p, t): return sx(p, d.bodies[b].D[t])
    conf = set()
    for t in range(6):
        where = {}
        for k in items: where.setdefault(pos(*k, t), []).append(k)
        for (b, p) in items:
            P = pos(b, p, t); mat = d.bodies[b].mat; mv = d.bodies[b].word[t]
            for k2 in where.get(P, []):
                if k2[0] != b: conf.add(tuple(sorted([(b, p), k2])))
            for dd in NB6:
                for k2 in where.get(add(P, dd), []):
                    if k2[0] == b: continue
                    if d.bodies[k2[0]].mat == mat or (mv and dd == (1, 0, 0)): conf.add(tuple(sorted([(b, p), k2])))
    def solve(needs, obj=True):
        m = cp_model.CpModel(); x = {k: m.NewBoolVar('') for k in items}
        for a, c in conf: m.AddBoolOr([x[a].Not(), x[c].Not()])
        for k in items:
            k2 = tie(*k)
            if k2 != k: m.Add(x[k] == x[k2]) if k2 in x else m.Add(x[k] == 0)
        for nd in needs:
            fx = [x[k] for k in items if nd in cand[k]]
            m.AddBoolOr(fx) if fx else m.AddBoolOr([])
        if obj:
            def w(k):
                b, c = k; g = [q for q, kk in d.bodies[b].cells.items() if kk[0] == 'G']
                return (1 + 3 * (min(sum(abs(c[i] - q[i]) for i in range(3)) for q in g) - 1)) * BW.get(b, 1)
            m.Minimize(sum(w(k) * v for k, v in x.items()))
        s = cp_model.CpSolver(); s.parameters.max_time_in_seconds = budget
        r = s.Solve(m)
        if obj and r in (cp_model.OPTIMAL, cp_model.FEASIBLE): COST[0] = s.ObjectiveValue()
        return r, ([k for k in items if s.Value(x[k])] if r in (cp_model.OPTIMAL, cp_model.FEASIBLE) else None)
    r, sol = solve(sorted(need))
    if sol is not None: return True, sol
    if r != cp_model.INFEASIBLE: return None, []
    core = sorted(need)
    for nd in list(core):
        trial = [c for c in core if c != nd]
        if solve(trial, False)[0] == cp_model.INFEASIBLE: core = trial
    return False, core
    m = cp_model.CpModel(); x = {k: m.NewBoolVar('') for k in items}
    for a, c in conf: m.AddBoolOr([x[a].Not(), x[c].Not()])
    for k in items:
        k2 = tie(*k)
        if k2 != k: m.Add(x[k] == x[k2]) if k2 in x else m.Add(x[k] == 0)
    lits = {}
    for nd in sorted(need):
        fx = [x[k] for k in items if nd in cand[k]]
        l = m.NewBoolVar(str(nd)); lits[l.Index()] = nd
        if fx: m.AddBoolOr(fx).OnlyEnforceIf(l)
        else: m.Add(l == 0)
        m.AddAssumption(l)
    m.Minimize(sum(x.values()))
    s = cp_model.CpSolver(); s.parameters.max_time_in_seconds = budget
    r = s.Solve(m)
    if r in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        return True, [k for k in items if s.Value(x[k])]
    if r == cp_model.INFEASIBLE: return False, [lits[i] for i in s.SufficientAssumptionsForInfeasibility()]
    return None, []
if __name__ == '__main__':
    import importlib
    T = time.time(); mods = importlib.import_module(sys.argv[1]).MODS
    print(joint(mods), round(time.time() - T, 1))
