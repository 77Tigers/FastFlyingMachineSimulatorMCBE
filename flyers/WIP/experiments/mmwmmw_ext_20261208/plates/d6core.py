"""Carrier feasibility core for a D6 design: candidates cached per body (each run < 5 s), then CP-SAT with one
assumption literal per need -> infeasible core.   python d6core.py gen B | core"""
import sys, time, pickle, os
from d6route import *
from spacetime_route import _box, NB6
from ortools.sat.python import cp_model
PK = 'd6core.pkl'
def boxes(d, A, m=1):
    box = {}
    for k, b in d.bodies.items():
        cs = list(b.cells) + [p.P[0] for p in d.pistons if HOST.get(p.f) == k]
        for p in d.pistons:
            if p.f in HOST: continue
            for t, o in (carriable(A, p.name) or {}).items(): cs += [c for bb, c in o if bb == k]
        box[k] = tuple((min(c[i] for c in cs) - m, max(c[i] for c in cs) + m) for i in range(3))
    return box
if __name__ == '__main__':
    A = build(mods()); d = A.d
    db = pickle.load(open(PK, 'rb')) if os.path.exists(PK) else {}
    if db.get('pick') != mods(): db = {'pick': mods(), 'cand': {}}
    base = d.check(); bk = {repr(e) for e in base}
    need = {(e[2], e[1]) for e in base if e[0] == 'no_carrier'}
    if sys.argv[1] == 'gen':
        T = time.time(); b = sys.argv[2]; body = d.bodies[b]; bx = boxes(d, A)[b]; out = {}
        for p in _box(bx):
            if p in body.cells: continue
            body.cells[p] = ('G',); e = d.check(); del body.cells[p]
            if any(repr(x) not in bk for x in e): continue
            out[p] = need - {(x[2], x[1]) for x in e if x[0] == 'no_carrier'}
        db['cand'][b] = out; print(b, len(out), round(time.time() - T, 1))
    else:
        items = [(b, p) for b in db['cand'] for p in db['cand'][b]]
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
        m = cp_model.CpModel(); x = {k: m.NewBoolVar('') for k in items}
        for a, c in conf: m.AddBoolOr([x[a].Not(), x[c].Not()])
        for k in items:
            k2 = tie(*k)
            if k2 != k: m.Add(x[k] == x[k2]) if k2 in x else m.Add(x[k] == 0)
        lits = {}
        for nd in sorted(need):
            fx = [x[k] for k in items if nd in db['cand'][k[0]][k[1]]]
            l = m.NewBoolVar(str(nd)); lits[l.Index()] = nd
            m.AddBoolOr(fx).OnlyEnforceIf(l); m.AddAssumption(l)
        s = cp_model.CpSolver(); s.parameters.max_time_in_seconds = 4
        r = s.Solve(m); print(s.StatusName(r))
        if r == cp_model.INFEASIBLE: print('core', [lits[i] for i in s.SufficientAssumptionsForInfeasibility()])
    pickle.dump(db, open(PK, 'wb'))
