"""Changes a flyer near what it is, with ANY graph for the free segments: mend.py FLYER --pl N --free 0,1,2 [--pairs] [--near 2] [--time 60] [--out FLYER], or --all SIZE: every group of so many segments that touch each other.
Like tools/exact_layout.py, which keeps the graph; here a free segment may get its moves from any kind of pistons, and with --pairs also from two stickies of which either one fires (NOTES.md)."""
import sys, json, itertools, argparse, collections, random, subprocess, time, contextlib, io
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor, as_completed
ROOT = Path(__file__).resolve().parents[4]; sys.path.insert(0, str(ROOT / 'tools'))
import exact_layout as E
LOUD = False  # prints all that the solver says

def close(w, far=3):
    """Which segments ever come near each other: blocks within so many steps when they are furthest in or out."""
    cells = collections.defaultdict(list); W = E.World(w)
    for s, k, y, z, x in w['cells']: cells[s].append((y, z, x))
    near = collections.defaultdict(set)
    for s, f in itertools.combinations(cells, 2):
        gaps = {W.segments[s].made(t) - W.segments[f].made(t) for t in range(w['c'])}
        if min(abs(a[0] - b[0]) + abs(a[1] - b[1]) + max(0, min(abs(a[2] - b[2] + g) for g in gaps) - 2) for a in cells[s] for b in cells[f]) <= far: near[s].add(f); near[f].add(s)
    return near

def try_(flyer, free, pl, near, seconds, jobs, pairs, out=None, seed=0, carriers=None, up=False):
    w = json.loads(subprocess.run([str(ROOT / 'target/release/graph-construct.exe'), 'world', flyer], capture_output=True, text=True, check=True).stdout); W = E.World(w); n = len(W.segments); began = time.time()
    state = dict(cells=w['cells'], pistons=list(zip(w['pistons'], w['at']))); turns = [E.Turn(W.segments, list(range(n)), (1, 0, 0, 1), 0, 0, 0)]
    if pairs is not None: w |= E.any_graph(W, free, carriers or close(w, 1), (set(carriers) if carriers else free) if pairs else (), hold=1)
    a = argparse.Namespace(near=near, shift=99, pl=pl, time=seconds, jobs=jobs, slick=False, relays=False, quiet=False, no_hint=False, set='', verbose=False, hard=False, fewest=False, pin=None, off=(), lazy=True, pairs=pairs, up=up)
    log = io.StringIO()
    with contextlib.redirect_stdout(log): found, total, loads = E.solve(a, random.Random(seed), w, W, turns, list(range(n)), {s: turns[0] for s in range(n)}, state, sorted(free))
    if LOUD: print(log.getvalue())
    said = log.getvalue().strip().splitlines()[-1]
    has = sum(1 for d, _ in found['pistons'] if d['roles'][0].get('leaves')) if total is not None else 0
    if out and total is not None: Path(out).write_text(json.dumps(dict(c=W.c, slime=W.slime, segments=[sorted(s.on) for s in W.segments], pl=pl, **found)))
    return free, total, has, round(time.time() - began), said[-150:], loads

if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('flyer'); p.add_argument('--pl', type=int); p.add_argument('--free'); p.add_argument('--near', type=int, default=2); p.add_argument('--time', type=float, default=60); p.add_argument('--jobs', type=int, default=3); p.add_argument('--out'); p.add_argument('--how', default='graph,any,pairs')
    a = p.parse_args(); hows = dict(graph=None, any=False, pairs=True, must='must')
    for how in a.how.split(','):
        r = try_(a.flyer, [int(s) for s in a.free.split(',')], a.pl, a.near, a.time, a.jobs, hows[how], a.out and a.out + '.' + how + '.json'); print(how, 'over', r[1], 'pistons of pairs', r[2], r[3], 's', r[4], flush=True)
