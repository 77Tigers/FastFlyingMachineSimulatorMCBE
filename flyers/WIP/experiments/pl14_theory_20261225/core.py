"""The back of a flyer without its front, made lighter step by step: core.py FLYER SEGMENTS --pl 14 --seconds 100 [--time 12] [--size 2] [--state FILE]
Only the blocks of SEGMENTS (the core) are there, and all pistons that move or are carried by them. Each round frees one or two of them (blocks and pistons, any lane near) and asks the solver for the fewest blocks above PL.
What every piston does and its place along x stay. 0 too many: the core alone can do it, and only the front is in the way. The state is kept in FILE, so that a next run goes on."""
import view as V, exact_layout as E, near as N, argparse, collections, time, itertools, random, json, os
from ortools.sat.python import cp_model
def loads(W, S, cells, some):
    out = {}
    for s in S:
        own = [(E.GLUE if k == 'G' else E.SOLID, y, z, x) for (y, z, x), k in cells[s].items()]; ride = collections.defaultdict(set)
        for q, x, who, (y, z) in some:
            for r in q.roles:
                for t in r.track.on:
                    if s in r.by[t] and any(abs(cy - y) + abs(cz - z) <= 1 and t in W.carried(k, s, r, (cy, cz) != (y, z), cx - x) for k, cy, cz, cx in own): ride[t].add((q.key, r.shots))
        out[s] = len(own) + max((len(v) for v in ride.values()), default=0)
    return out
def step(W, core, free, cells, some, feeds, a, rng, spans=None):
    """free: the segments that change. some: (piston, x, who, lane)."""
    M = cp_model.CpModel(); fixed = [s for s in core if s not in free]; mine = [i for i, p in enumerate(some) if p[2] & set(free)]; rest = [i for i, p in enumerate(some) if not p[2] & set(free)]
    lanes = {c[:2] for s in free for c in cells[s]} | {some[i][3] for i in mine}
    for _ in range(a.near): lanes |= {(y + p, z + r) for y, z in lanes for p, r in E.SIDES}
    lanes = sorted(lanes); glue, solid, hint = {}, {}, {}
    for s in free:
        lo, hi = spans[s] if spans else (min(c[2] for c in cells[s]) - a.margin, max(c[2] for c in cells[s]) + a.margin)
        for (y, z), x in itertools.product(lanes, range(lo, hi + 1)):
            k = (s, y, z, x); glue[k], solid[k] = M.new_bool_var(''), M.new_bool_var(''); M.add_at_most_one(glue[k], solid[k]); hint[glue[k]] = cells[s].get(k[1:]) == 'G'; hint[solid[k]] = cells[s].get(k[1:]) == 'r'
    by_lane = collections.defaultdict(list)
    for kind, table in ((E.GLUE, glue), (E.SOLID, solid)):
        for (s, y, z, x), v in table.items(): by_lane[y, z].append((x, kind, s, v))
    around = lambda y, z: [(side, *b) for side, lane in [(False, (y, z))] + [(True, (y + p, z + q)) for p, q in E.SIDES] for b in by_lane.get(lane, ())]
    for f in fixed:
        for (y, z, x), k in cells[f].items():
            for side, x2, k2, s, v in around(y, z):
                if W.clash(E.GLUE if k == 'G' else E.SOLID, f, k2, s, side, x2 - x): M.add(v == 0)
    for i in rest:
        q, x, who, now = some[i]
        for side, x2, kind, s, u in around(*now):
            if W.trouble(kind, s, q, side, x2 - x): M.add(u == 0)
    for (y, z), blocks in by_lane.items():
        for x, k, s, v in blocks:
            for side, x2, k2, f, u in around(y, z):
                if s < f and W.clash(k, s, k2, f, side, x2 - x): M.add_bool_or(~v, ~u)
    place, riders = [], {}
    for i in mine:
        q, x, who, now = some[i]; at = {l: M.new_bool_var('') for l in lanes}; M.add_exactly_one(at.values()); place.append(at)
        if who & set(fixed): M.add(at[now] == 1)
        for l, v in at.items():
            hint[v] = l == now; near = around(*l)
            if who & set(fixed) and l != now: continue
            if q.victim in free:
                k = (q.victim, *l, x + W.contact(q, q.roles[0]))
                if k not in glue: M.add(v == 0); continue
                M.add_bool_or(~v, glue[k], solid[k])
            else:  # its contact is a block of a fixed one, which must not change: the lane is pinned
                if not who & set(fixed) and q.victim in core: M.add(v == 0) if l != now else None
            for f in fixed:  # the blocks of the fixed ones near a lane it might go to
                for (cy, cz, cx), k in cells[f].items():
                    d = abs(cy - l[0]) + abs(cz - l[1])
                    if l != now and d <= 1 and W.trouble(E.GLUE if k == 'G' else E.SOLID, f, q, d == 1, cx - x): M.add(v == 0); break
            for j in rest:
                if some[j][3] == l and W.pistons_clash(q, some[j][0], some[j][1] - x): M.add(v == 0)
            for side, x2, kind, s, u in near:
                if W.trouble(kind, s, q, side, x2 - x): M.add_bool_or(~v, ~u)
            for r in q.roles:
                for t in r.track.on:
                    by = r.by[t] & set(free)
                    if not by: continue
                    can = [(s, u) for side, x2, kind, s, u in near if s in by and t in W.carried(kind, s, r, side, x2 - x)]
                    sure = r.by[t] - set(core) or any(abs(cy - l[0]) + abs(cz - l[1]) <= 1 and t in W.carried(E.GLUE if k == 'G' else E.SOLID, f, r, (cy, cz) != l, cx - x) for f in r.by[t] & set(fixed) for (cy, cz, cx), k in cells[f].items())
                    if not sure: M.add_bool_or(~v, *[u for _, u in can])
                    for s, u in can:
                        k = (q.key, r.shots, s, t)
                        if k not in riders: riders[k] = M.new_bool_var(''); hint[riders[k]] = False
                        hint[riders[k]] |= bool(hint[v] and hint[u]); M.add_bool_or(~v, ~u, riders[k])
    for i, j in itertools.combinations(range(len(mine)), 2):
        if W.pistons_clash(some[mine[i]][0], some[mine[j]][0], some[mine[j]][1] - some[mine[i]][1]):
            for l in lanes: M.add_bool_or(~place[i][l], ~place[j][l])
    V.need_power(M, W, free, [some[i] for i in mine], place, glue, solid, around, {k for k, i in enumerate(mine) if feeds[i] <= set(free)}); cost = []
    for s in free:
        own = [k for k in glue if k[0] == s]; used = {k: glue[k] + solid[k] for k in own}; flow = collections.defaultdict(list); n = M.new_int_var(1, a.pl + 6, ''); M.add(n == sum(used.values())); ends = []; top = a.pl + 4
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
                way, f = M.new_bool_var(''), M.new_int_var(0, top, ''); M.add(f <= top * way); flow[to].append(f); flow[k].append(-f)
                if d[0] != 1: M.add_implication(solid[k], ~way)
                M.add(used[to] == 1).only_enforce_if(way); M.add(used[k] == 1).only_enforce_if(way)
        root = {k: M.new_bool_var('') for k in own}; M.add_exactly_one(root.values())
        for k in own: src = M.new_int_var(0, top + 1, ''); M.add(src <= (top + 1) * root[k]); M.add_implication(root[k], glue[k]); M.add(src + sum(flow[k]) == used[k])
        load, e = M.new_int_var(0, 40, ''), M.new_int_var(0, 12, ''); M.add(e >= load - a.pl)
        for t in W.segments[s].on: M.add(load >= n + sum(v for k, v in riders.items() if k[2:] == (s, t)))
        cost.append(200 * e + rng.randrange(1, 12) * load)
    # something at random, so that it moves on
    M.minimize(sum(cost) + sum(rng.randrange(5) * v for v in glue.values() if rng.random() < .3))
    for v, h in hint.items(): M.add_hint(v, int(h))
    sol = cp_model.CpSolver(); sol.parameters.max_time_in_seconds = a.time; sol.parameters.num_workers = a.jobs; sol.parameters.random_seed = rng.randrange(1 << 30); st = sol.solve(M)
    if st not in (cp_model.OPTIMAL, cp_model.FEASIBLE): return sol.status_name(st), None, None
    new = {s: ({} if s in free else dict(cells[s])) for s in core}
    for (s, *c), v in glue.items():
        if sol.value(v): new[s][tuple(c)] = 'G'
        elif sol.value(solid[s, *c]): new[s][tuple(c)] = 'r'
    moved = list(some)
    for at, i in zip(place, mine): moved[i] = (*some[i][:3], next(l for l in at if sol.value(at[l])))
    return sol.status_name(st), new, moved
if __name__ == '__main__':
    a = argparse.ArgumentParser(); add = a.add_argument; add('flyer'); add('segments'); add('--pl', type=int, default=14); add('--near', type=int, default=1); add('--margin', type=int, default=1); add('--time', type=float, default=12); add('--seconds', type=float, default=100); add('--jobs', type=int, default=6); add('--size', type=int, default=2); add('--seed', type=int, default=0); add('--state'); a = a.parse_args(); rng = random.Random(a.seed + int(time.time()) % 1000 * 7)
    w, W = V.world(a.flyer); core = list(map(int, a.segments.split(','))); some = [p for p in V.pistons(w, W) if p[2] & set(core)]; feeds = [V.feeder(W, w, p) for p in some]; cells = {s: {} for s in core}
    for s, k, y, z, x in w['cells']:
        if s in core: cells[s][y, z, x] = 'G' if k == 'Glue' else 'r'
    if a.state and os.path.exists(a.state):
        old = json.load(open(a.state)); cells = {int(s): {tuple(c): k for c, k in v} for s, v in old['cells'].items()}; some = [(*p[:3], tuple(l)) for p, l in zip(some, old['lanes'])]
    began = time.time(); now = loads(W, core, cells, some); print('begins with', now, flush=True); over = lambda l: sum(max(0, v - a.pl) for v in l.values())
    while time.time() < began + a.seconds and over(now):
        heavy = [s for s in core if now[s] > a.pl]; free = {rng.choice(heavy)}
        while len(free) < min(a.size, len(core)) and rng.random() < .85: free.add(rng.choice([s for s in core if s not in free]))
        t = time.time(); st, new, moved = step(W, core, sorted(free), cells, some, feeds, a, rng)
        if new is None: print(sorted(free), st, f'{time.time() - t:.0f} s', flush=True); continue
        got = loads(W, core, new, moved); print(sorted(free), st, got, f'{time.time() - t:.0f} s', flush=True)
        if over(got) <= over(now): cells, some, now = new, moved, got
        if a.state: json.dump(dict(cells={s: [[c, k] for c, k in v.items()] for s, v in cells.items()}, lanes=[p[3] for p in some], loads=now), open(a.state, 'w'))
    if not over(now): print('DONE')
    V.show(([(s, k, *c) for s, v in cells.items() for c, k in v.items()], [(q.victim, q.sticky, l, x) for q, x, _, l in some]))
