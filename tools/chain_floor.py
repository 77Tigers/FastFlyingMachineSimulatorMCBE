"""The lightest endless chain: every segment is the same, a bit later and at another place, and is moved by the next one. chain_floor.py MOVES CYCLE [options]
All segments weigh the same, so this is the floor of the front part of a flyer, and with the right --step that of a loop. Asks the solver of exact_layout.py for every
way to put the next segment beside this one. "none" is a proof, for segments within --box, "?" means that the time was up.
STEP: how many blocks the next one is ahead when it is where this one was LAG ticks before. A loop once around the cycle needs MOVES together."""
import argparse, collections, functools, itertools, json, random, re, subprocess, sys, tempfile, time, types
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import exact_layout as X

def unit(a):
    """What repeats: the word of each of its segments, and arrows (source, victim, push or pull, moves). A victim above the unit's own numbers is in a later copy, one below 0 in an earlier one."""
    word = lambda start: ''.join('1' if (t - start) % a.cycle in range(0, 2 * a.moves, 2) else '0' for t in range(a.cycle))
    if not a.unit: return [word(0)], [(0, -1, 'push', a.moves - a.pulls)] * (a.pulls < a.moves) + [(0, a.back, 'pull', a.pulls)] * (a.pulls > 0)
    words, arrows = a.unit.split('|')
    return [w if len(w) == a.cycle else word(int(w)) for w in words.split()], [(int(s), int(v), 'push' if way == '>' else 'pull', int(n)) for s, way, v, n in (re.fullmatch(r'(-?\d+)([<>])(-?\d+):(\d+)', x).groups() for x in arrows.split())]

def ring(a):
    """A timing in which all copies of the unit are alike. Long enough that a segment has nothing to do with its own image."""
    words, arrows = unit(a); p = len(words); n = p * a.copies
    if a.copies * a.lag % a.cycle: raise SystemExit(f'{a.copies} copies, each {a.lag} ticks later, do not come round in {a.cycle} ticks')
    words = [''.join(words[k % p][(t - a.lag * (k // p)) % a.cycle] for t in range(a.cycle)) for k in range(n)]
    arrows = [((s + p * u) % n, (v + p * u) % n, way, count) for u in range(a.copies) for s, v, way, count in arrows]
    lines = [f'word {w}' for w in words] + [f'arrow {v} {way} {s} {count}' for s, v, way, count in arrows]  # the timing names the victim first
    # a flyer has its segments in any order: which one is which follows from their words and from who moves whom
    want = collections.defaultdict(set); near = collections.defaultdict(set)
    for s, v, _, _ in arrows: want[v].add(s); near[s].add(v); near[v].add(s)
    ticks = [[t for t in range(a.cycle) if x[t] == '1'] for x in words]; order = [0]
    while len(order) < n: order.append(next((k for k in range(n) if k not in order and near[k] & set(order)), None) if any(near[k] & set(order) for k in range(n) if k not in order) else next(k for k in range(n) if k not in order))
    def match(w, moved, name):
        if len(name) == n: return name
        k = order[len(name)]
        for s in range(n):
            if s in name.values() or w['segments'][s] != ticks[k]: continue
            new = {**name, k: s}
            if all((new[x] in moved[new[y]]) == (x in want[y]) for x in new for y in new if k in (x, y) and x != y) and (done := match(w, moved, new)): return done
    name = said = None
    with tempfile.TemporaryDirectory() as d:
        t = Path(d) / 'ring.t'; t.write_text('\n'.join(lines) + '\n')
        for seed in range(1, 6):
            f = Path(d) / f'ring{seed}.flyer'; said = subprocess.run([a.exe, 'build', '--timing', str(t), '--steps', '300', '--seed', str(seed), '-o', str(f)], capture_output=True, text=True)
            if not f.exists(): continue
            w = json.loads(subprocess.run([a.exe, 'world', str(f)], capture_output=True, text=True, check=True).stdout); moved = collections.defaultdict(set)
            for v, s in re.findall(r'^arrow (\d+) \w+ (\d+)', subprocess.run([a.exe, 'timing', str(f)], capture_output=True, text=True, check=True).stdout, re.M): moved[int(v)].add(int(s))
            # segments that touch by chance can move each other in place of the one that was asked for: then the next seed
            if name := match(w, moved, {}): break
    if not name: raise SystemExit(f'no ring could be built that has the timing of the unit: {said.stdout}{said.stderr}')
    w['segments'] = [w['segments'][name[k]] for k in range(n)]; w['slime'] = [w['slime'][name[k]] for k in range(n)]; name = {s: k for k, s in name.items()}
    for q in w['spots']:
        q['victim'] = name[q['victim']]
        for r in q['roles']: r['carry'] = [[any_, sorted(name[s] for s in by)] for any_, by in r['carry']]
    for one in w['shares'] + w['groups']: one['victim'] = name[one['victim']]
    return w

TURNS = {'same': (1, 0, 0, 1), 'quarter': (0, -1, 1, 0), 'half': (-1, 0, 0, -1), 'mirror': (1, 0, 0, -1), 'diagonal': (0, 1, 1, 0)}

def powers(W, turn, dy, dz, step, lag, p=1):
    """The images of the unit, its first p segments: the same turn again and again, forwards and backwards."""
    n = len(W.segments); one = X.Turn(W.segments, None, TURNS[turn], dy, dz, 0); A, B, C, D = one.turn; det = A * D - B * C
    back = X.Turn(W.segments, None, (det * D, -det * B, -det * C, det * A), 0, 0, 0); back.dy, back.dz = (-v for v in back.lane(dy, dz)); out = []
    for k in sorted(range(-((n // p - 1) // 2), n // p // 2 + 1), key=abs):
        at = lambda y, z, by=one if k > 0 else back: functools.reduce(lambda p, _: by.lane(*p), range(abs(k)), (y, z))
        o, y, z = at(0, 0), at(1, 0), at(0, 1)
        out.append(X.Turn(W.segments, [(s + k * p) % n for s in range(n)], (y[0] - o[0], z[0] - o[0], y[1] - o[1], z[1] - o[1]), *o, k * step, k * lag))
    return out

def pairs(turns, shifts):
    """Every way to turn or mirror the second segment of a pair out of the first that goes well with the step from copy to copy: twice is nothing, and the order of the two does not matter."""
    one = next(g for g in turns if g.names[0] == 2); corner = [(0, 0), (1, 0), (0, 1)]; reach = 2 * max(shifts) + 1
    for name, (a, b, c, d) in TURNS.items():
        for y, z in itertools.product(range(-reach, reach + 1), repeat=2):
            H = lambda p: (a * p[0] + b * p[1] + y, c * p[0] + d * p[1] + z)
            if (name, y, z) != ('same', 0, 0) and all(H(H(p)) == p and H(one.lane(*p)) == one.lane(*H(p)) for p in corner): yield name, y, z

def paired(turns, pair):
    """The images of one segment, if the second of every pair is an image of the first."""
    name, dy, dz = pair; a, b, c, d = TURNS[name]; out = list(turns)
    for g in turns:
        at = lambda y, z: g.lane(a * y + b * z + dy, c * y + d * z + dz); o, y, z = at(0, 0), at(1, 0), at(0, 1)
        out.append(X.Turn(g.segments, [g.names[s ^ 1] for s in range(len(g.names))], (y[0] - o[0], z[0] - o[0], y[1] - o[1], z[1] - o[1]), *o, g.ahead, g.ticks))
    return out

def ask(job):
    a, w, turn, dy, dz, step, colours, pair, pl = job; began = time.time(); p = len(colours) - 1; n = len(w['segments'])
    a = types.SimpleNamespace(**{**vars(a), **dict(pl=pl, hard=True, quiet=True, near=0, shift=0, no_hint=True, verbose=False, fewest=False, pin=None, slick=False, set='')})
    # colours: which of the unit's segments have slime and which honey, and whether that changes from copy to copy
    w = {**w, 'slime': [(colours[k % p] + colours[p] * (k // p)) % 2 == 0 for k in range(n)]}
    W = X.World(w); turns = powers(W, turn, dy, dz, step, a.lag, p); turns = paired(turns, pair) if pair else turns; rng = random.Random(1)
    side, long = a.box; low = -(side // 2); wide = range(low - side // 2, low + side + side // 2)
    room = {0: {(y, z, x) for y in range(low, low + side) for z in range(low, low + side) for x in range(long)}, **{q: {(y, z, x) for y in wide for z in wide for x in range(-long, 2 * long)} for q in range(1, p)}}
    unit = [0] if pair else list(range(p)); to_rep = {s: next(g for g in turns if g.names[s] in unit) for s in range(n)}
    found, total, loads = X.solve(a, rng, w, W, turns, unit, to_rep, dict(cells=[], pistons=[]), unit, room)
    said = 'yes' if total is not None else 'none' if loads == 'INFEASIBLE' else '?'
    cells = [c for c in found['cells'] if c[0] < p] if total is not None else []
    # all copies, as `graph-construct build --from FILE.txt` reads them
    whole = '\n'.join([*(f"word {''.join('1' if t in on else '0' for t in range(a.cycle))} {'slime' if soft else 'honey'}" for on, soft in zip(w['segments'], w['slime'])), X.text(found)]) if cells else ''
    return job[2:], said, time.time() - began, cells, whole

def main():
    arg = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); add = arg.add_argument
    add('moves', type=int); add('cycle', type=int); add('--lag', type=int, default=4); add('--copies', type=int, default=12); add('--pulls', type=int, default=0, help='so many of the moves are pulls, by the segment before (--back: how many before)')
    add('--unit', help='what repeats, if that is more than one segment: "0 6 | 0>2:2 1>2:2 .." are the ticks at which its segments begin to move (or whole words of 0 and 1), then who pushes (>) or pulls (<) whom how often. Later copies (in time, so further back) have higher numbers')
    add('--pair', action='store_true', help='the unit has two segments, and the second does the same as the first at the same time: only ask for flyers in which it is a turned or mirrored image of the first')
    add('--back', type=int, default=1); add('--steps', default='-1,0,1,2'); add('--turns', default='same,quarter,half'); add('--shifts', default='0,1,2,3'); add('--box', type=int, nargs=2, help='width and length of the room for the glue and power of a segment; if not given as large as it can need with one segment in the unit')
    add('--pl', type=int, nargs='+', default=[14]); add('--time', type=float, default=60); add('--jobs', type=int, default=1); add('--parallel', type=int, default=7); add('--relays', action='store_true'); add('--out', help='a text file for the copies of the lightest chain so far, that `graph-construct build --timing T --from FILE.txt` can go on from')
    add('--exe', default=str(X.ROOT / 'target/release/graph-construct.exe'))
    a = arg.parse_args(); w = ring(a); p = len(unit(a)[0])
    # Each segment carries as many pistons as it makes moves, and what is left holds together: that fits in a box of its number of blocks.
    if not a.box: a.box = [max(a.pl) - a.moves] * 2
    shifts = list(map(int, a.shifts.split(','))); jobs = []
    for turn, dy, dz, step in itertools.product(a.turns.split(','), shifts, shifts, map(int, a.steps.split(','))):
        if turn in ('same', 'half') and dy < dz: continue
        # All segments of one colour is never better than this.
        images = list(pairs(powers(X.World(w), turn, dy, dz, step, a.lag, p), shifts)) if a.pair else [None]
        jobs += [(turn, dy, dz, step, (0, *c), i) for i in images for c in itertools.product((0, 1), repeat=p) if any(c) and (a.copies % 2 == 0 or not c[-1])]
    best = {}; open_ = collections.Counter()
    with ProcessPoolExecutor(a.parallel) as pool:
        left = jobs
        for pl in sorted(a.pl, reverse=True):
            on = []
            for key, said, took, cells, whole in pool.map(ask, [(a, w, *j, pl) for j in left]):
                if said == 'none': continue
                on.append(key[:-1]); open_[key[3], pl] += said == '?'
                if said == 'yes':
                    if key[3] not in best or best[key[3]][0] > pl: best[key[3]] = (pl, key[:-1], cells, whole)
                    if a.out and pl == min(b[0] for b in best.values()): Path(a.out).write_text(whole)
                    print(f'  PL{pl} step {key[3]} {key[:-1]} in {took:.0f} s', flush=True)
            left = on
            print(f'PL{pl}:', len(on), 'of', len(jobs), 'ways left;', 'found with step', sorted(s for s in best if best[s][0] == pl), 'time up', {s: n for (s, p), n in open_.items() if p == pl and n}, flush=True)
            if not on: break
    for s in sorted(best):
        print('step', s, 'PL', best[s][0], best[s][1], best[s][2])

if __name__ == '__main__': main()
