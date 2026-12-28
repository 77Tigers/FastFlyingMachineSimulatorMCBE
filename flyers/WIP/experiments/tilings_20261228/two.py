"""The same as any.py with several different segments in the box: two.py MOVES CYCLE "PULLS LAG;PULLS LAG" --pl 6 [--steps N | --lags ..] [--minutes N] [--parallel N] [--out FILE]
Segment k of the box starts LAG ticks later than the first and gets PULLS of its moves by pulls, from any segment near by; "3 0;1 2;.." . Every segment has to be as light as --pl, or --pls 6,7 for each its own."""
import argparse, collections, functools, itertools, json, os, random, sys, time, types; from concurrent.futures import ProcessPoolExecutor, as_completed
import any as A; X, C, ROOT = A.X, A.C, A.ROOT
@functools.lru_cache(8)
def torus(lags, unit, moves, cycle, near, apart, exe):
    sizes = [next(n for n in itertools.count(apart) if n * lag % cycle == 0) for lag in lags]; copies = list(itertools.product(*map(range, sizes))); p = len(unit); number = {(k, u): i * p + u for i, k in enumerate(copies) for u in range(p)}
    words = [''.join('1' if (t - unit[u][1] - sum(i * l for i, l in zip(k, lags))) % cycle in range(0, 2 * moves, 2) else '0' for t in range(cycle)) for k in copies for u in range(p)]; by = [d for d in itertools.product(range(-near, near + 1), repeat=len(lags)) if sum(map(abs, d)) <= near]
    lines = [f'word {w}' for w in words] + ['dot ' + ' '.join(map(str, sorted({number[tuple((i + j) % s for i, j, s in zip(k, d, sizes)), v] for d in by for v in range(p)} - {number[k, u]}))) for k in copies for u in range(p)]; n = len(words)
    return sizes, number, C.world(exe, lines + [f'arrow {i} {way} {n + i} {count}' for i in range(n) for way, count in (('push', moves - unit[i % p][0]), ('pull', unit[i % p][0])) if count])
def ask(job):
    a, lags, at, colours, own = job; began = time.time(); sizes, number, w = torus(lags, a.unit, a.moves, a.cycle, a.near, a.apart, a.exe); p = len(a.unit); back = {i: k for k, i in number.items()}; colours = tuple(c if n % 2 == 0 else 0 for c, n in zip(colours, sizes))
    w = {**w, 'slime': [(sum(c * i for c, i in zip(colours, back[s][0])) + own[back[s][1]]) % 2 == 0 for s in range(len(number))]}; W = X.World(w); turns = []; far = [min(a.box, l - a.moves - 1) for l in a.pls]; reach = 2 * (max(far) + a.wide) + 1
    for k in sorted(itertools.product(*[range(1 - a.apart, a.apart)] * len(sizes)), key=lambda k: sum(map(abs, k))):
        y, z, x = (sum(i * q[d] for i, q in zip(k, at)) for d in range(3))
        if abs(y) + abs(z) <= reach and abs(x) <= reach + a.moves + 3: turns.append(X.Turn(W.segments, [number[tuple((i + j) % n for i, j, n in zip(back[s][0], k, sizes)), back[s][1]] for s in range(len(number))], (1, 0, 0, 1), y, z, x, sum(i * lag for i, lag in zip(k, lags))))
    ball = lambda r, b: {(y, z, x) for y in range(-r, r + 1) for z in range(-r, r + 1) for x in range(-b, r + 1) if abs(y) + abs(z) + abs(x) <= r}
    room = {0: ball(far[0], 1), **{u: ball(far[u] + a.wide, far[u] + a.wide) for u in range(1, p)}}; home = number[(0,) * len(sizes), 0]; unit = [home + u for u in range(p)]; to_rep = {s: next((g for g in turns if g.names[s] in unit), turns[0]) for s in range(len(number))}
    b = types.SimpleNamespace(pl=max(a.pls), hard=True, quiet=True, near=0, shift=0, no_hint=True, verbose=False, fewest=False, pin=home, slick=a.slick, set='', relays=a.relays, time=a.time, jobs=1, rounds=1, lazy=True, aim={home + u: l for u, l in enumerate(a.pls)})
    f, total, loads = X.solve(b, random.Random(1), w, W, turns, unit, to_rep, dict(cells=[], pistons=[]), unit, room); said = 'yes' if total is not None else 'none' if loads == 'INFEASIBLE' else '?'
    found = [c for c in f['cells'] if c[0] in unit], [(d['victim'], d['sticky'], q, sorted(t for r in d['roles'] for t in r['moves'])) for d, q in f['pistons'] if d['victim'] in unit], {str(k): v for k, v in loads.items()} if said == 'yes' else None
    return lags, at, (colours, own), said, time.time() - began, found if said == 'yes' else None
def main():
    arg = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); add = arg.add_argument
    add('moves', type=int); add('cycle', type=int); add('unit'); add('--pl', type=int); add('--pls'); add('--lags'); add('--steps', type=int, default=1); add('--time', type=float, default=15); add('--parallel', type=int, default=7); add('--reach', type=int, default=3); add('--wide', type=int, default=2, help='how far the glue of the others may be away'); add('--box', type=int, default=5); add('--near', type=int, default=2); add('--apart', type=int, default=5); add('--slick', action='store_true'); add('--relays', action='store_true'); add('--seed', type=int, default=1); add('--out'); add('--minutes', type=float, default=1); add('--exe', default=os.path.join(ROOT, 'target/release/gc-world.exe'))
    a = arg.parse_args(); a.exe = os.path.abspath(a.exe); a.unit = tuple(tuple(map(int, u.split())) for u in a.unit.split(';')); a.pls = list(map(int, a.pls.split(','))) if a.pls else [a.pl] * len(a.unit); rng = random.Random(a.seed); r = range(-a.reach, a.reach + 1); places = [q for q in itertools.product(r, r, r) if q[:2] != (0, 0)]; first = [q for q in places if q[0] >= q[1] >= 0]
    kinds = [tuple(map(int, a.lags.split(',')))] if a.lags else [l for l in itertools.product(range(0, a.cycle, 2), repeat=a.steps) if any(l) and l[0] <= a.cycle // 2]; steps = len(kinds[0]); colours = list(itertools.product((0, 1), repeat=steps)); own = list(itertools.product((0,), *[(0, 1)] * (len(a.unit) - 1)))
    jobs = ((rng.choice(kinds), (rng.choice(first), *(rng.choice(places) for _ in range(steps - 1))), rng.choice(colours), rng.choice(own)) for _ in itertools.count()); count, light, took, log, until = collections.Counter(), [], [], open(a.out, 'a') if a.out else None, time.time() + 60 * a.minutes
    with ProcessPoolExecutor(a.parallel) as pool:
        on = set(); more = lambda: time.time() < until and on.add(pool.submit(ask, (a, *next(jobs))))
        for _ in range(2 * a.parallel): more()
        while on:
            f = next(as_completed(on)); on.discard(f); lags, at, c, said, t, found = f.result(); took.append(t); count[said] += 1; more()
            if said == 'yes': light.append((lags, at, c)); log and (log.write(json.dumps(dict(moves=a.moves, cycle=a.cycle, unit=a.unit, lags=lags, pls=a.pls, at=at, colours=c, found=found)) + '\n'), log.flush())
    print(f'N{a.moves} unit {a.unit} PL{a.pls} {steps} steps: {dict(count)}, middle {sorted(took)[len(took) // 2]:.1f} s; {light[:2]}', flush=True)
if __name__ == '__main__': main()
