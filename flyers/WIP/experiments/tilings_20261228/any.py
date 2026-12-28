"""How light is a segment if space is filled with copies of it, and any copy near by may move it? any.py MOVES CYCLE PULLS --lags 4 | 4,2 | 4,2,6 | --steps 2 (any lags) --pl 14 12 10 [--minutes N] [--parallel N] [--time S] [--out FILE]
One to three steps lead from copy to copy: to another place, where the copy does the same LAGS[k] ticks later. PULLS of the moves are pulls, the others pushes; which copy does what is up to the solver (tools/exact_layout.py).
Steps are tried at random, or --at "y,z,x;y,z,x" (x: how much further ahead the copy is when it is where this one was LAG ticks before). Every place that works at one PL is asked for the next one right away."""
import argparse, collections, functools, itertools, json, os, random, sys, time, types; from concurrent.futures import ProcessPoolExecutor, as_completed
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), *4 * ['..']); sys.path.append(os.path.join(ROOT, 'tools')); import chain_floor as C, exact_layout as X
@functools.lru_cache(8)
def torus(lags, key):
    a = types.SimpleNamespace(**dict(key), lags=lags)
    sizes = [next(n for n in itertools.count(a.apart) if n * lag % a.cycle == 0) for lag in a.lags]; copies = list(itertools.product(*map(range, sizes))); number = {k: i for i, k in enumerate(copies)}; n = len(copies)
    words = [''.join('1' if (t - sum(i * l for i, l in zip(k, a.lags))) % a.cycle in range(0, 2 * a.moves, 2) else '0' for t in range(a.cycle)) for k in copies]; near = [d for d in itertools.product(range(-a.near, a.near + 1), repeat=len(a.lags)) if any(d) and sum(map(abs, d)) <= a.near + 1]
    lines = [f'word {w}' for w in words] + ['dot ' + ' '.join(map(str, sorted({number[tuple((i + j) % s for i, j, s in zip(k, d, sizes))] for d in near} - {number[k]}))) for k in copies]
    lines += [f'arrow {i} {way} {n + i} {count}' for i in range(n) for way, count in (('push', a.moves - a.pulls), ('pull', a.pulls)) if count]
    return sizes, number, C.world(a.exe, lines)
@functools.lru_cache(12)
def world(lags, key, colours):
    """What the solver knows of these segments. What it works out about two blocks or pistons has nothing to do with where the steps go, so the next place can use it."""
    sizes, number, w = torus(lags, key); w = {**w, 'slime': [sum(c * i for c, i in zip(colours, k)) % 2 == 0 for k in number]}; return w, X.World(w)
def ask(job):
    a, lags, at, colours, pls = job; began = time.time(); a = types.SimpleNamespace(**{**vars(a), 'lags': lags}); key = tuple((k, getattr(a, k)) for k in ('moves', 'cycle', 'pulls', 'near', 'apart', 'exe')); sizes, number, w = torus(lags, key)
    colours = tuple(c if n % 2 == 0 else 0 for c, n in zip(colours, sizes)); back = {i: k for k, i in number.items()}; w, W = world(lags, key, colours); reach = 2 * min(a.box, max(pls) - a.moves - 1) + 1; turns = C.powers(W, a.turn, *at[0], lags[0]) if a.turn != 'same' else []
    for k in sorted(itertools.product(*[range(1 - a.apart, a.apart)] * len(sizes)), key=lambda k: sum(map(abs, k))) if a.turn == 'same' else ():
        y, z, x = (sum(i * p[d] for i, p in zip(k, at)) for d in range(3))
        if any(k) and y == z == 0 and abs(x) < 3 and max(map(abs, k)) < 3: return lags, at, colours, None, 'none', 0, None  # two copies in the same lane, one right in front of the other
        if abs(y) + abs(z) <= 2 * min(a.box, max(pls) - a.moves - 1) + 1 and abs(x) <= 2 * a.box + a.moves + 3: turns.append(X.Turn(W.segments, [number[tuple((i + j) % n for i, j, n in zip(back[s], k, sizes))] for s in range(len(number))], (1, 0, 0, 1), y, z, x, sum(i * lag for i, lag in zip(k, a.lags))))
    # Glue at the origin, none further back. What holds together and has so few blocks is that close to it.
    far = lambda pl: min(a.box, pl - a.moves - 1)
    room = lambda pl: {0: {(y, z, x) for y in range(-far(pl), far(pl) + 1) for z in range(-far(pl), far(pl) + 1) for x in range(-1, far(pl) + 1) if abs(y) + abs(z) + abs(x) <= far(pl)}}
    to_rep = {s: next((g for g in turns if g.names[s] == 0), turns[0]) for s in range(len(number))}
    best = said = None; found = None
    for pl in pls:
        b = types.SimpleNamespace(pl=pl, hard=True, quiet=True, near=0, shift=0, no_hint=True, verbose=False, fewest=False, pin=0, slick=a.slick, set='', relays=a.relays, time=a.time, jobs=1, rounds=1, lazy=True)
        f, total, loads = X.solve(b, random.Random(1), w, W, turns, [0], to_rep, dict(cells=[], pistons=[]), [0], room(pl)); said = 'yes' if total is not None else 'none' if loads == 'INFEASIBLE' else '?'
        if said != 'yes': break
        best = pl; mine = [d for d, _ in f['pistons'] if d['victim'] == 0]; movers = collections.Counter((('pull' if d['sticky'] else 'push'), str([back[s] for s in c[1]])) for d in mine for r in d['roles'][:1] for c in [r['carry'][r['moves'][0]]] ) ; found = [c for c in f['cells'] if c[0] == 0], [(d['sticky'], p, sorted(t for r in d['roles'] for t in r['moves'])) for d, p in f['pistons'] if d['victim'] == 0], [[*k, n] for k, n in movers.items()]
    return lags, at, colours, best, said, time.time() - began, found
def main():
    arg = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); add = arg.add_argument
    add('moves', type=int); add('cycle', type=int); add('pulls', type=int); add('--lags'); add('--steps', type=int, default=1); add('--pl', type=int, nargs='+', required=True); add('--time', type=float, default=10); add('--parallel', type=int, default=7); add('--reach', type=int, default=3); add('--box', type=int, default=5, help='no block is further than this from the rearmost glue, in steps'); add('--near', type=int, default=2); add('--apart', type=int, default=5); add('--at'); add('--turn', default='same', choices=list(C.TURNS), help='with one step: every copy is turned or mirrored like this out of the one before it'); add('--slick', action='store_true'); add('--all', action='store_true'); add('--relays', action='store_true'); add('--seed', type=int, default=1); add('--out'); add('--minutes', type=float, default=1); add('--exe', default=os.path.join(ROOT, 'target/release/gc-world.exe'))
    a = arg.parse_args(); a.exe = os.path.abspath(a.exe); a.pl.sort(reverse=True); began = time.time(); rng = random.Random(a.seed); r = range(-a.reach, a.reach + 1); places = [p for p in itertools.product(r, r, r) if p[:2] != (0, 0) or a.turn != 'same']
    if a.lags: kinds = [tuple(map(int, a.lags.split(',')))]
    else: kinds = [l for l in itertools.product(range(0, a.cycle, 2), repeat=a.steps) if any(l) and l[0] <= a.cycle // 2]  # a step back is as good as a step
    steps = len(kinds[0]); colours = [c for c in itertools.product((0, 1), repeat=steps) if any(c)]
    first = [p for p in places if p[0] >= p[1] >= 0 or a.turn in ('mirror', 'diagonal', 'quarter') and p[0] >= 0]  # the others are the same, turned or mirrored
    if a.at: jobs = [(l, tuple(tuple(map(int, p.split(','))) for p in a.at.split(';')), c) for l in kinds for c in colours]
    elif a.all: jobs = [(l, (p, *q), c) for l in kinds for p in first for q in itertools.product(places, repeat=steps - 1) for c in colours]; rng.shuffle(jobs)
    else: jobs = ((rng.choice(kinds), (rng.choice(first), *(rng.choice(places) for _ in range(steps - 1))), rng.choice(colours)) for _ in itertools.count())
    count, light, took, log, until = collections.Counter(), collections.defaultdict(list), [], open(a.out, 'a') if a.out else None, time.time() + 60 * a.minutes
    with ProcessPoolExecutor(a.parallel) as pool:
        todo = iter(jobs); on = set(); more = lambda: time.time() < until and (j := next(todo, None)) and on.add(pool.submit(ask, (a, *j, a.pl)))
        for _ in range(2 * a.parallel): more()
        while on:
            f = next(as_completed(on)); on.discard(f); lags, at, c, best, said, t, found = f.result(); took.append(t); count[best, said] += 1; more()
            if best: light[best].append((lags, at, c)); log and (log.write(json.dumps(dict(moves=a.moves, cycle=a.cycle, pulls=a.pulls, turn=a.turn, slick=a.slick, lags=lags, pl=best, below=said, at=at, colours=c, found=found)) + '\n'), log.flush())
    best = min(light, default=None); print(f'N{a.moves} {a.moves - a.pulls} pushes {a.pulls} pulls, {steps} steps {a.turn}: lightest PL{best} at {light.get(best, [])[:3]}; {len(took)} {'of ' + str(len(jobs)) if a.at or a.all else 'random'} places, (lightest, one PL below that): {dict(count)}; middle {sorted(took)[len(took) // 2]:.1f} s', flush=True)
if __name__ == '__main__': main()
