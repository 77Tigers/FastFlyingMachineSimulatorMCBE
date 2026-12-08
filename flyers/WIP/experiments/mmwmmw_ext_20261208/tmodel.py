"""Exact single-template model for a screw chain (every body = image of template X0).
Variables: extra glue cells of the template in a box.  Single-cell effects from the checker (allowed map),
pair conflicts from geometry (overlap, same-material contact, pushing into another body), connectivity by flow
from the core connector.  Minimise cells; verify with the checker; lazy no-goods on residual errors.
Every CP-SAT solve is capped (default 4 s)."""
import sys, time, itertools
from ortools.sat.python import cp_model
from nb import *
from join import errs as _errs0, comps, NB6
from chain import Dc, word

def body_pos_fn(delta):
    """returns pos(p, k, t): slot-t position of template cell p in body X_k."""
    cache = {}
    def pos(p, k, t):
        key = (p, k)
        if key not in cache:
            cache[key] = list(images({p: G}, delta, k))[0]
        q = cache[key]
        return (q[0] + Dc(k % 3)[t], q[1], q[2])
    return pos

def pair_conflicts(cand, delta, K=3):
    """pairs (p, q) of template cells that cannot coexist (p in X0, q in X_k, k != 0)."""
    pos = body_pos_fn(delta)
    out = set()
    # index cand positions per (k, t)
    for k in [j for j in range(-K, K + 1) if j != 0]:
        for t in range(6):
            m0 = word(0)[t]; mk = word(k % 3)[t]
            idx = {pos(q, k, t): q for q in cand}
            for p in cand:
                P = pos(p, 0, t)
                hits = []
                if P in idx: hits.append(idx[P])
                if k % 2 == 0:
                    for d in NB6:
                        r = add(P, d)
                        if r in idx: hits.append(idx[r])
                if m0 and add(P, (1, 0, 0)) in idx: hits.append(idx[add(P, (1, 0, 0))])
                if mk and add(P, (-1, 0, 0)) in idx: hits.append(idx[add(P, (-1, 0, 0))])
                for q in hits:
                    out.add((min(p, q), max(p, q)))
    return out

errs = _errs0
def solve(tmpl, delta, box_pad=2, budget=4.0, n=7, extra_box=None, verbose=True, maxcells=None, root=(0, 0, 0), ignore_nc=False, pb=None):
    T0 = time.time()
    _errs = _errs0
    def errs(t, delta, n):
        e, d = _errs(t, delta, n, pb)
        return ([q for q in e if not (ignore_nc and (q[0] == 'no_carrier' or (q[0] == 'power' and q[3] == 'off')))], d)
    e0, _ = errs(tmpl, delta, n)
    if e0:
        print('kit not clean:', e0[:5]); return None
    xs = [p[0] for p in tmpl]; ys = [p[1] for p in tmpl]; zs = [p[2] for p in tmpl]
    lo = (min(xs) - box_pad, min(ys) - box_pad, min(zs) - box_pad)
    hi = (max(xs) + box_pad, max(ys) + box_pad, max(zs) + box_pad)
    if extra_box: lo, hi = extra_box
    box = [(x, y, z) for x in range(lo[0], hi[0] + 1) for y in range(lo[1], hi[1] + 1) for z in range(lo[2], hi[2] + 1)]
    ok = []
    for p in box:
        if p in tmpl: continue
        t = dict(tmpl); t[p] = G
        e, _ = errs(t, delta, n)
        if not e: ok.append(p)
    T1 = time.time()
    cand = list(tmpl) + ok
    # pair conflicts among cand (kit-kit pairs must be absent already)
    pc = pair_conflicts(cand, delta)
    kit = set(tmpl)
    pc = {(a, b) for (a, b) in pc if not (a in kit and b in kit)}
    T2 = time.time()
    if verbose: print(f'box {len(box)} ok {len(ok)} pairs {len(pc)}  [{T1-T0:.1f}s, {T2-T1:.1f}s]')
    nogoods = []
    for it in range(30):
        m = cp_model.CpModel()
        x = {p: m.NewBoolVar(str(p)) for p in cand}
        for p in kit: m.Add(x[p] == 1)
        for a, b in pc: m.AddBoolOr([x[a].Not(), x[b].Not()])
        for ng in nogoods: m.AddBoolOr([x[p].Not() for p in ng])
        glue = {p for p in cand if p not in kit or tmpl[p] == G}
        N = len(cand)
        arcs = {}
        S = set(cand)
        for p in cand:
            if p not in glue: continue          # flow leaves only through glue
            for d in NB6:
                r = add(p, d)
                if r in S:
                    arcs[(p, r)] = m.NewIntVar(0, N, '')
                    m.Add(arcs[(p, r)] <= N * x[p]); m.Add(arcs[(p, r)] <= N * x[r])
        for p in cand:
            inn = [v for (a, b), v in arcs.items() if b == p]
            out = [v for (a, b), v in arcs.items() if a == p]
            if p == root:
                continue
            m.Add(sum(inn) - sum(out) == x[p])
        if maxcells: m.Add(sum(x.values()) <= maxcells)
        m.Minimize(sum(x.values()))
        s = cp_model.CpSolver(); s.parameters.max_time_in_seconds = budget; s.parameters.num_workers = 8
        st = s.Solve(m)
        if st not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
            print('iter', it, s.StatusName(st), f'{time.time()-T0:.1f}s'); return None
        sol = {p: tmpl.get(p, G) for p in cand if s.Value(x[p])}
        e, d = errs(sol, delta, n)
        print('iter', it, s.StatusName(st), 'cells', len(sol), 'bound', s.BestObjectiveBound(), 'errs', len(e), f'{time.time()-T0:.1f}s')
        if not e:
            return sol, d
        # no-good: extra cells whose image lies near an error position
        bad = set()
        pos = body_pos_fn(delta)
        for er in e:
            locs = [v for v in er if isinstance(v, tuple) and len(v) == 3 and all(isinstance(c, int) for c in v)]
            t = er[1]
            for p in sol:
                if p in kit: continue
                for k in range(-3, 4):
                    P = pos(p, k, t)
                    if any(sum(abs(P[i] - L[i]) for i in range(3)) <= 1 for L in locs): bad.add(p)
        if not bad:
            print('cannot localise', e[:3]); return sol, d
        nogoods.append(sorted(bad))
        if verbose: print('  nogood', len(bad), e[:2])
    return None
