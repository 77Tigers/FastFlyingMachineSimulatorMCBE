"""The lightest endless chain: every segment is the same, a bit later and at another place, and is moved by the next one. chain_floor.py MOVES CYCLE [options]
All segments weigh the same, so this is the floor of the front part of a flyer, and with the right --step that of a loop. Asks the solver of exact_layout.py for every
way to put the next segment beside this one. "none" is a proof, for segments within --box, "?" means that the time was up.
STEP: how many blocks the next one is ahead when it is where this one was LAG ticks before. A loop once around the cycle needs MOVES together."""
import argparse, collections, functools, itertools, json, random, subprocess, sys, tempfile, time, types
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import exact_layout as X

def ring(a, pushes, pulls):
    """A timing in which all segments are alike. Long enough that a segment has nothing to do with its own image."""
    n = a.copies; start = lambda j: ''.join('1' if (t - a.lag * j) % a.cycle in range(0, 2 * a.moves, 2) else '0' for t in range(a.cycle))
    lines = [f'word {start(j)}' for j in range(n)]
    for j in range(n):
        if pushes: lines.append(f'arrow {j} push {(j + 1) % n} {pushes}')
        if pulls: lines.append(f'arrow {j} pull {(j - a.back) % n} {pulls}')
    with tempfile.TemporaryDirectory() as d:
        t = Path(d) / 'ring.t'; t.write_text('\n'.join(lines) + '\n'); f = Path(d) / 'ring.flyer'
        for seed in range(1, 6):
            said = subprocess.run([a.exe, 'build', '--timing', str(t), '--steps', '300', '--seed', str(seed), '-o', str(f)], capture_output=True, text=True)
            if f.exists(): break
        else: raise SystemExit(f'the ring cannot be built: {said.stdout}{said.stderr}')
        w = json.loads(subprocess.run([a.exe, 'world', str(f)], capture_output=True, text=True, check=True).stdout)
    # a flyer has its segments in any order: number them again, the one that moves k is k + 1
    late = lambda s: sorted((t + a.lag) % a.cycle for t in w['segments'][s]); order = [0]
    others = collections.defaultdict(set)
    for q in w['spots']:
        for r in q['roles']:
            for _, by in r['carry']: others[q['victim']] |= set(by) - {q['victim']}
    if pulls and not pushes: raise SystemExit('a chain needs a push')
    while len(order) < n: order.append(next(s for s in sorted(others[order[-1]]) if w['segments'][s] == late(order[-1]) and s not in order))
    name = {s: k for k, s in enumerate(order)}; w['segments'] = [w['segments'][s] for s in order]; w['slime'] = [k % 2 == 0 for k in range(n)]
    for q in w['spots']:
        q['victim'] = name[q['victim']]
        for r in q['roles']: r['carry'] = [[any_, sorted(name[s] for s in by)] for any_, by in r['carry']]
    for one in w['shares'] + w['groups']: one['victim'] = name[one['victim']]
    return w

TURNS = {'same': (1, 0, 0, 1), 'quarter': (0, -1, 1, 0), 'half': (-1, 0, 0, -1), 'mirror': (1, 0, 0, -1), 'diagonal': (0, 1, 1, 0)}

def powers(W, turn, dy, dz, step, lag):
    """The images of segment 0: the same turn again and again, forwards and backwards."""
    n = len(W.segments); one = X.Turn(W.segments, None, TURNS[turn], dy, dz, 0); A, B, C, D = one.turn; det = A * D - B * C
    back = X.Turn(W.segments, None, (det * D, -det * B, -det * C, det * A), 0, 0, 0); back.dy, back.dz = (-v for v in back.lane(dy, dz)); out = []
    for k in sorted(range(-(n // 2) + 1, n // 2 + 1), key=abs):
        at = lambda y, z, by=one if k > 0 else back: functools.reduce(lambda p, _: by.lane(*p), range(abs(k)), (y, z))
        o, y, z = at(0, 0), at(1, 0), at(0, 1)
        out.append(X.Turn(W.segments, [(s + k) % n for s in range(n)], (y[0] - o[0], z[0] - o[0], y[1] - o[1], z[1] - o[1]), *o, k * step, k * lag))
    return out

def ask(job):
    a, w, turn, dy, dz, step, pl = job; began = time.time()
    a = types.SimpleNamespace(**{**vars(a), **dict(pl=pl, hard=True, quiet=True, near=0, shift=0, no_hint=True, verbose=False, fewest=False, pin=None, slick=False, set='')})
    W = X.World(w); turns = powers(W, turn, dy, dz, step, a.lag); rng = random.Random(1)
    side, long = a.box; low = -(side // 2)
    room = {0: {(y, z, x) for y in range(low, low + side) for z in range(low, low + side) for x in range(long)}}
    to_rep = {s: next(g for g in turns if g.names[s] == 0) for s in range(len(W.segments))}
    found, total, loads = X.solve(a, rng, w, W, turns, [0], to_rep, dict(cells=[], pistons=[]), [0], room)
    said = 'yes' if total is not None else 'none' if loads == 'INFEASIBLE' else '?'
    cells = [c[1:] for c in found['cells'] if c[0] == 0] if total is not None else []
    return (turn, dy, dz, step, pl), said, time.time() - began, cells, [(d, at) for d, at in found['pistons'] if d['victim'] == 0] if cells else []

def main():
    arg = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); add = arg.add_argument
    add('moves', type=int); add('cycle', type=int); add('--lag', type=int, default=4); add('--copies', type=int, default=12); add('--pulls', type=int, default=0, help='so many of the moves are pulls, by the segment before (--back: how many before)')
    add('--back', type=int, default=1); add('--steps', default='-1,0,1,2'); add('--turns', default='same,quarter,half'); add('--shifts', default='0,1,2,3'); add('--box', type=int, nargs=2, default=[5, 6])
    add('--pl', type=int, nargs='+', default=[14]); add('--time', type=float, default=60); add('--jobs', type=int, default=1); add('--parallel', type=int, default=7); add('--relays', action='store_true'); add('--out')
    add('--exe', default=str(X.ROOT / 'target/release/graph-construct.exe'))
    a = arg.parse_args(); w = ring(a, a.moves - a.pulls, a.pulls)
    shifts = list(map(int, a.shifts.split(','))); jobs = []
    for turn, dy, dz, step in itertools.product(a.turns.split(','), shifts, shifts, map(int, a.steps.split(','))):
        if turn in ('same', 'half') and dy < dz: continue
        jobs.append((turn, dy, dz, step))
    best = collections.defaultdict(lambda: (99, None)); open_ = collections.Counter()
    with ProcessPoolExecutor(a.parallel) as pool:
        left = jobs
        for pl in sorted(a.pl, reverse=True):
            on = []
            for key, said, took, cells, pistons in pool.map(ask, [(a, w, *j, pl) for j in left]):
                if said == 'none': continue
                on.append(key[:4]); open_[key[3], pl] += said == '?'
                if said == 'yes':
                    if best[key[3]][0] > pl: best[key[3]] = (pl, key[:3], cells, pistons)
                    print(f'  PL{pl} step {key[3]} {key[:3]} in {took:.0f} s', flush=True)
            left = on
            print(f'PL{pl}:', len(on), 'of', len(jobs), 'ways left;', 'found with step', sorted(s for s in best if best[s][0] == pl), 'time up', {s: n for (s, p), n in open_.items() if p == pl and n}, flush=True)
            if not on: break
    for s in sorted(best):
        print('step', s, 'PL', best[s][0], best[s][1], [(k, y, z, x) for k, y, z, x in best[s][2]])
    if a.out: json.dump({s: dict(pl=b[0], way=b[1], cells=b[2], pistons=b[3]) for s, b in best.items()}, open(a.out, 'w'))

if __name__ == '__main__': main()
