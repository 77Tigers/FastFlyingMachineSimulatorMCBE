"""Which pieces of a tiling could be a flyer? clump.py TILES.jsonl[:LINE] OUT.jsonl --sizes 8,12,16 [--pl 13] [--seconds 20] [--near 6] [--range 4]
TILES has lines of `graph-construct tile`. A clump is a set of places of the tiling. Every move of every segment in it gets a mover from the clump, by the rules of segments that make all moves in a
row: a pusher starts 4 ticks later, a puller of move k (from 0) starts 2k + 2 later. In the tilings a pusher stands 1 behind and a puller 2 + k ahead; what a mover is off from there costs glue, and so does a sideways
distance over 3; the arrows of the tiling itself are free. A segment weighs 6 (redstone, a block for each piston that moves it, as in the tiling) + the pistons that it brings + the glue of its
arrows. The solver (OR-Tools) chooses the places and the movers with the least weight above --pl. It says nothing about whether the blocks fit: that is for the builder."""
import argparse, itertools, json, os, sys, time
from ortools.sat.python import cp_model
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), *4 * ['..']); sys.path.append(os.path.join(ROOT, 'tools')); import graphs

def places(tile, near):
    """All (y, z, x, lag) at most `near` steps from the first one; lag 0 to the cycle."""
    m, c = tile['moves'], tile['cycle']; ways = [(*s['to'], s['x'], s['lag']) for s in tile['steps'] + [p['by'] for p in tile['pistons']]]; ways = {tuple(k * v for v in w) for w in ways for k in (1, -1)}
    norm = lambda y, z, x, t: (y, z, x - m * (t // c), t % c); seen = last = {(0, 0, 0, 0)}
    for _ in range(near): last = {norm(*map(sum, zip(a, w))) for a in last for w in ways} - seen; seen = seen | last
    return sorted(seen)
def step(tile, v, u):
    lag, x = u[3] - v[3], u[2] - v[2]
    return (u[0] - v[0], u[1] - v[1], x + tile['moves'], lag + tile['cycle']) if lag < 0 else (u[0] - v[0], u[1] - v[1], x, lag)
def beside(tile, v, w):
    y, z, x, t = map(sum, zip(v, w)); return y, z, x - tile['moves'] * (t // tile['cycle']), t % tile['cycle']
def own_moves(tile):
    """{(pull, move, *step)}: which move each mover of the tiling makes. A push can make several: the pistons of one kind share out the first ones."""
    out, used = set(), set()
    for p in sorted(tile['pistons'], key=lambda p: len(p['moves'])):
        k = min(t // 2 for t in p['moves'] if t // 2 not in used); used.add(k); out.add((p['pull'], k, *p['by']['to'], p['by']['x'], p['by']['lag']))
    return out
def movers(tile, sites, wide):
    """[(victim, move, kind, source, cost)]"""
    m, c = tile['moves'], tile['cycle']; own = own_moves(tile); found = []
    for (i, v), (j, u) in itertools.permutations(enumerate(sites), 2):
        lag, x = u[3] - v[3], u[2] - v[2]
        if lag < 0: lag, x = lag + c, x + m
        side = u[0] - v[0], u[1] - v[1]; far = abs(side[0]) + abs(side[1])
        if far > 3 + wide: continue
        kinds = ([('push', k, -1) for k in range(m)] if lag == 4 else []) + ([('pull', lag // 2 - 1, 1 + lag // 2)] if 2 <= lag <= 2 * m else [])
        for kind, k, at in kinds:
            cost = 0 if (kind == 'pull', k, *side, x, lag) in own else max(0, far - 3) + abs(x - at)
            if cost <= wide: found.append((i, k, kind, j, cost, (kind == 'pull', k, *side, x, lag) in own))
    return found
def cut(tile, piece, chosen):
    """The blocks and pistons of these places, out of a piece of the tiling (`tile -o X.txt`), as text that `build --from` reads."""
    m, c, word = tile['moves'], tile['cycle'], tile['word']; back = lambda lag: -sum(word[-t % c] == '1' for t in range(1, lag + 1)); kind, y0, z0, x0 = tile['cells'][0]
    want = {}; lines = [l.split() for l in open(piece)]; words = [l for l in lines if l[0] == 'word']; first = {}
    for l in lines:
        if l[0] == 'cell': first.setdefault(int(l[1]), tuple(map(int, l[3:6])))
    for new, (y, z, x, lag) in enumerate(chosen):
        w = word[-lag:] + word[:-lag] if lag else word
        want[next(s for s, at in first.items() if at == (y0 + y, z0 + z, x0 + x + back(lag)) and words[s][1] == w)] = new
    out = [' '.join(words[s]) for s in want]; skip = False; name = lambda by: by if by in '-*' else ','.join(str(want[int(b)]) for b in by.split(',') if int(b) in want) or '-'
    for l in lines:
        if l[0] in ('cell', 'piston'):
            skip = int(l[1]) not in want
            if not skip: l[1] = str(want[int(l[1])]); out.append(' '.join(l))
        elif l[0] == 'role' and not skip:
            carry = [name(by) for by in l[6:]]
            if carry.count('-') != l[6:].count('-'): out.pop(); skip = True
            else: out.append(' '.join(l[:6] + carry))
    return '\n'.join(out) + '\n'
def solve(tile, power, n, limit, near, wide, seconds, jobs, fixed=None, given=(), free=(), pulled=(), partners=0, sites=None):
    """fixed: these places and no others. given: those of them that something outside moves, as a piece of an endless flyer. free: those that may get other movers than in the tiling. pulled: those that nobody may push. partners: what every pair of segments that have to do with each other costs, compared with a block of glue."""
    sites = sites or places(tile, near); arrows = movers(tile, sites, wide); m = tile['moves']; model = cp_model.CpModel(); there = [model.new_bool_var('') for _ in sites]; model.add(sum(there) == n)
    if fixed: [model.add(there[i] == (s in fixed)) for i, s in enumerate(sites)]
    weigh = [[(6 - 4 + m) * t] for t in there]; made = {}; glue = []; chosen = []; needs = [[] for _ in sites]; number_ = {s: i for i, s in enumerate(sites)}
    lamps = {(p['pull'], *p['by']['to'], p['by']['x'], p['by']['lag']): w for p, w in zip(tile['pistons'], power)}
    for i, k, kind, j, cost, mine in arrows:
        for payer in ((i, j) if cost else (i,)):
            b = model.new_bool_var(''); model.add_implication(b, there[j]); made.setdefault((i, k), []).append(b); chosen.append((b, i, k, kind, j, cost, mine)); weigh[j].append(b)
            if cost: weigh[payer].append(cost * b); glue.append(cost * b)
            lamp = lamps[kind == 'pull', *step(tile, sites[i], sites[j])] if mine else 'none'  # None: its own segment powers it
            if lamp:
                far = lamp != 'none' and beside(tile, sites[i], lamp); at = number_.get(far)
                if at is None: q = b
                else: q = model.new_bool_var(''); model.add(q >= b - there[at])
                needs[j].append(q)
    for j, qs in enumerate(needs):
        r = model.new_int_var(0, 4 * n, ''); model.add(tile['lamp'] * r >= sum(qs)); weigh[j].append(r); glue.append(r)
    for i in range(len(sites)):
        for k in range(m): model.add(sum(made.get((i, k), [])) == (0 if sites[i] in given else there[i]))
    if fixed: [model.add(b == 0) for b, i, *_, mine in chosen if not mine and sites[i] not in free]  # these keep the movers of the tiling
    for b, i, k, kind, *_ in chosen:
        if kind == 'push' and sites[i] in pulled: model.add(b == 0)
    # One piece: the first place is in it, and a flow from there reaches every other one along arrows.
    root = sites.index((0, 0, 0, 0)); fixed or model.add(there[root] == 1); pairs = {}
    for b, i, k, kind, j, cost, _ in chosen: pairs.setdefault((min(i, j), max(i, j)), []).append(b)
    into = [[] for _ in sites]; out = [[] for _ in sites]
    for (i, j), bs in pairs.items():
        for a, z in ((i, j), (j, i)): f = model.new_int_var(0, n, ''); model.add(f <= n * sum(bs)); out[a].append(f); into[z].append(f)
    for i in range(len(sites) if not fixed else 0): model.add(sum(into[i]) - sum(out[i]) == (there[i] if i != root else 1 - n))
    over = []
    for i, w in enumerate(weigh):
        if sites[i] in given: continue
        o = model.new_int_var(0, 40, ''); model.add(sum(w) <= limit + o); over.append(o)
    pair = []
    for bs in pairs.values(): p = model.new_bool_var(''); pair.append(p); [model.add_implication(b, p) for b in bs]
    model.minimize(1000 * sum(over) + 10 * sum(glue) + 10 * partners * sum(pair) + sum(b for b, *_, mine in chosen if not mine)); solver = cp_model.CpSolver(); solver.parameters.max_time_in_seconds = seconds; solver.parameters.num_workers = jobs; said = solver.solve(model)
    if said not in (cp_model.OPTIMAL, cp_model.FEASIBLE): return dict(n=n, status=solver.status_name(said), sites=len(sites))
    at = [i for i, t in enumerate(there) if solver.value(t)]; number = {i: a for a, i in enumerate(at)}; got = [(number[i], 2 * k, kind, number[j], cost, mine) for b, i, k, kind, j, cost, mine in chosen if solver.value(b)]
    c = tile['cycle']; words = [''.join('1' if (t - sites[i][3]) % c in range(0, 2 * m, 2) else '0' for t in range(c)) for i in at]; arrows = {}
    for v, _, kind, s, *_ in got: arrows[v, kind, s] = arrows.get((v, kind, s), 0) + 1
    return dict(n=n, status=solver.status_name(said), over=sum(solver.value(o) for o in over), bound=round(solver.best_objective_bound / 1000, 2), glue=round(solver.value(sum(glue))), pulls=sum(a[2] == 'pull' for a in got), own=sum(a[5] for a in got), weights=[solver.value(sum(weigh[i])) for i in at], places=[sites[i] for i in at], made=got, text=graphs.text((words, arrows)) + ''.join(f'given {number[i]}\n' for i in at if sites[i] in given))
if __name__ == '__main__':
    arg = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); add = arg.add_argument; add('tiles'); add('out'); add('--sizes', default='8,12,16'); add('--pl', type=int, default=13); add('--seconds', type=float, default=20); add('--near', type=int, default=3); add('--range', type=int, default=4); add('--jobs', type=int, default=14); add('--lamp', type=int, default=3); add('--piece', help='a piece of the tiling that is large enough: then the blocks of every clump are written to OUT_N.txt'); a = arg.parse_args()
    path, _, line = a.tiles.rpartition(':') if a.tiles.rpartition(':')[2].isdigit() else (a.tiles, '', 1); tile = [json.loads(l) for l in open(path) if l[0] == '{'][int(line) - 1]
    tile['lamp'] = a.lamp; import power as lamps; power = [None if w == 'own' else w for w in lamps.which(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out', 'gc.exe'), tile, a.piece)]; print('power', power)
    for n in map(int, a.sizes.split(',')):
        t = time.time(); r = solve(tile, power, n, a.pl, a.near, a.range, a.seconds, a.jobs); r.update(tile=a.tiles, pl=a.pl, moves=tile['moves'], cycle=tile['cycle'], seconds=round(time.time() - t, 1)); r['start'] = f'{a.out[:-6]}_{n}_{a.pl}.txt' if a.piece and 'text' in r else None; open(a.out, 'a').write(json.dumps(r) + '\n')
        if a.piece and "text" in r: open(f'{a.out[:-6]}_{n}_{a.pl}.txt', 'w').write(cut(tile, a.piece, r['places']))
        print(n, *(f'{k}={r[k]}' for k in ('status', 'over', 'bound', 'glue', 'pulls', 'own', 'weights', 'seconds') if k in r), flush=True)
