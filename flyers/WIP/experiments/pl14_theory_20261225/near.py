"""Some segments of a flyer at a lower push limit, the BLOCKS of all others gone (their pistons stay, but may be in any lane): near.py FLYER SEGMENTS --pl 14 [--near 1] [--time 100] [--keep]
If this has no answer, no other front can help these segments, with the same pistons at the same places along x. If it has one, what is in the way is the front. --keep: the blocks of the others stay (the usual question)."""
import view as V, exact_layout as E, argparse, collections, time, itertools
from ortools.sat.python import cp_model
def solve(w, W, S, some, a):
    M = cp_model.CpModel(); mine = [p for p in some if p[2] & set(S)]; cells = {s: {} for s in range(len(W.segments))}
    for s, k, y, z, x in w['cells']: cells[s][y, z, x] = 'G' if k == 'Glue' else 'r'
    lanes = {l[:2] for s in S for l in cells[s]} | {p[3] for p in mine}
    for _ in range(a.near): lanes |= {(y + p, z + r) for y, z in lanes for p, r in E.SIDES}
    glue, solid, hint = {}, {}, {}
    for s in S:
        lo, hi = min(c[2] for c in cells[s]) - a.margin, max(c[2] for c in cells[s]) + a.margin
        for (y, z), x in itertools.product(sorted(lanes), range(lo, hi + 1)):
            k = (s, y, z, x); glue[k], solid[k] = M.new_bool_var(''), M.new_bool_var(''); M.add_at_most_one(glue[k], solid[k]); hint[glue[k]] = cells[s].get(k[1:]) == 'G'; hint[solid[k]] = cells[s].get(k[1:]) == 'r'
    by_lane = collections.defaultdict(list)
    for kind, table in ((E.GLUE, glue), (E.SOLID, solid)):
        for (s, y, z, x), v in table.items(): by_lane[y, z].append((x, kind, s, v))
    around = lambda y, z: [(side, *b) for side, lane in [(False, (y, z))] + [(True, (y + p, z + q)) for p, q in E.SIDES] for b in by_lane.get(lane, ())]
    fixed = range(len(W.segments)) if a.keep else a.beside
    if fixed:
        for f in fixed:
            for (y, z, x), k in cells[f].items() if f not in S else ():
                for side, x2, k2, s, v in around(y, z):
                    if W.clash(E.GLUE if k == 'G' else E.SOLID, f, k2, s, side, x2 - x): M.add(v == 0)
    for q, x, who, now in some:
        if who & set(S) or not who & set(fixed): continue
        for side, x2, kind, s, u in around(*now):
            if W.trouble(kind, s, q, side, x2 - x): M.add(u == 0)
    for (y, z), blocks in by_lane.items():
        for x, k, s, v in blocks:
            for side, x2, k2, f, u in around(y, z):
                if s < f and W.clash(k, s, k2, f, side, x2 - x): M.add_bool_or(~v, ~u)
    place, riders = [], {}
    for i, (q, x, who, now) in enumerate(mine):
        at = {l: M.new_bool_var('') for l in lanes}; M.add_exactly_one(at.values()); place.append(at)
        if who & set(fixed) and not a.loose: M.add(at[now] == 1)
        for l, v in at.items():
            hint[v] = l == now; near = around(*l)
            if q.victim in S:
                k = (q.victim, *l, x + W.contact(q, q.roles[0]))
                if k not in glue: M.add(v == 0); continue
                M.add_bool_or(~v, glue[k], solid[k])
            for side, x2, kind, s, u in near:
                if W.trouble(kind, s, q, side, x2 - x): M.add_bool_or(~v, ~u)
            for r in q.roles:
                for t in r.track.on:
                    by = r.by[t] & set(S)
                    if not by: continue
                    can = [(s, u) for side, x2, kind, s, u in near if s in by and t in W.carried(kind, s, r, side, x2 - x)]
                    if not r.by[t] - set(S): M.add_bool_or(~v, *[u for _, u in can])
                    for s, u in can:
                        k = (q.key, r.shots, s, t)
                        if k not in riders: riders[k] = M.new_bool_var(''); hint[riders[k]] = False
                        hint[riders[k]] |= bool(hint[v] and hint[u]); M.add_bool_or(~v, ~u, riders[k])
    for i, j in itertools.combinations(range(len(mine)), 2):
        if W.pistons_clash(mine[i][0], mine[j][0], mine[j][1] - mine[i][1]):
            for l in lanes: M.add_bool_or(~place[i][l], ~place[j][l])
    power = {i for i, p in enumerate(mine) if V.feeder(W, w, p) <= set(S)}
    V.need_power(M, W, S, mine, place, glue, solid, around, power); over = []
    for s in S:
        own = [k for k in glue if k[0] == s]; used = {k: glue[k] + solid[k] for k in own}; flow = collections.defaultdict(list); n = M.new_int_var(1, a.pl + 6, ''); M.add(n == sum(used.values())); ends = []
        for i in range(1, 4):
            low, high = min(k[i] for k in own), max(k[i] for k in own); p, q = M.new_int_var(low, high, ''), M.new_int_var(low, high, ''); ends.append(q - p)
            for c in range(low, high + 1):
                there = M.new_bool_var('')
                for k in own:
                    if k[i] == c: M.add_implication(glue[k], there); M.add_implication(solid[k], there)
                M.add(p <= c).only_enforce_if(there); M.add(q >= c).only_enforce_if(there)
        M.add(sum(ends) + 1 <= n)
        for k in own:
            for d in E.DIRS:
                to = (s, k[1] + d[1], k[2] + d[2], k[3] + d[0])
                if to not in used: continue
                way, f = M.new_bool_var(''), M.new_int_var(0, a.pl, ''); M.add(f <= a.pl * way); flow[to].append(f); flow[k].append(-f)
                if d[0] != 1: M.add_implication(solid[k], ~way)
                M.add(used[to] == 1).only_enforce_if(way); M.add(used[k] == 1).only_enforce_if(way)
        root = {k: M.new_bool_var('') for k in own}; M.add_exactly_one(root.values())
        for k in own: src = M.new_int_var(0, a.pl + 6, ''); M.add(src <= (a.pl + 6) * root[k]); M.add_implication(root[k], glue[k]); M.add(src + sum(flow[k]) == used[k])
        e = M.new_int_var(0, 6 if a.over else 0, ''); over.append(e)
        for t in W.segments[s].on: M.add(n + sum(v for k, v in riders.items() if k[2:] == (s, t)) <= a.pl + e)
    if a.over: M.add(sum(over) <= a.over)
    for v, h in hint.items(): M.add(v == int(h)) if a.check else M.add_hint(v, int(h))
    sol = cp_model.CpSolver(); sol.parameters.max_time_in_seconds = a.time; sol.parameters.num_workers = a.jobs; st = sol.solve(M)
    if st not in (cp_model.OPTIMAL, cp_model.FEASIBLE): return sol.status_name(st), None
    return 'FOUND', ([(s, 'G' if sol.value(glue[s, y, z, x]) else 'r', y, z, x) for s, y, z, x in glue if sol.value(glue[s, y, z, x]) or sol.value(solid[s, y, z, x])], [(q.victim, q.sticky, next(l for l in at if sol.value(at[l])), x) for at, (q, x, *_) in zip(place, mine)], [sol.value(e) for e in over])
if __name__ == '__main__':
    a = argparse.ArgumentParser(); add = a.add_argument; add('flyer'); add('segments'); add('--pl', type=int, default=14); add('--near', type=int, default=1); add('--margin', type=int, default=1); add('--time', type=float, default=100); add('--jobs', type=int, default=6); add('--loose', action='store_true', help='with --keep or --beside: pistons may be in other lanes, those beside included (then what carries them there is not checked)'); add('--check', action='store_true', help='is the flyer itself an answer? With --over'); add('--keep', action='store_true'); add('--beside', type=lambda t: list(map(int, t.split(','))), default=[], help='the blocks of these stay as they are, and all their pistons in their lanes'); add('--over', type=int, default=0, help='so many blocks too many in all are fine'); a = a.parse_args()
    w, W = V.world(a.flyer); some = V.pistons(w, W); S = list(map(int, a.segments.split(','))); began = time.time(); st, got = solve(w, W, S, some, a); print(S, 'PL', a.pl, '+', a.over, 'near', a.near, 'keep' if a.keep else 'others gone', st, f'{time.time() - began:.0f} s')
    if got: print('too many', got[2]); V.show(got[:2])
