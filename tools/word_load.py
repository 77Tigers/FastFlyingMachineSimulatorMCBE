"""Realistic load of a 6-slot word set (3.33 bps): the plan with exact single-cell carriers (tools/contact_plans.py)
that minimises, over bodies, carrier cells + riders, plus 4 victim contacts and 2 power blocks.  Every piston needs a
power source by the tools/slot_closure.py rule; a push right after a move is allowed when only the victim carries the
pusher in that slot.  Cells are not shared between lanes, so it is a pessimistic count.  Calibration: the record's
words mmmmww mmwwmm wwmmmm give 15 without power (real PL15, 20 bodies); mmwmmw x3 gives 18 (real ring PL19).
    python tools/word_load.py                       rank all sets of 2-4 words (one body each), < 5 s
    python tools/word_load.py mmmmww,mmmwmw,...     one set: load, and its carry graph for the graph editor"""
import sys, itertools, time, json, subprocess
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
import contact_plans as cp
from slot_closure import Closure
from ortools.sat.python import cp_model
from collections import Counter
def build(words, nseg):
    cl = Closure(words); moves = []
    for b, w in words.items():
        for t in range(6):
            if w[t] != 'm': continue
            alts = []
            for kind, f in (('pull', (t - 1) % 6), ('push', t)):
                if not cl.sources(f, b, kind == 'push'): continue
                o, need = cp.options(words, b, kind, f)
                for cv in cp.covers(o, need, nseg):
                    if kind == 'push' and w[(t - 1) % 6] == 'm' and any(c != b and (t - 1) % 6 in sl for c, d, sl in cv): continue
                    alts.append((kind, f, cv))
            moves.append((b, t, alts))
    return moves
def solve(words, nseg=2, budget=0.3):
    moves = build(words, nseg)
    if not all(a for _, _, a in moves): return None
    m = cp_model.CpModel(); R, U, X = {}, {b: [] for b in words}, []
    for i, (b, t, alts) in enumerate(moves):
        xs = [m.NewBoolVar('') for _ in alts]; m.AddExactlyOne(xs); X.append(xs)
        for v, (kind, f, cv) in zip(xs, alts):
            for c, d, sl in cv:
                U[c].append(v)
                for s in sl: R.setdefault((c, s), []).append(v)
    M = m.NewIntVar(0, 99, '')
    for (c, s), vs in R.items(): m.Add(sum(vs) + sum(U[c]) <= M)
    m.Minimize(M)
    sol = cp_model.CpSolver(); sol.parameters.max_deterministic_time = budget; sol.parameters.num_workers = 1   # same answer every run
    if sol.Solve(m) not in (cp_model.OPTIMAL, cp_model.FEASIBLE): return None
    plan = [(b, t, alts[next(j for j, v in enumerate(xs) if sol.Value(v))]) for (b, t, alts), xs in zip(moves, X)]
    return sol.Value(M) + 6, plan
def arrows(plan):
    a = Counter()
    for b, t, (kind, f, cv) in plan:
        car = [c for c, d, sl in cv if (f - 1) % 6 in sl]
        by = car[0] if car else cv[0][0]
        if by == b:
            o = [c for c, d, sl in cv if c != b]; by = o[0] if o else b
        if by != b: a[f"{by}{'>' if kind == 'push' else '<'}{b}"] += 1
    return [f'{k} {n}' for k, n in sorted(a.items())]
if __name__ == '__main__':
    if len(sys.argv) > 1:
        for spec in sys.argv[1:]:
            r = solve(dict(zip('ABCDEFGH', spec.split(','))), nseg=3, budget=1.0)
            print(spec, 'no plan' if not r else f'load {r[0]}  ' + json.dumps({'arrows': arrows(r[1])}))
        sys.exit()
    W = sorted({''.join(p) for p in itertools.product('mw', repeat=6) if ''.join(p).count('m') == 4})
    rot = lambda w, k: w[k:] + w[:k]
    canon = lambda ws: min(tuple(sorted(rot(w, k) for w in ws)) for k in range(6))
    t0 = time.time(); seen, res = set(), []
    for n in (2, 3, 4):
        for ws in itertools.combinations_with_replacement(W, n):
            c = canon(ws)
            if c in seen: continue
            seen.add(c)
            r = solve(dict(zip('ABCD', c)), budget=0.05 if n == 4 else 0.1)
            if r: res.append((r[0], c, arrows(r[1])))
            if time.time() - t0 > 5: break
    res.sort()
    print(round(time.time() - t0, 1), 's', len(seen), 'sets,', len(res), 'with plans')
    for L, c, a in res[:12]: print(L, ' '.join(c), json.dumps(a))
