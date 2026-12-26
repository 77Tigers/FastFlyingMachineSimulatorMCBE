"""The least that some segments of a flyer need, if all others are not there: view.py FLYER SEGMENTS.. [--size 5] [--time 20]   (SEGMENTS like 0 or 0,2)
Everything about x and time stays as it is in the flyer (which piston, where along x, who carries it); the lanes (y, z) of everything are free. The solver looks for the fewest blocks with which these segments still have all their
contacts, carry all pistons that only they carry, power what only they power, and are in one piece, while nothing of them is in the way of those pistons or of each other. Blocks and pistons of all others are left out, so a real
flyer with the same places along x never has less. That is a lower bound, in a box of SIZE x SIZE lanes."""
import sys, os, json, subprocess, argparse, collections, itertools, time
from pathlib import Path
from ortools.sat.python import cp_model
ROOT = Path(__file__).resolve().parents[4]; sys.path.insert(0, str(ROOT / 'tools'))
import exact_layout as E
EXE = str(ROOT / 'target/release/graph-construct.exe')
def world(flyer):
    w = json.loads(subprocess.run([EXE, 'world', flyer], capture_output=True, text=True, check=True).stdout); return w, E.World(w)
def pistons(w, W):
    """The pistons of the flyer: (piston, its x), and the segments that move or carry it."""
    out = []
    for d, (y, z, x) in zip(w['pistons'], w['at']):
        q = W.piston(d, (d['victim'], 'now', d['column'])); who = {q.victim} | {s for r in q.roles for by in r.by for s in by}; out.append((q, x, who, (y, z)))
    return out
def freed(w, W, some):
    """The same pistons, but whoever may carry one at a move may do so, not only who does it in the flyer (its victim and the one that brings it; not by chance a third one)."""
    out = []
    for q, x, who, lane in some:
        shape = sorted((tuple(sorted(r.track.on)), r.shots) for r in q.roles); src = {s for r in q.roles for by in r.by for s in by} - {q.victim}
        for sh in w['shares']:
            if sh['victim'] != q.victim or sh['pull'] != q.sticky: continue
            hit = [k for k in sh['spots'] if sorted((tuple(sorted(r['moves'])), tuple(map(tuple, r['shots']))) for r in w['spots'][k]['roles']) == shape]
            hit = [k for k in hit if src <= {s for r in w['spots'][k]['roles'] for _, by in r['carry'] for s in by}]
            if hit: break
        else: out.append((q, x, who, lane)); continue
        raw = w['spots'][hit[0]]; keep = src | {q.victim}
        new = W.piston({**raw, 'column': q.raw['column'], 'roles': [{**r, 'carry': [[False, [s for s in by if s in keep]] for _, by in r['carry']]} for r in raw['roles']]}, q.key)
        # the place of a piston depends on the role that is written first
        first = lambda p: min(p.roles, key=lambda r: r.fire).x; out.append((new, x + first(q) - first(new), who | keep, lane))
    return out
def solve(W, S, some, size=5, seconds=20, workers=4, power=None, margin=1, weigh=False, seed=0, limit=None, at_least=None, most=None, box=None, avoid=()):
    """some: (piston, x, who, ..). power: per piston the segments of S that have to power it one way or another (None: nobody has to). Returns (status, blocks per segment, bound, layout)."""
    M = cp_model.CpModel(); lanes = list(itertools.product(range(size), repeat=2)) if not box else list(itertools.product(range(box[0] + 2), range(box[1] + 2))); mine = [p for p in some if p[2] & set(S)]
    xs = {s: [] for s in S}
    for q, x, who, *_ in mine:
        for s in S:
            if q.victim == s: xs[s].append(x + W.contact(q, q.roles[0]))
            for r in q.roles:
                for t in r.track.on:
                    if s in r.by[t]: xs[s].append(r.at(t) + x - W.segments[s].made(t))
    X = {s: range(min(v) - margin, max(v) + margin + 1) for s, v in xs.items()}
    glue = {(s, y, z, x): M.new_bool_var('') for s in S for y, z in lanes for x in X[s]}; solid = {k: M.new_bool_var('') for k in glue}
    for k in glue: M.add_at_most_one(glue[k], solid[k])
    if box:  # blocks only in so many by so many lanes, pistons also in those around them
        for k in glue:
            if not (0 < k[1] <= box[0] and 0 < k[2] <= box[1]): M.add(glue[k] == 0); M.add(solid[k] == 0)
    by_lane = collections.defaultdict(list)
    for kind, table in ((E.GLUE, glue), (E.SOLID, solid)):
        for (s, y, z, x), v in table.items(): by_lane[y, z].append((x, kind, s, v))
    around = lambda y, z: [(side, *b) for side, lane in [(False, (y, z))] + [(True, (y + p, z + q)) for p, q in E.SIDES] for b in by_lane.get(lane, ())]
    seen = set()
    for (y, z), blocks in by_lane.items():
        for x, k, s, v in blocks:
            for side, x2, k2, f, u in around(y, z):
                if s < f and W.clash(k, s, k2, f, side, x2 - x): M.add_bool_or(~v, ~u)
    place = []; riders = {}
    for i, (q, x, who, *_) in enumerate(mine):
        at = {l: M.new_bool_var('') for l in lanes}; M.add_exactly_one(at.values()); place.append(at)
        for l, v in at.items():
            near = around(*l)
            if q.victim in S:
                k = (q.victim, *l, x + W.contact(q, q.roles[0]))
                M.add_bool_or(~v, glue[k], solid[k])
            for side, x2, kind, s, u in near:
                if W.trouble(kind, s, q, side, x2 - x): M.add_bool_or(~v, ~u)
            for r in q.roles:
                for t in r.track.on:
                    by = r.by[t] & set(S)
                    if not by: continue
                    can = [(s, u) for side, x2, kind, s, u in near if s in by and t in W.carried(kind, s, r, side, x2 - x)]
                    if not r.by[t] - set(S): M.add_bool_or(~v, *[u for _, u in can])
                    if weigh:
                        for s, u in can:
                            k = (q.key, r.shots, s, t)
                            if k not in riders: riders[k] = M.new_bool_var('')
                            M.add_bool_or(~v, ~u, riders[k])
    for i, j in itertools.combinations(range(len(mine)), 2):
        (q, x, *_), (p, x2, *_) = mine[i], mine[j]
        if q is p and x == x2:  # they look the same: the first one in the first lane
            M.add(sum(n * place[i][l] for n, l in enumerate(lanes)) <= sum(n * place[j][l] for n, l in enumerate(lanes)))
        if W.pistons_clash(q, p, x2 - x):
            for l in lanes: M.add_bool_or(~place[i][l], ~place[j][l])
    if power:
        need_power(M, W, S, mine, place, glue, solid, around, power)
    sizes = {}
    for s in S:
        own = [k for k in glue if k[0] == s]; used = {k: glue[k] + solid[k] for k in own}; n = M.new_int_var(1, 24, ''); M.add(n == sum(used.values())); sizes[s] = n; flow = collections.defaultdict(list)
        for i in range(1, 4):
            low, high = min(k[i] for k in own), max(k[i] for k in own); a, b = M.new_int_var(low, high, ''), M.new_int_var(low, high, ''); flow['ends'].append(b - a)
            for c in range(low, high + 1):
                there = M.new_bool_var('')
                for k in own:
                    if k[i] == c: M.add_implication(glue[k], there); M.add_implication(solid[k], there)
                M.add(a <= c).only_enforce_if(there); M.add(b >= c).only_enforce_if(there)
        M.add(sum(flow.pop('ends')) + 1 <= n)
        for k in own:
            for d in E.DIRS:
                to = (s, k[1] + d[1], k[2] + d[2], k[3] + d[0])
                if to not in used: continue
                way, f = M.new_bool_var(''), M.new_int_var(0, 24, ''); M.add(f <= 24 * way); flow[to].append(f); flow[k].append(-f); M.add_implication(solid[k], ~way) if d[0] != 1 else None
                M.add(used[to] == 1).only_enforce_if(way); M.add(used[k] == 1).only_enforce_if(way)
        root = {k: M.new_bool_var('') for k in own}; M.add_exactly_one(root.values())
        for k in own: src = M.new_int_var(0, 25, ''); M.add(src <= 25 * root[k]); M.add_implication(root[k], glue[k]); M.add(src + sum(flow[k]) == used[k])
    if weigh:
        for s in S:
            top = M.new_int_var(0, 24, '')
            for t in W.segments[s].on: M.add(top >= sum(v for k, v in riders.items() if k[2:] == (s, t)))
            sizes[s] = sizes[s] + top
    if limit:
        for s in S: M.add(sizes[s] <= limit[s])
    elif most is None: M.minimize(sum(sizes.values()))
    if most is not None: M.add(sum(sizes.values()) <= most)
    if at_least: M.add(sum(sizes.values()) >= at_least)
    for blocks, ps in avoid:  # not a layout that is known already
        have = [(glue if b[1] == 'G' else solid)[b[0], *b[2:]] for b in blocks] + [place[i][p[2]] for i, p in enumerate(ps)]; M.add(sum(have) <= len(have) - 1)
    sol = cp_model.CpSolver(); sol.parameters.max_time_in_seconds = seconds; sol.parameters.num_workers = workers; sol.parameters.random_seed = seed; st = sol.solve(M)
    if st not in (cp_model.OPTIMAL, cp_model.FEASIBLE): return sol.status_name(st), None, sol.best_objective_bound, None
    layout = [(s, 'G' if sol.value(glue[s, y, z, x]) else 'r', y, z, x) for s, y, z, x in glue if sol.value(glue[s, y, z, x]) or sol.value(solid[s, y, z, x])]
    return sol.status_name(st), {s: sol.value(n) for s, n in sizes.items()}, sol.best_objective_bound, (layout, [(q.victim, q.sticky, next(l for l in lanes if sol.value(at[l])), x) for at, (q, x, *_) in zip(place, mine)])
def need_power(M, W, S, mine, place, glue, solid, around, power):
    """Every piston i of power[i] gets it from a segment of S for each of its shots: redstone or a rod beside it, or glue of its own (or the cell of the piston itself) that a rod or an observer beside it faces. One block faces one cell. Which way it
    faces is only counted, not where else its power goes: power at a wrong time is not looked at (so this is a bound)."""
    face = {}; cells = collections.defaultdict(list)  # (s, cell, on) -> the solids that face it
    for (s, y, z, x), v in solid.items():
        plain = M.new_bool_var(''); some = [plain]; still = [plain]
        for on in (E.STILL, E.PULSE):
            for d in E.DIRS: f = M.new_bool_var(''); some.append(f); cells[s, y + d[1], z + d[2], x + d[0], on].append(f); still += [f] if on == E.STILL else []
        M.add(sum(some) == v); around = M.new_bool_var(''); M.add(sum(still) == around); cells[s, y, z, x, 'red'].append(around)  # a rod gives power around itself, as redstone
    lit = {}
    for (s, y, z, x, on), fs in cells.items():
        if on == 'red': lit[s, y, z, x, E.STILL, 'r'] = fs[0]; continue
        if (s, y, z, x) in glue: v = M.new_bool_var(''); M.add_implication(v, glue[s, y, z, x]); M.add_bool_or(~v, *fs); lit[s, y, z, x, on, 'g'] = v
        v = M.new_bool_var(''); M.add_bool_or(~v, *fs); lit[s, y, z, x, on, 'p'] = v
    where = collections.defaultdict(list)
    for (s, y, z, x, on, how), v in lit.items(): where[y, z].append((s, x, on, how, v))
    for i, at in enumerate(place):
        q, x0, *_ = mine[i]
        if i not in power: continue
        for (y, z, *more), v in at.items():
            x0 = more[0] if more else x0; near = [(False, b) for b in where.get((y, z), ())] + [(True, b) for p, r in E.SIDES for b in where.get((y + p, z + r), ())]
            for r in q.roles:
                for shot in r.shots:
                    M.add_bool_or(~v, *[u for side, (s, x, on, how, u) in near if W.fires((E.POINT, on, 0) if how == 'p' else (E.POWER, on), s, q, r, side, x - x0, shot)])
KIND = {'Glue': 'G', 'Redstone': 'R'} | {f'{what}({d})': f'{short}{d}' for what, short in (('Rod', 'S'), ('Observer', 'P')) for d in range(6)}  # how a state names its blocks
ON = {'S': E.STILL, 'P': E.PULSE}
def source(k, cell, own):
    """What gives power because of a block of this kind: the cell and the kind of power (a rod does so besides that where it is itself, as redstone). own: is there glue of the same segment at a cell?"""
    if k == 'R': return cell, (E.POWER, E.STILL)
    d = E.DIRS[int(k[1])]; to = (cell[0] + d[1], cell[1] + d[2], cell[2] + d[0]); return to, ((E.POWER, ON[k[0]]) if own(to) else (E.POINT, ON[k[0]], d[0]))
def through(W, z, on, x, f, X):
    """The power that glue of f at X passes on when a rod or an observer of z faces x in the same lane, or None (`relays` in exact_layout.py)"""
    return (E.THROUGH, on, z, x - X) if abs(X - x) <= E.FAR and W.faces(z, on, f, X - x) else None
def sources(W, cells, relays=True):
    """All that gives power, cells: {segment: {(y, z, x): kind}}: (the segment and block it comes from, the segments it takes, the segment it moves with, its lane, x, kind)"""
    out = []; lanes = collections.defaultdict(list)
    for s, v in cells.items():
        for (y, z, x), k in v.items():
            if k == 'G': lanes[y, z].append((s, x))
    for s, v in cells.items():
        for c, k in v.items():
            if k == 'G': continue
            if k[0] == 'S': out.append(((s, c), {s}, s, c[:2], c[2], (E.POWER, E.STILL)))
            to, kind = source(k, c, lambda at: v.get(at) == 'G'); out.append(((s, c), {s}, s, to[:2], to[2], kind))
            if k != 'R' and relays: out += [((s, c), {s, f}, f, to[:2], X, kind2) for f, X in lanes.get(to[:2], ()) if f != s and (kind2 := through(W, s, ON[k[0]], to[2], f, X))]
    return out
def lights(W, src, q, x, lane, r, shot):
    """Those of `sources` that give this piston power for this shot"""
    return [one for one in src if (d := abs(one[3][0] - lane[0]) + abs(one[3][1] - lane[1])) <= 1 and W.fires(one[5], one[2], q, r, d == 1, one[4] - x, shot)]
def feeder(W, w, p, relays=False):
    """The fewest segments that power this piston in the flyer, for all of its shots; {-1}: none that this knows. relays: also through glue of another segment (core.py knows that, `need_power` does not)."""
    q, x, _, lane = p; cells = collections.defaultdict(dict)
    for s, k, *c in w['cells']: cells[s][tuple(c)] = KIND.get(k, 'G')  # terracotta passes power on as glue does
    src = sources(W, cells, relays); sets = {frozenset()}
    for r in q.roles:
        for shot in r.shots: sets = {a | b for a in sets for b in {frozenset(one[1]) for one in lights(W, src, q, x, lane, r, shot)}}
    return set(min(sets, key=lambda s: (len(s), sorted(s)), default={-1}))
def climb(W, S, some, start, seconds, **more):
    """Asks for start blocks in all, then one more each time, until there is a layout: much quicker than asking for the fewest. Returns (what is proven: at least so many, the layout or None)."""
    end = time.time() + seconds; k = start
    while time.time() < end:
        st, got, _, layout = solve(W, S, some, seconds=end - time.time(), most=k, **more)
        if st == 'INFEASIBLE': k += 1
        elif got: return sum(got.values()), got, layout
        else: break
    return k, None, None
def show(layout):
    blocks, pistons = layout; ys = sorted({b[2] for b in blocks} | {p[2][0] for p in pistons}); zs = sorted({b[3] for b in blocks} | {p[2][1] for p in pistons}); xs = sorted({b[4] for b in blocks} | {p[3] for p in pistons})
    for y in ys:
        print(f'  y {y}:  ' + '   '.join(''.join(next((chr(48 + b[0]) if b[0] < 10 else chr(55 + b[0]) if b[1] == 'G' else 'abcdefghijklmnopqrs'[b[0]] for b in blocks if b[2:] == (y, z, x)), next((('<' if p[1] else '>') for p in pistons if p[2] == (y, z) and p[3] == x), '.')) for x in range(xs[0], xs[-1] + 1)) for z in zs))
if __name__ == '__main__':
    a = argparse.ArgumentParser(); a.add_argument('flyer'); a.add_argument('segments', nargs='*'); a.add_argument('--size', type=int, default=5); a.add_argument('--time', type=float, default=20); a.add_argument('--show', action='store_true'); a.add_argument('--power', action='store_true'); a.add_argument('--weigh', action='store_true'); a.add_argument('--margin', type=int, default=1); a = a.parse_args()
    w, W = world(a.flyer); some = pistons(w, W); real = collections.Counter(c[0] for c in w['cells'])
    for S in a.segments or map(str, range(len(W.segments))):
        S = list(map(int, S.split(','))); mine = [p for p in some if p[2] & set(S)]; power = None
        if a.power:  # those that are powered by one of S in the flyer
            power = {i for i, p in enumerate(mine) if feeder(W, w, p) <= set(S)}
        began = time.time(); low, got, layout = climb(W, S, some, 1, a.time, size=a.size, power=power, weigh=a.weigh, margin=a.margin)
        print(f"{S}: {got or 'open'}, at least {low}, real {[real[s] for s in S]}, {len(mine)} pistons, {len(power or ())} to power, {time.time() - began:.1f} s", flush=True)
        if a.show and layout: show(layout)
