"""Makes a flyer lighter by changing a few segments at a time, with any graph for them (mend.py), as well as possible each time: climb.py FLYER|JSON PL MINUTES JOBS OUT [--pairs PERCENT] [--size 3] [--near 2] [--seed N]
Blocks too many for PL, over all segments, is what goes down; what is as good is taken too, so that it wanders. OUT.jsonl gets a line for each change with the whole layout, OUT.json the best."""
import sys, json, random, time, argparse, subprocess, contextlib, io, collections, itertools
from pathlib import Path
import mend; from mend import E, ROOT
p = argparse.ArgumentParser(); p.add_argument('flyer'); p.add_argument('pl', type=int); p.add_argument('minutes', type=float); p.add_argument('jobs', type=int); p.add_argument('out'); p.add_argument('--pairs', type=int, default=0); p.add_argument('--size', type=int, default=3); p.add_argument('--near', type=int, default=2); p.add_argument('--seed', type=int, default=0); p.add_argument('--time', type=float, default=40); p.add_argument('--words', type=int, default=0, help='percent of the steps in which one of the segments gets other times to move')
A = p.parse_args(); rng = random.Random(A.seed); end = time.time() + 60 * A.minutes
if A.flyer.endswith('.json'): d = json.loads(Path(A.flyer).read_text()); w = dict(c=d['c'], slime=d['slime'], segments=d['segments']); state = dict(cells=d['cells'], pistons=[(q, tuple(at)) for q, at in d['pistons']])
else: d = json.loads(subprocess.run([str(ROOT / 'target/release/graph-construct.exe'), 'world', A.flyer], capture_output=True, text=True, check=True).stdout); w = dict(c=d['c'], slime=d['slime'], segments=d['segments']); state = dict(cells=d['cells'], pistons=list(zip(d['pistons'], d['at'])))
n = len(w['segments']); turns = [E.Turn(E.World(w).segments, list(range(n)), (1, 0, 0, 1), 0, 0, 0)]; loads, best, count, tried = {}, None, collections.Counter(), {}
worlds = {}  # with all kinds of pistons for all segments, made once: what is worked out about them stays known
def world(pairs):
    global worlds
    if pairs not in worlds: W = E.World(w); worlds[pairs] = W, dict(w, **E.any_graph(W, range(n), mend.close(dict(w, cells=state['cells']), 1), range(n) if pairs else (), hold=0 if pairs else 1))
    return worlds[pairs]
while time.time() < end:
    near = mend.close(dict(w, cells=state['cells']), 1); heavy = [s for s in range(n) if loads.get(s, 99) > A.pl]
    free = {rng.choice(heavy)}; size = rng.randint(1, A.size); pairs = rng.random() * 100 < A.pairs
    if pairs: size = min(size, 2)
    while len(free) < size and (more := set().union(*(near[s] for s in free)) - free): free.add(rng.choice(sorted(more)))
    words = None
    if not pairs and rng.random() * 100 < A.words:
        s = rng.choice(sorted(free)); c = w['c']; by = rng.choice([1, -1, 2, -2, 2, -2]); old = w['segments'][s]
        if rng.random() < .5: new_word = sorted((t + by) % c for t in old)
        else: new_word = sorted([t for t in old if t != (x := rng.choice(old))] + [(x + by) % c])
        if len(set(new_word)) == len(old) and all((t + 1) % c not in new_word for t in new_word) and new_word != sorted(old):
            words = dict(w, segments=[new_word if i == s else old_ for i, old_ in enumerate(w['segments'])])
    if words: W = E.World(words); now = dict(words, **E.any_graph(W, sorted(free)))
    else: W, now = world(pairs)
    turns = [E.Turn(W.segments, list(range(n)), (1, 0, 0, 1), 0, 0, 0)]
    a = argparse.Namespace(near=A.near, shift=99, pl=A.pl, time=A.time, jobs=A.jobs, slick=False, relays=False, quiet=False, no_hint=False, set='', verbose=False, hard=False, fewest=False, pin=None, off=(), lazy=True, pairs=pairs or any(q['roles'][0].get('leaves') for q, _ in state['pistons']))
    with contextlib.redirect_stdout(io.StringIO()): found, total, new = E.solve(a, rng, now, W, turns, list(range(n)), {s: turns[0] for s in range(n)}, state, sorted(free))
    kind = 'words' if words else 'pairs' if pairs else 'any'; count[kind] += 1
    if total is None: count[kind, 'nothing'] += 1; continue
    if best is not None and total > best: continue
    if words: w = words; worlds = {}; count['new words'] += 1
    if best is None or total < best:
        has = sum(bool(q['roles'][0].get('leaves')) for q, _ in found['pistons']); print(time.strftime('%H:%M:%S'), kind, sorted(free), 'too many:', total, 'pistons of pairs', has, 'loads', sorted(new.values(), reverse=True)[:8], flush=True); count[kind, 'better'] += 1
        Path(A.out + '.json').write_text(json.dumps(dict(w, pl=max(new.values()), **{k: found[k] for k in ('cells', 'pistons')})))
        with open(A.out + '.jsonl', 'a') as f: f.write(json.dumps(dict(w, total=total, goal=A.pl, **{k: found[k] for k in ('cells', 'pistons')})) + '\n')
    state, best, loads = found, total, new
    if total == 0: print('DONE'); break
print(dict(count), 'at the end', best)
