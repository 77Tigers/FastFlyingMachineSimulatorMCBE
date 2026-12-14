"""Fewest glue and power blocks a segment S needs, given the timing of the pistons that act on it (in) and that it
brings (out).    python flyers/WIP/experiments/pl_from_graph_20261214/segment_puzzle.py CASES.json [--reach L] [--only TEXT] [-v]
Cases come from cases.mjs.  Frame: S stands still, x along the flight, lanes are (y, z).  Contacts of pistons that act on S
are at x = 0; S holds the pistons it brings at x = -L for pushers and x = +L for sticky ones (L = --reach, 0 = flat segment).
Rules, all from the timing: a piston's lane stays free of S wherever the piston or its arm passes; glue of S beside a piston
must carry it when it should go along, and may not be beside it when it should stay; redstone of S powers every pusher
of S when it fires and nothing at a wrong time; the segments on the other side need room for the glue that holds their
piston, for the contact in front, and for their redstone, which S may not touch at a wrong time.
With `pieces` the glue of a neighbour that an arrow of 2+ moves needs is also one connected piece.
--bulk N: every neighbour has at least N glue, they do not pass through each other, and two segments of one
material never touch.  Not modelled: power of sticky pistons (it sits on another segment)."""
import json, sys, time
from ortools.sat.python import cp_model

SIDE = [(1, 0), (-1, 0), (0, 1), (0, -1)]


def joined(m, g, around, hung, cap=20):
    """The cells of g are one connected piece (a flow from one root cell); blocks `hung` touch it."""
    root = {c: m.NewBoolVar('') for c in g}
    m.AddExactlyOne(root.values())
    near = {c: [n for n in [(l, c[1]) for l in around(c[0])] + [(c[0], c[1] + 1), (c[0], c[1] - 1)] if n in g] for c in g}
    flow = {(c, n): m.NewIntVar(0, cap, '') for c in g for n in near[c]}
    for c in g:
        m.AddImplication(root[c], g[c])
        for n in near[c]: m.Add(flow[c, n] <= cap * g[n]); m.Add(flow[c, n] <= cap * g[c])
        m.Add(sum(flow[n, c] for n in near[c]) - sum(flow[c, n] for n in near[c]) >= g[c] - (cap + 1) * root[c])
        if hung: m.AddBoolOr([g[n] for n in near[c]] + [hung[c].Not()])


def solve(case, reach=0, size=5, budget=4.0, verbose=False, pieces=True, bulk=0):
    C, w = case['C'], case['word']
    lanes = [(y, z) for y in range(size) for z in range(size)]
    xs = range(-reach - 2, reach + 2)
    start = lambda word, t: word[t % C]
    def track(word, t0):     # moves made from t0 up to (not including) each tick t0 + k
        n, out = 0, []
        for k in range(C): out.append(n); n += start(word, t0 + k)
        return out
    m = cp_model.CpModel()
    g = {(l, x): m.NewBoolVar('') for l in lanes for x in xs}
    b = {(l, x): m.NewBoolVar('') for l in lanes for x in xs}
    for c in g: m.AddBoolOr(g[c].Not(), b[c].Not())
    def around(l): return [(l[0] + a, l[1] + c) for a, c in SIDE]
    Q = []
    for role in ('in', 'out'):
        for q in case[role]:
            e, push = q['e'], q['kind'] == 'push'
            mine = [0] * C
            for t in q['moves']: mine[t] = 1
            P, S, O = track(mine, e), track(w, e), track(q['other'], e)
            act = 0 if push else 2
            if role == 'in':  # contact of S at x = 0 when the piston acts
                r0 = (-1 if push else 2) + S[act] - P[act]
            else:             # S holds it at x = -+reach at its last ride with S
                k = max((t - e) % C for t in q['byS']); r0 = (-reach if push else reach) + S[k] - P[k]
            rel = [r0 + P[k] - S[k] for k in range(C)]
            Q.append(dict(q, role=role, push=push, rel=rel, P=P, S=S, O=O, mine=mine, act=act,
                          lane={l: m.NewBoolVar('') for l in lanes}))
    for q in Q: m.AddExactlyOne(q['lane'].values())
    for l in lanes: m.AddAtMostOne(q['lane'][l] for q in Q)
    for a, c in zip(Q, Q[1:]):                       # equal pistons in order
        if (a['role'], a['arrow'], a['e'], a['moves']) == (c['role'], c['arrow'], c['e'], c['moves']):
            m.Add(sum(i * v for i, v in enumerate(a['lane'].values())) < sum(i * v for i, v in enumerate(c['lane'].values())))
    def empty(cond, l, x):
        if (l, x) in g: m.AddImplication(cond, g[l, x].Not()); m.AddImplication(cond, b[l, x].Not())
    holders, reds = [], []
    for q in Q:
        e, rel, front = q['e'], q['rel'], 1 if q['push'] else -1
        stay = [k for k in range(C) if start(w, e + k) and not q['mine'][(e + k) % C] and k not in (1, 2)
                and not (q['role'] == 'in' and k == 0)]
        ride = [(t - e) % C for t in q['byS']]
        wrong = [k for k in range(C) if (k == 2 or k > 3) and not start(w, e + k - 1) and not q['mine'][(e + k - 1) % C]
                 and not (q['role'] == 'in' and q['push'] and (e + k) % C in q['races'])]
        for l, here in q['lane'].items():
            for x in set(rel): empty(here, l, x)
            for k in (1, 2): empty(here, l, rel[k] + front)
            if q['role'] == 'in': m.AddImplication(here, g[l, 0])
            for k in stay:
                for c in [(n, rel[k]) for n in around(l)] + [(l, rel[k] + 1), (l, rel[k] - 1)]:
                    if c in g: m.AddImplication(here, g[c].Not())
            for k in ride:
                cells = [(n, rel[k]) for n in around(l)] + [(l, rel[k] + 1), (l, rel[k] - 1)]
                m.AddBoolOr([g[c] for c in cells if c in g] + [here.Not()])
            power = lambda k: [c for c in [(n, rel[k]) for n in around(l)] + [(l, rel[k] - front)] if c in b]
            for k in wrong:
                for c in power(k): m.AddImplication(here, b[c].Not())
            if q['role'] == 'in' and q['push'] and q['own']: m.AddBoolOr([b[c] for c in power(0)] + [here.Not()])
        # Room for the other segment O: where its cells pass, seen from S.
        O, S = q['O'], q['S']
        def passes(k, x): return [x + (O[j] - O[k]) - (S[j] - S[k]) for j in range(C)]   # a cell of O at x at tick k
        drags_S = [j for j in range(C) if start(q['other'], e + j) and not start(w, e + j)]   # O goes, S stays
        drags_O = [j for j in range(C) if start(w, e + j) and not start(q['other'], e + j)]   # S goes, O stays
        if q['role'] == 'in':
            k = max((t - e) % C for t in q['byO']); path = passes(k, rel[k])
            h = {l: m.NewBoolVar('') for l in lanes}; holders.append((q, h, path)); m.AddExactlyOne(h.values())
            for l, here in q['lane'].items(): m.AddBoolOr([h[n] for n in around(l) if n in h] + [here.Not()])
            for l, here in h.items():
                for x in set(path): empty(here, l, x)
                for j in drags_S:
                    for c in [(n, path[j]) for n in around(l)] + [(l, path[j] + 1), (l, path[j] - 1)]:
                        if c in b: m.AddImplication(here, b[c].Not())
                for p in Q:   # it may not pass through other pistons, nor drag them
                    if p is q: continue
                    for k2 in range(C):
                        j = (p['e'] + k2 - e) % C
                        if p['rel'][k2] == path[j]: m.AddImplication(here, p['lane'][l].Not()); break
                    for k2 in range(C):
                        j = (p['e'] + k2 - e) % C
                        if start(q['other'], e + j) and not p['mine'][(e + j) % C] and k2 not in (1, 2) and p['rel'][k2] == path[j]:
                            for n in around(l):
                                if n in p['lane']: m.AddImplication(here, p['lane'][n].Not())
                            break
        else:
            for l, here in q['lane'].items():      # contact of O in front of the piston
                for x in set(passes(q['act'], rel[q['act']] + (1 if q['push'] else -2))): empty(here, l, x)
            if q['push']:                         # redstone of O beside it
                path = passes(0, rel[0]); u = {l: m.NewBoolVar('') for l in lanes}; m.AddExactlyOne(u.values()); reds.append((q, u))
                for l, here in q['lane'].items(): m.AddBoolOr([u[n] for n in around(l) if n in u] + [here.Not()])
                for l, here in u.items():
                    for x in set(path): empty(here, l, x)
                    for j in drags_O:
                        for c in [(n, path[j]) for n in around(l)] + [(l, path[j] + 1), (l, path[j] - 1)]:
                            if c in g: m.AddImplication(here, g[c].Not())
                    for p in Q:
                        if p['role'] == 'out': m.AddImplication(here, p['lane'][l].Not())
    others, kept = [], []   # blocks the neighbours pay, and their glue
    # An arrow of two or more moves: the glue of O that holds the pistons, or that they push, is one piece too.
    if pieces:
        for role in ('in', 'out'):
            for arrow in sorted({q['arrow'] for q in Q if q['role'] == role}):
                group = [q for q in Q if q['role'] == role and q['arrow'] == arrow]
                if len(group) < 2 and not bulk: continue
                q0 = group[0]; e0, other = q0['e'], q0['other']
                S0, O0 = track(w, e0), track(other, e0)
                # x of O's cells is given at tick e0; a cell with x passes x + O - S.
                def at(q, k, x): j = (q['e'] + k - e0) % C; return x - (O0[j] - S0[j])
                if role == 'in':
                    marks = [(h, at(q, max((t - q['e']) % C for t in q['byO']), 0) + q['rel'][max((t - q['e']) % C for t in q['byO'])]) for q, h, _ in holders if q in group]
                else:
                    marks = [(q['lane'], at(q, q['act'], q['rel'][q['act']] + (1 if q['push'] else -2))) for q in group]
                mid = marks[0][1]; ox = range(min(x for _, x in marks) - 1, max(x for _, x in marks) + 2)
                o = {(l, x): m.NewBoolVar('') for l in lanes for x in ox}
                others.append(sum(o.values()))
                if bulk: m.Add(sum(o.values()) >= bulk)
                kept.append((o, e0, [O0[j] - S0[j] for j in range(C)], other))
                for v, x in marks:
                    for l in lanes: m.AddImplication(v[l], o[l, x])
                move = [O0[j] - S0[j] for j in range(C)]
                ds = [j for j in range(C) if start(other, e0 + j) and not start(w, e0 + j)]
                for (l, x), v in o.items():
                    for d in set(move): empty(v, l, x + d)
                    for j in ds:
                        for c in [(n, x + move[j]) for n in around(l)] + [(l, x + move[j] + 1), (l, x + move[j] - 1)]:
                            if c in b: m.AddImplication(v, b[c].Not())
                    for p in Q:
                        hit = drag = False
                        for k in range(C):
                            j = (p['e'] + k - e0) % C; X = x + move[j]
                            hit |= p['rel'][k] == X
                            if start(other, e0 + j) and not p['mine'][(e0 + j) % C] and k not in (1, 2) and not (p in group and role == 'out' and k == 0):
                                drag |= p['rel'][k] == X
                                if abs(p['rel'][k] - X) == 1: m.AddImplication(v, p['lane'][l].Not())
                        if hit: m.AddImplication(v, p['lane'][l].Not())
                        if drag:
                            for n in around(l):
                                if n in p['lane']: m.AddImplication(v, p['lane'][n].Not())
                joined(m, o, around, [])
                if role == 'out' and q0['push']:   # its redstone hangs on it
                    for q, u in reds:
                        if q in group:
                            x = at(q, 0, q['rel'][0])
                            for l in lanes: m.AddBoolOr([o[c] for c in [(n, x) for n in around(l)] + [(l, x + 1), (l, x - 1)] if c in o] + [u[l].Not()])
        if bulk:   # neighbours may not pass through each other, and touch nothing of their own material (S is slime)
            honey = [m.NewBoolVar('') for _ in kept]
            for i, (o, e, move, word) in enumerate(kept):
                for (l, x), v in o.items():
                    for d in set(move):
                        for c in [(n, x + d) for n in around(l)] + [(l, x + d + 1), (l, x + d - 1)]:
                            if c in g: m.AddBoolOr([v.Not(), g[c].Not(), honey[i]])
                for i2 in range(i):
                    o2, e2, move2, word2 = kept[i2]
                    same = m.NewBoolVar(''); m.Add(honey[i] == honey[i2]).OnlyEnforceIf(same); m.Add(honey[i] != honey[i2]).OnlyEnforceIf(same.Not())
                    gaps = {move[j] - move2[(e + j - e2) % C] for j in range(C)}
                    for (l, x), v in o.items():
                        for d in gaps:
                            if (l, x + d) in o2: m.AddBoolOr([v.Not(), o2[l, x + d].Not()])
                            for c in [(n, x + d) for n in around(l)] + [(l, x + d + 1), (l, x + d - 1)]:
                                if c in o2: m.AddBoolOr([v.Not(), o2[c].Not(), same.Not()])
        for arrow in {q['arrow'] for q, _ in reds}:   # each block of redstone they need, once
            mine = [u for q, u in reds if q['arrow'] == arrow]
            for l in lanes:
                v = m.NewBoolVar(''); others.append(v)
                for u in mine: m.AddImplication(u[l], v)
    joined(m, g, around, b)
    cells = list(g)
    m.Add(sum(g.values()) >= 1)
    m.Minimize(sum(g.values()) + sum(b.values()) + sum(others))
    s = cp_model.CpSolver(); s.parameters.max_time_in_seconds = budget; s.parameters.num_workers = 16
    st = s.Solve(m)
    if st == cp_model.INFEASIBLE: return dict(status='impossible')
    if st not in (cp_model.OPTIMAL, cp_model.FEASIBLE): return dict(status='no answer', bound=s.BestObjectiveBound())
    G, B = [c for c in cells if s.Value(g[c])], [c for c in cells if s.Value(b[c])]
    if verbose:
        for x in xs:
            rows = [['.'] * size for _ in range(size)]
            for (l, cx) in G:
                if cx == x: rows[l[0]][l[1]] = '#'
            for (l, cx) in B:
                if cx == x: rows[l[0]][l[1]] = 'R'
            for q in Q:
                l = next(l for l in lanes if s.Value(q['lane'][l])); k = 0 if q['role'] == 'in' else max((t - q['e']) % C for t in q['byS'])
                if q['rel'][k] == x: rows[l[0]][l[1]] = ('p' if q['push'] else 's') if q['role'] == 'in' else ('P' if q['push'] else 'S')
            print(f'   x={x:2}  ' + ' / '.join(''.join(r) for r in rows))
    return dict(status='best' if st == cp_model.OPTIMAL else 'found', glue=len(G), power=len(B), others=sum(s.Value(v) for v in others), bound=s.BestObjectiveBound())


if __name__ == '__main__':
    a = sys.argv[1:]; opt = lambda k, d: a[a.index(k) + 1] if k in a else d
    reach = int(opt('--reach', 0)); t = time.time()
    for c in sorted(json.load(open(a[0])), key=lambda c: c['key']):
        if opt('--only', '') not in c['key']: continue
        t1 = time.time(); r = solve(c, reach, size=int(opt('--size', 5)), verbose='-v' in a, bulk=int(opt('--bulk', 0)))
        real = c['real'] and f"real {c['real']['blocks']} ({c['real']['glue']} glue, length {c['real']['length']}) {c['flyer'][:34]}"
        print(f"{c['key']:34} {r['status']:10} {r.get('glue', '')}+{r.get('power', '')} = {r['glue'] + r['power'] if 'glue' in r else '-'} (neighbours {r.get('others')}, bound {r.get('bound', 0):.0f})  {real or ''}  {time.time() - t1:.1f} s", flush=True)
