"""Slot plans with exact single-cell carriers, and the contact graph each plan needs.

Usage: python tools/contact_plans.py BODY [BODY ...] [--nseg N] [--forbid A-B,C-D] [--only A,B] [--budget SEC] [--all-graphs]
                                    [--cap NAME=K@s1.s2,...] [--power] [--load] [--ring] [--arrows]
       python tools/contact_plans.py --rank [--ring]      rank sets of 2-4 words by --power --load (rings: in every order), stops after 5 s
  BODY = NAME=WORD (m / w per slot) or a preset of tools/slot_closure.py (M0-M2, T0-T5).

Model (tools/spacetime.py reduced to x and slots, as in tools/carry_table.py):
  - a body moving in slot t needs a pull fired at t-1, or a push fired at t; when it moved at t-1 too, only the
    victim may carry the pusher in t-1 (race rule; bank/pl33/two_body_3bps does it);
  - the piston is frozen in f and f+1 and moves +1 in the other slots; at f it is at the victim's contact - 1
    (pusher) or + 3 (sticky);
  - a carrier is one glue cell of a body C, at a fixed x in C's frame, beside the piston's lane.  It touches the
    piston at the start of every slot where both are at the same x (also when that offset comes back later in the
    cycle), and carries it in those slots where both move.  It is invalid when it touches at the start of f while C
    moves (it could drag the unfired piston), except a pusher's own victim;
  - a piston's cover is a set of at most N such cells (N = --nseg, default 3) whose carried slots are exactly its
    four move slots, each cell needed.
CP-SAT picks one push / pull and one cover per move so that the largest number of pistons carried by one body in
one slot is smallest (riders, as in slot_closure --assign; power is not modelled).
--power: every piston needs a power source (the tools/slot_closure.py rule).  --load: minimise carrier cells + riders
on the worst body instead, and print it + 6 (4 victim contacts, 2 power blocks) as an estimate of the real load; cells
are not shared between lanes, so it is pessimistic.  It fits the bank: mmwmmw x3 gives 18 (real rings 19), the
record's words mmmmww mmwwmm wwmmmm 15 without --power (real 15, 20 bodies).  --ring: bodies carry only their
neighbours in the order given (a sparse layout).  --arrows: the plan as a carry graph for the graph editor.
Output: that floor, the plan, the riders per body and slot, and the contact graph: pairs {carrier, victim} with
carrier != victim.  --only plans the moves of those bodies only (the others are carriers, e.g. a helper's
spatial neighbours: a local closure test).  --forbid removes pairs from the graph (a cover touching a forbidden pair is not allowed), to ask
what a layout without that contact costs; --cap M0=2@1.4 lets body M0 carry only in slots 1 and 4, at most 2 pistons
per slot (spare capacity of a body whose load is fixed elsewhere, e.g. a ring under a front); --all-graphs lists the floor for every minimal contact graph found by
repeatedly forbidding one pair of the current optimum (small word sets only).
Why the graph matters: with bodies one per (y, z) column, the contact graph is drawn in the plane, and a 2-fold
symmetry (rot180 or mirror, body k -> its image) must map the outer face to itself.  The six-phase wmwmmm screw
needs the octahedron (no face fixed by k -> k+3) and the 4-word front {wmwmmm, mmmwmw, mwmwmm, wmmmwm} needs K4 (its
outer triangle would need a fixed body): neither has a symmetric planar layout.  See
flyers/WIP/experiments/mmwmmw_ext_20261208/NOTES.md (12-10 ~01:25 and later)."""
import itertools
import sys
import time

from slot_closure import PRESETS


def track(f, xf):
    mv = [0 if t in (f, (f + 1) % 6) else 1 for t in range(6)]
    g = {f: xf}
    for t in range(f + 1, 7): g[t] = g[t - 1] + mv[t - 1]
    for t in range(f - 1, -1, -1): g[t] = g[t + 1] - mv[t]
    return [g[t] for t in range(6)], mv


def options(words, victim, kind, f):
    """single-cell carry options (carrier, x offset at slot 0, carried slots) for one piston"""
    D = {b: [sum(1 for s in w[:t] if s == 'm') for t in range(6)] for b, w in words.items()}
    xs, mv = track(f, D[victim][f] + (-1 if kind == 'push' else 3))
    out = []
    for c, w in words.items():
        for d in range(-10, 11):
            meet = [t for t in range(6) if d + D[c][t] == xs[t]]
            if not meet: continue
            if f in meet and w[f] == 'm' and not (kind == 'push' and c == victim): continue
            car = tuple(t for t in meet if w[t] == 'm' and mv[t])
            if car: out.append((c, d, car))
    return out, tuple(t for t in range(6) if mv[t])


def covers(opts, need, nseg):
    out = []
    for n in range(1, nseg + 1):
        for c in itertools.combinations(opts, n):
            u = set().union(*(set(o[2]) for o in c))
            if u != set(need): continue
            if any(set().union(*(set(o[2]) for o in c if o is not p)) == set(need) for p in c): continue
            out.append(c)
    return out


def build(words, nseg, only=None, power=False):
    if power:
        from slot_closure import Closure
        cl = Closure(words)
    moves = []
    for b, w in words.items():
        if only and b not in only: continue
        for t in range(6):
            if w[t] != 'm': continue
            alts = []
            for kind, f in (('pull', (t - 1) % 6), ('push', t)):
                if power and not cl.sources(f, b, kind == 'push'): continue
                o, need = options(words, b, kind, f)
                for cv in covers(o, need, nseg):
                    if kind == 'push' and w[(t - 1) % 6] == 'm' and any(c != b and (t - 1) % 6 in sl for c, d, sl in cv): continue
                    alts.append((kind, f, cv))
            moves.append((b, t, alts))
    return moves


def solve(words, moves, forbid=frozenset(), budget=5.0, cap=None, load=False):
    """load: minimise carrier cells + riders of the worst body (deterministic) instead of riders"""
    cap = cap or {}
    from ortools.sat.python import cp_model
    m = cp_model.CpModel()
    X, R, U = [], {}, {b: [] for b in words}
    for i, (b, t, alts) in enumerate(moves):
        xs = []
        for j, (kind, f, cv) in enumerate(alts):
            if any(frozenset((o[0], b)) in forbid for o in cv if o[0] != b): continue
            if any(o[0] in cap and not set(o[2]) <= cap[o[0]][1] for o in cv): continue
            v = m.NewBoolVar(f'x{i}_{j}'); xs.append((j, v))
            for c, d, sl in cv:
                U[c].append(v)
                for s in sl: R.setdefault((c, s), []).append(v)
        if not xs: return None
        m.AddExactlyOne(v for _, v in xs); X.append(xs)
    M = m.NewIntVar(0, 64, 'M')
    for (c, sl), vs in R.items():
        if c in cap: m.Add(sum(vs) <= cap[c][0])
        else: m.Add(sum(vs) + (sum(U[c]) if load else 0) <= M)
    m.Minimize(M)
    s = cp_model.CpSolver()
    if load: s.parameters.max_deterministic_time = budget; s.parameters.num_workers = 1   # same answer every run
    else: s.parameters.max_time_in_seconds = budget; s.parameters.num_workers = 8
    st = s.Solve(m)
    if st not in (cp_model.OPTIMAL, cp_model.FEASIBLE): return None
    plan = []
    for (b, t, alts), xs in zip(moves, X):
        j = next(j for j, v in xs if s.Value(v)); plan.append((b, t, alts[j]))
    riders = {}
    for b, t, (kind, f, cv) in plan:
        for c, d, sl in cv:
            for x in sl: riders[(c, x)] = riders.get((c, x), 0) + 1
    graph = frozenset(frozenset((c, b)) for b, t, (kind, f, cv) in plan for c, d, sl in cv if c != b)
    return s.Value(M), plan, riders, graph, s.StatusName(st)


def gname(g): return ' '.join(sorted('-'.join(sorted(p)) for p in g))


def arrows(plan):
    """the plan as graph editor arrows: a piston is brought by what carries it just before it fires"""
    from collections import Counter
    a = Counter()
    for b, t, (kind, f, cv) in plan:
        car = [c for c, d, sl in cv if (f - 1) % 6 in sl]
        by = car[0] if car else cv[0][0]
        if by == b:
            o = [c for c, d, sl in cv if c != b]; by = o[0] if o else b
        if by != b: a[f"{by}{'>' if kind == 'push' else '<'}{b}"] += 1
    return [f'{k} {n}' for k, n in sorted(a.items())]


def ring_forbid(names):
    return {frozenset(p) for p in itertools.combinations(names, 2)} - {frozenset((names[i], names[i - 1])) for i in range(len(names))}


def rank(ring, budget=5.0):
    W = sorted({''.join(p) for p in itertools.product('mw', repeat=6) if ''.join(p).count('m') == 4})
    rot = lambda w, k: w[k:] + w[:k]
    def key(order):   # the same set (or ring) up to a time shift, and for a ring up to turning and mirroring it
        if not ring: return min(tuple(sorted(rot(w, k) for w in order)) for k in range(6))
        seqs = [order[i:] + order[:i] for i in range(len(order))]
        return min(tuple(rot(w, k) for w in q) for s in seqs for q in (s, s[::-1]) for k in range(6))
    t0, seen, res, done = time.time(), set(), [], True
    for ws in (c for n in (2, 3, 4) for c in itertools.combinations_with_replacement(W, n)):
        if time.time() - t0 > budget: done = False; break
        for order in (itertools.permutations(ws) if ring else [ws]):
            c = key(order)
            if c in seen: continue
            seen.add(c)
            words = dict(zip('ABCD', c))
            r = solve(words, build(words, 3, power=True), ring_forbid(list(words)) if ring else frozenset(), 0.05, load=True)
            if r: res.append((r[0] + 6, c, arrows(r[1])))
    print(f'{time.time() - t0:.1f}s {len(seen)} sets, {len(res)} with plans' + (' (rings)' if ring else '') + ('' if done else ', stopped at the time limit'))
    import json
    for L, c, a in sorted(res)[:10]: print(L, ' '.join(c), json.dumps({'arrows': a}))


def main(argv):
    args, nseg, forbid, budget, allg, only, cap = [], 3, set(), 5.0, False, None, {}
    flags = {a for a in argv if a in ('--power', '--load', '--ring', '--arrows', '--rank')}
    if '--rank' in flags: return rank('--ring' in flags)
    it = iter(a for a in argv if a not in flags)
    for a in it:
        if a == '--nseg': nseg = int(next(it))
        elif a == '--forbid': forbid = {frozenset(p.split('-')) for p in next(it).split(',') if p}
        elif a == '--budget': budget = float(next(it))
        elif a == '--all-graphs': allg = True
        elif a == '--only': only = set(next(it).split(','))
        elif a == '--cap':
            for c in next(it).split(','):
                n, _, r = c.partition('='); k, _, sl = r.partition('@')
                cap[n] = (int(k), {int(x) for x in sl.split('.')} if sl else set(range(6)))
        else: args.append(a)
    words = {}
    for a in args:
        n, _, w = a.partition('=')
        words[n] = w if w else PRESETS[n]
    t0 = time.time()
    if '--ring' in flags: forbid |= ring_forbid(list(words))
    moves = build(words, nseg, only, '--power' in flags)
    print('moves', len(moves), 'alternatives', sum(len(a) for _, _, a in moves), '%.1fs' % (time.time() - t0))
    r = solve(words, moves, frozenset(forbid), budget, cap, '--load' in flags)
    if not r: print('no plan' + (' without ' + gname(forbid) if forbid else '')); return
    M, plan, riders, graph, st = r
    print(('load estimate %d (cells + riders %d)' % (M + 6, M) if '--load' in flags else 'rider floor %d' % M), st, 'contact graph', gname(graph))
    if '--arrows' in flags:
        import json
        print(json.dumps({'arrows': arrows(plan)}))
    for b, t, (kind, f, cv) in plan:
        print(f'  {b}@{t}: {kind} fired {f}  ' + ' + '.join(f'{c}[x{d:+d}]{set(sl)}' for c, d, sl in cv))
    for b, w in words.items():
        if not any((b, t) in riders for t in range(6)): continue
        print(f'  riders {b}:', {t: riders.get((b, t), 0) for t in range(6) if w[t] == 'm'})
    if allg:
        seen, todo = {graph: M}, [frozenset(forbid)]
        while todo and time.time() - t0 < budget * 4:
            fb = todo.pop()
            r = solve(words, moves, fb, budget, cap)
            if not r: continue
            if r[3] not in seen: seen[r[3]] = r[0]
            for p in r[3]:
                nf = fb | {p}
                if nf not in todo: todo.append(nf)
        for g, v in sorted(seen.items(), key=lambda kv: kv[1]): print('  floor', v, 'graph', gname(g))


if __name__ == '__main__':
    main(sys.argv[1:])
