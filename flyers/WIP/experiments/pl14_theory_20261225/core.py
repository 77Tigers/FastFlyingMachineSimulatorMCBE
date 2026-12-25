"""The back of a flyer without its front, made lighter step by step: core.py FLYER SEGMENTS --pl 14 --seconds 100 [--time 12] [--size 2] [--state FILE]
Only the blocks of SEGMENTS (the core) are there, and all pistons that move or are carried by them. Each round frees one or two of them (blocks and pistons, any lane near) and asks the solver for the fewest blocks above PL.
What every piston does and its place along x stay. 0 too many: the core alone can do it, and only the front is in the way. The state is kept in FILE, so that a next run goes on."""
import view as V, exact_layout as E, near as N, argparse, collections, functools, time, itertools, random, json, os
from ortools.sat.python import cp_model
KIND, ON, source, through = V.KIND, V.ON, V.source, V.through
ALL = list(KIND.values())[1:]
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
@functools.lru_cache(None)
def felt(W, kind, s, q, side, d):
    """What power d planes from a piston does to it: whether it comes at a wrong time, and the numbers of the shots (of all roles in turn) for which it is there"""
    return W.trouble(kind, s, q, side, d), [i for i, (r, shot) in enumerate((r, shot) for r in q.roles for shot in r.shots) if W.fires(kind, s, q, r, side, d, shot)]
@functools.lru_cache(None)
def apart(W, k, s, k2, f, side): return [d for d in range(-2 * E.FAR, 2 * E.FAR + 1) if W.clash(k, s, k2, f, side, d)]
def power(a, M, W, core, free, cells, some, mine, rest, place, glue, solid, around, feeds, hint):
    """Which way everything faces, that every piston gets power when it fires (if the segment that does that in the flyer is there), and that none gets it at a wrong time."""
    where = collections.defaultdict(list); lit = collections.defaultdict(list); both = {}; facing = collections.defaultdict(list); faces = hint['faces'] = {}
    for f in core:
        if f in free: continue
        for c, k in cells[f].items():
            if k != 'G': to, kind = source(k, c, lambda at: cells[f].get(at) == 'G'); where[to[:2]].append((f, to[2], kind, None))
            if k[0] in ON: facing[f, to, ON[k[0]]].append(None)
            if k[0] == 'S': where[c[:2]].append((f, c[2], (E.POWER, E.STILL), None))
    for (s, *c), v in solid.items():
        c = tuple(c); red = M.new_bool_var(''); some_ = [red]; now = cells[s].get(c); hint[red] = now == 'R'; still_ = M.new_bool_var(''); hint[still_] = now is not None and now[0] in 'RS'; where[c[:2]].append((s, c[2], (E.POWER, E.STILL), still_)); pulse = []  # a rod gives power around itself too
        for short, on in ON.items():
            for d, (dx, dy, dz) in enumerate(E.DIRS):
                f = M.new_bool_var(''); some_.append(f); pulse += [f] if short == 'P' else []; hint[f] = now == f'{short}{d}'; to = (c[0] + dy, c[1] + dz, c[2] + dx); faces[s, c, short + str(d)] = f
                if (s, *to) in glue:
                    lit[s, to, (E.POWER, on)].append(f); M.add_bool_or(~f, ~glue[s, *to], both[s, to, on] if (s, to, on) in both else both.setdefault((s, to, on), M.new_bool_var(''))); g = glue[s, *to]
                    p = M.new_bool_var(''); M.add_bool_or(~f, g, p); M.add_implication(p, f); M.add_implication(p, ~g); where[to[:2]].append((s, to[2], (E.POINT, on, dx), p)); hint[p] = hint[f] and not hint[g]
                else: where[to[:2]].append((s, to[2], (E.POINT, on, dx), f))
                facing[s, to, on].append(f)
        M.add(sum(some_) == v); M.add(still_ + sum(pulse) == v)
    for (s, to, on), v in both.items(): M.add_implication(v, glue[s, *to]); M.add_bool_or(~v, *lit[s, to, (E.POWER, on)]); where[to[:2]].append((s, to[2], (E.POWER, on), v)); hint[v] = hint[glue[s, *to]] and any(hint[f] for f in lit[s, to, (E.POWER, on)])
    # glue of another segment that a rod or an observer faces passes the power on; as in exact_layout.py at most one segment for each
    still = collections.defaultdict(list)
    for f in core:
        if f not in free:
            for c, k in cells[f].items():
                if k == 'G': still[c[:2]].append((f, c[2]))
    for (s, to, on), some_ in facing.items():
        by = None if some_[0] is None else some_[0] if len(some_) == 1 else M.new_bool_var('')
        if by is not None and len(some_) > 1: M.add_max_equality(by, some_); hint[by] = any(hint[f] for f in some_)
        faced = []
        for z, x2, u in [(z, x2, None) for z, x2 in still.get(to[:2], ())] + [(z, x2, u) for side, x2, k, z, u in around(*to[:2]) if not side and k == E.GLUE]:
            kind = z != s and through(W, s, on, to[2], z, x2)
            if not kind: continue
            both_ = [v for v in (by, u) if v is not None]
            if len(both_) < 2: r = both_[0] if both_ else None
            else: r = M.new_bool_var(''); M.add_implication(r, by); M.add_implication(r, u); M.add_bool_or(~by, ~u, r); hint[r] = bool(hint[by] and hint[u])
            where[to[:2]].append((z, x2, kind, r)); faced.append(1 if u is None else u)
        if len(faced) > 1: M.add(sum(faced) <= 1).only_enforce_if(*([by] if by is not None else []))
    def one(q, x, l, v, need, deaf=False):
        ways = [[] for r in q.roles for _ in r.shots]; no = [] if v is None else [~v]
        for side, lane in [(False, l)] + [(True, (l[0] + p, l[1] + r)) for p, r in E.SIDES]:
            for s, x2, kind, u in where.get(lane, ()):
                bad, fires = felt(W, kind, s, q, side, x2 - x)
                if bad and not deaf:
                    if u is not None: M.add_bool_or(~u, *no)
                    elif no: M.add(v == 0)
                for i in fires: ways[i].append(u)
        for some_ in ways if need else ():
            if all(u is not None for u in some_): M.add_bool_or(*some_, *no)
    for at, i in zip(place, mine):
        for (*l, x), v in at.items(): one(some[i][0], x, tuple(l), v, feeds[i] <= set(core), i in getattr(a, 'deaf', ()))
    for i in rest: one(*some[i][:2], some[i][3], None, feeds[i] <= set(core))
def hang(cells):
    """From one block of glue to all others of a segment: that block, and how many hang on each step."""
    first = next((c for c, k in cells.items() if k == 'G'), None); order, up = [first] if first else [], {}
    for c in order:
        if cells[c] != 'G': continue
        for dx, dy, dz in E.DIRS:
            to = (c[0] + dy, c[1] + dz, c[2] + dx)
            if to in cells and to != first and to not in up: up[to] = c; order.append(to)
    size = collections.Counter(order); flow = {}
    for c in reversed(order[1:]): flow[up[c], c] = size[c]; size[up[c]] += size[c]
    return first, flow
def step(W, core, free, cells, some, feeds, a, rng, spans=None):
    """free: the segments that change. some: (piston, x, who, lane)."""
    clock = time.time(); M = cp_model.CpModel(); fixed = [s for s in core if s not in free]; mine = [i for i, p in enumerate(some) if p[2] & set(free)]; rest = [i for i, p in enumerate(some) if not p[2] & set(free)]
    how = getattr(a, 'whole', None) or ('cuts' if getattr(a, 'lazy', False) else 'flow')  # one piece: flow, cuts (only where an answer falls apart), tree (every glue has one nearer to the root), glue (a flow through glue alone)
    lanes = {c[:2] for s in free for c in cells[s]} | {some[i][3] for i in mine}
    for _ in range(a.near): lanes |= {(y + p, z + r) for y, z in lanes for p, r in E.SIDES}
    lanes = sorted(getattr(a, 'lanes', None) or lanes); glue, solid, hint = {}, {}, {}
    for s in free:
        lo, hi = spans[s] if spans else (min(c[2] for c in cells[s]) - a.margin, max(c[2] for c in cells[s]) + a.margin)
        for (y, z), x in itertools.product(lanes, range(lo, hi + 1)):
            if (y, z) not in getattr(a, 'only', {}).get(s, lanes): continue  # only: a segment that may use some lanes only
            k = (s, y, z, x); glue[k], solid[k] = M.new_bool_var(''), M.new_bool_var(''); M.add_at_most_one(glue[k], solid[k]); hint[glue[k]] = cells[s].get(k[1:]) == 'G'; hint[solid[k]] = cells[s].get(k[1:], 'G') != 'G'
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
    for kind, table in ((E.GLUE, glue), (E.SOLID, solid)) if 'push' not in a.off and len(free) > 1 else ():
        for (s, y, z, x), v in table.items():
            for f in free:
                if s >= f: continue
                for kind2, table2 in ((E.GLUE, glue), (E.SOLID, solid)):
                    for side, p, q in ((False, 0, 0), *((True, *d) for d in E.SIDES)):
                        for d in apart(W, kind, s, kind2, f, side):
                            if (u := table2.get((f, y + p, z + q, x + d))) is not None: M.add_bool_or(~v, ~u)
    place, riders = [], {}
    for i in mine:
        q, x0, who, now = some[i]; slide = getattr(a, 'slides', {}).get(i, range(-a.shift, a.shift + 1)); at = {(*l, x0 + d): M.new_bool_var('') for l in (getattr(a, 'pins', {}).get(i) or lanes) for d in slide}; M.add_exactly_one(at.values()); place.append(at)
        if who & set(fixed): M.add(at[*now, x0] == 1)  # pins (above): the only lanes for some pistons
        for (*l, x), v in at.items():
            l = tuple(l); same = l == now and x == x0; hint[v] = same; near = around(*l)
            if who & set(fixed) and not same: continue
            if q.victim in free:
                k = (q.victim, *l, x + W.contact(q, q.roles[0]))
                if k not in glue: M.add(v == 0); continue
                ahead = (*k[:3], k[3] + 1)
                if q.sticky or ahead not in glue: M.add_implication(v, glue[k])
                else: M.add_bool_or(~v, glue[k], solid[k]); M.add_bool_or(~v, glue[k], glue[ahead])
            else:  # its contact is a block of a fixed one, which must not change: the lane is pinned
                if not who & set(fixed) and q.victim in core: M.add(v == 0) if not same else None
            for f in fixed:  # the blocks of the fixed ones near a lane it might go to
                for (cy, cz, cx), k in cells[f].items():
                    d = abs(cy - l[0]) + abs(cz - l[1])
                    if not same and d <= 1 and W.trouble(E.GLUE if k == 'G' else E.SOLID, f, q, d == 1, cx - x): M.add(v == 0); break
            for j in rest:
                if some[j][3] == l and W.pistons_clash(q, some[j][0], some[j][1] - x): M.add(v == 0)
            for side, x2, kind, s, u in near:
                if 'touch' not in a.off and W.trouble(kind, s, q, side, x2 - x): M.add_bool_or(~v, ~u)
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
        q, p, d = some[mine[i]][0], some[mine[j]][0], some[mine[j]][1] - some[mine[i]][1]
        for m, n in itertools.product(*({k[2] - some[mine[z]][1] for k in place[z]} for z in (i, j))):
            if 'clash' not in a.off and W.pistons_clash(q, p, d + n - m):
                for l in lanes:
                    if (u := place[i].get((*l, some[mine[i]][1] + m))) is not None and (v := place[j].get((*l, some[mine[j]][1] + n))) is not None: M.add_bool_or(~u, ~v)
    if a.loose: V.need_power(M, W, free, [some[i] for i in mine], place, glue, solid, around, {k for k, i in enumerate(mine) if feeds[i] <= set(free) and 'power' not in a.off}); hint['faces'] = {}
    else: power(a, M, W, core, free, cells, some, mine, rest, place, glue, solid, around, feeds, hint)
    cost = []; was = loads(W, core, cells, some)
    for s in free:
        own = [k for k in glue if k[0] == s]; used = {k: glue[k] + solid[k] for k in own}; flow = collections.defaultdict(list); n = M.new_int_var(1, a.pl + 6, ''); M.add(n == sum(used.values())); ends = []; top = getattr(a, 'blocks', None) or a.pl + 4; M.add(n <= top);
        if getattr(a, 'hard', False):  # light enough or nothing: the pistons that nobody else can carry leave so much for blocks
            must = max(len({(some[i][0].key, r.shots) for i in mine for r in some[i][0].roles if r.track.goes(t) and r.by[t] == {s}}) for t in W.segments[s].on); top = a.aim.get(s, a.pl) - must; M.add(n <= top)
        hint[n] = len(cells[s]); tree = hang(cells[s]); inside = lambda c: c in cells[s]
        for i in range(1, 4):
            low, high = min(k[i] for k in own), max(k[i] for k in own); p, q = M.new_int_var(low, high, ''), M.new_int_var(low, high, ''); ends.append(q - p); have = [c[i - 1] for c in cells[s]] or [low]; hint[p], hint[q] = min(have), max(have)
            for c in range(low, high + 1):
                there = M.new_bool_var(''); hint[there] = c in have
                for k in own:
                    if k[i] == c: M.add_implication(glue[k], there); M.add_implication(solid[k], there)
                M.add(p <= c).only_enforce_if(there); M.add(q >= c).only_enforce_if(there)
        M.add(sum(ends) + 1 <= n)
        for k in own if how == 'flow' else ():
            for d in E.DIRS:
                to = (s, k[1] + d[1], k[2] + d[2], k[3] + d[0])
                if to not in used: continue
                way, f = M.new_bool_var(''), M.new_int_var(0, top, ''); M.add(f <= top * way); hint[f] = tree[1].get((k[1:], to[1:]), 0); hint[way] = hint[f] > 0; flow[to].append(f); flow[k].append(-f)
                M.add_implication(solid[k], ~way)
                M.add(used[to] == 1).only_enforce_if(way); M.add(used[k] == 1).only_enforce_if(way)
        if how != 'flow':  # every block at least touches glue
            for k in own: M.add(sum(glue[to] for d in E.DIRS if (to := (s, k[1] + d[1], k[2] + d[2], k[3] + d[0])) in used) >= used[k])
            if how != 'cuts':
                root = {k: M.new_bool_var('') for k in own}; M.add_exactly_one(root.values()); near = {k: [to for d in E.DIRS if (to := (s, k[1] + d[1], k[2] + d[2], k[3] + d[0])) in used] for k in own}
                for k in own: M.add_implication(root[k], glue[k]); hint[root[k]] = k[1:] == tree[0]
            if how == 'tree':
                level = {k: M.new_int_var(0, top - 1, '') for k in own}; deep = {tree[0]: 0}; up = {to: at for (at, to) in tree[1]}
                for at in sorted(up, key=lambda c: -tree[1][up[c], c]): deep[at] = deep.get(up[at], 0) + 1
                for k in own:
                    M.add(level[k] == 0).only_enforce_if(~glue[k]); M.add(level[k] == 0).only_enforce_if(root[k]); by = []; hint[level[k]] = deep.get(k[1:], 0) if hint[glue[k]] else 0
                    for to in near[k]: v = M.new_bool_var(''); by.append(v); M.add_implication(v, glue[to]); M.add(level[k] >= level[to] + 1).only_enforce_if(v); hint[v] = bool(hint[glue[k]]) and up.get(k[1:]) == to[1:]
                    M.add(sum(by) + root[k] == glue[k])
            if how == 'glue':
                count = M.new_int_var(1, top, ''); M.add(count == sum(glue[k] for k in own)); io = collections.defaultdict(list); size = collections.Counter()
                for k in own:
                    for to in near[k]: f = M.new_int_var(0, top - 1, ''); M.add(f == 0).only_enforce_if(~glue[k]); M.add(f == 0).only_enforce_if(~glue[to]); io[to].append(f); io[k].append(-f)
                    src = M.new_int_var(0, top, ''); M.add(src == 0).only_enforce_if(~root[k]); io[k].append(src)
                for k in own: M.add(sum(io[k]) == glue[k])
        else:
            root = {k: M.new_bool_var('') for k in own}; M.add_exactly_one(root.values())
            for k in own: src = M.new_int_var(0, top + 1, ''); hint[root[k]] = k[1:] == tree[0]; hint[src] = len(cells[s]) if hint[root[k]] else 0; M.add(src <= (top + 1) * root[k]); M.add_implication(root[k], glue[k]); M.add(src + sum(flow[k]) == used[k])
        load, e = M.new_int_var(0, 40, ''), M.new_int_var(0, 12, ''); aim = a.aim.get(s, a.pl); M.add(e >= load - aim); M.add(e == 0) if getattr(a, 'hard', False) else None; hint[load] = was[s]; hint[e] = max(0, was[s] - aim)
        for t in W.segments[s].on: M.add(load >= n + sum(v for k, v in riders.items() if k[2:] == (s, t)))
        sum_loads = load; cost.append(200 * e + rng.randrange(1, 12) * load)
    if getattr(a, 'extra', None): a.extra(M, place, glue, solid, mine)
    if getattr(a, 'leave', 0):  # so many blocks of the free ones, or pistons, have to go somewhere else
        old = [glue[s, *c] for s in free for c, k in cells[s].items() if k == 'G' and (s, *c) in glue] + [at[k] for at, i in zip(place, mine) if (k := (*some[i][3], some[i][1])) in at and len(at) > 1]; M.add(sum(old) <= len(old) - a.leave)
    # something at random, so that it moves on
    if getattr(a, 'limit', None): M.add(sum_loads <= a.limit)
    elif not getattr(a, 'plain', False): M.minimize(sum(cost) + sum(rng.randrange(5) * v for v in glue.values() if rng.random() < .3))
    faces = hint.pop('faces')
    M.proto.solution_hint.vars.extend([v.index for v in hint]); M.proto.solution_hint.values.extend([int(h) for h in hint.values()])
    if a.verbose: print('model ready', len(M.proto.variables), len(M.proto.constraints), f'{time.time() - clock:.0f} s', flush=True)
    sol = cp_model.CpSolver(); sol.parameters.max_time_in_seconds = a.time; sol.parameters.num_workers = a.jobs; sol.parameters.random_seed = rng.randrange(1 << 30); sol.parameters.hint_conflict_limit = 100 if how == 'cuts' else 1000
    if getattr(a, 'plain', False): sol.parameters.randomize_search = True  # any answer will do
    for name, value in getattr(a, 'params', {}).items(): setattr(sol.parameters, name, value)
    st = sol.solve(M); end = time.time() + a.time - sol.wall_time; a.rounds = 1
    while how == 'cuts' and st in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        cuts = E.apart(M, sol, free, {(k[0], k[1:]): v for k, v in glue.items()})
        if not cuts: break
        if time.time() >= end: st = cp_model.UNKNOWN; break
        M.clear_hints(); [M.add_hint(v, sol.value(v)) for v in (*glue.values(), *solid.values(), *(v for at in place for v in at.values()))]
        sol.parameters.max_time_in_seconds = max(1, end - time.time()); a.rounds += 1; st = sol.solve(M)
    if st not in (cp_model.OPTIMAL, cp_model.FEASIBLE): return sol.status_name(st), None, None
    new = {s: ({} if s in free else dict(cells[s])) for s in core}
    for (s, *c), v in glue.items():
        if sol.value(v): new[s][tuple(c)] = 'G'
        elif sol.value(solid[s, *c]): new[s][tuple(c)] = next((k for k in ALL if k != 'R' and not a.loose and sol.value(faces[s, tuple(c), k])), 'R')
    moved = list(some)
    for at, i in zip(place, mine): l = next(l for l in at if sol.value(at[l])); moved[i] = (some[i][0], l[2], some[i][2], l[:2])
    return sol.status_name(st), new, moved
if __name__ == '__main__':
    a = argparse.ArgumentParser(); add = a.add_argument; add('flyer'); add('segments'); add('--pl', type=int, default=14); add('--near', type=int, default=1); add('--margin', type=int, default=1); add('--time', type=float, default=12); add('--seconds', type=float, default=100); add('--jobs', type=int, default=6); add('--size', type=int, default=2); add('--seed', type=int, default=0); add('--shift', type=int, default=0, help='pistons may be so much further along x too'); add('--off', nargs='*', default=[], choices=['stick', 'push', 'power', 'clash', 'touch'], help='rules left out, to see what they cost: stick (glue of two segments does not stick), push (blocks may be in each other\'s way), power (no piston needs any), clash (pistons are not in each other\'s way), touch (blocks may be in the way of pistons)'); add('--helped', nargs='*', default=[], help='pistons that get power from outside the core: VICTIM, or VICTIM:N for only the first N of its pushers; VICTIMl: the pistons that pull it'); add('--free', type=lambda t: list(map(int, t.split(','))), default=[], help='always among the free ones'); add('--aim', type=lambda t: {int(p.split(':')[0]): int(p.split(':')[1]) for p in t.split(',')}, default={}, help='another limit for some: SEGMENT:LOAD,..'); add('--drop', type=lambda t: list(map(int, t.split(','))), default=[], help='the core does not push these at all'); add('--move', nargs='*', default=[], help='SEGMENT:BLOCKS, before it begins'); add('--freed', action='store_true', help='who carries a piston may change (recommended)'); add('--slide', nargs='*', default=[], help='before it begins, the pushers or pullers of a segment so many planes further: 2p:-3 2l:-3; then --free has to have all that are around them'); add('--once', action='store_true', help='solve --free even if nothing is too heavy'); add('--hard', action='store_true', help='only segments that are light enough'); add('--state'); add('--loose', action='store_true', help='power at a wrong time is not looked at, nor which way things face'); add('--verbose', action='store_true'); a = a.parse_args(); rng = random.Random(a.seed + int(time.time()) % 1000 * 7)
    w, W = V.world(a.flyer); core = list(map(int, a.segments.split(','))); W.apart = 'stick' in a.off; some = [p for p in (V.freed(w, W, V.pistons(w, W)) if a.freed else V.pistons(w, W)) if p[2] & set(core) and not (p[0].victim in a.drop and not p[0].sticky)]; feeds = [V.feeder(W, w, p, not a.loose) for p in some]
    for one in a.helped:
        v, _, n = one.partition(':'); its = [i for i, p in enumerate(some) if p[0].victim == int(v.rstrip('l')) and p[0].sticky == v.endswith('l') and feeds[i] <= set(core)]
        for i in its[:int(n) if n else None]: feeds[i] = {-1}
    cells = {s: {} for s in core}
    for s, k, y, z, x in w['cells']:
        if s in core: cells[s][y, z, x] = KIND[k]
    if a.state and os.path.exists(a.state):
        old = json.load(open(a.state)); cells = {int(s): {tuple(c): k for c, k in v} for s, v in old['cells'].items()}; some = [(p[0], x, p[2], tuple(l)) for p, l, x in zip(some, old['lanes'], old.get('xs') or [p[1] for p in some])]
    for m in a.slide:  # the pushers (2p:-3) or pullers (2l:-3) of a segment stand somewhere else
        v, by = m.split(':'); some = [(q, x + int(by) if q.victim == int(v[:-1]) and q.sticky == (v[-1] == 'l') else x, who, l) for q, x, who, l in some]
    for m in a.move:  # a segment further along x, with the pistons that move it and those that it brings; the ones around it have to be free then
        v, by = map(int, m.split(':')); cells[v] = {(y, z, x + by): k for (y, z, x), k in cells[v].items()}; some = [(q, x + by if q.victim == v or v in who else x, who, l) for q, x, who, l in some]
    done = set(); began = time.time(); now = loads(W, core, cells, some); print('begins with', now, flush=True); over = lambda l: sum(max(0, v - a.aim.get(s, a.pl)) for s, v in l.items())
    if a.move or a.slide or a.once: now.update(dict.fromkeys(a.free, 99))  # not right before they are solved again
    while time.time() < began + a.seconds and over(now):
        heavy = [s for s in core if now[s] > a.aim.get(s, a.pl)]; free = {rng.choice(heavy)} | set(a.free)
        while len(free) < min(a.size, len(core)) and rng.random() < .85: free.add(rng.choice([s for s in core if s not in free]))
        if tuple(sorted(free)) in done:
            if len(done) > 60 or a.free and len(a.free) >= a.size: print('all sets done'); break
            continue
        t = time.time(); st, new, moved = step(W, core, sorted(free), cells, some, feeds, a, rng)
        if new is None: print(sorted(free), st, f'{time.time() - t:.0f} s', flush=True); continue
        got = loads(W, core, new, moved); print(sorted(free), st, {s: v for s, v in got.items() if s in free or v > a.pl}, f'{time.time() - t:.0f} s', flush=True)
        if st == 'OPTIMAL' and over(got) == over(now): done.add(tuple(sorted(free)))
        elif over(got) < over(now): done.clear()
        if over(got) <= over(now): cells, some, now = new, moved, got
        if a.state: json.dump(dict(cells={s: [[c, k] for c, k in v.items()] for s, v in cells.items()}, lanes=[p[3] for p in some], xs=[p[1] for p in some], loads=now), open(a.state, 'w'))
    if not over(now): print('DONE')
    V.show(([(s, k, *c) for s, v in cells.items() for c, k in v.items()], [(q.victim, q.sticky, l, x) for q, x, _, l in some]))
