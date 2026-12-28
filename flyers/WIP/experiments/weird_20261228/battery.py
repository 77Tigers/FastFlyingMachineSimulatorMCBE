"""A segment that moves nobody and only brings power: battery.py EXE OUT MINUTES JOBS --speed M/C [--steps 4000] [--light 1] FLYER.. (FLYERs before the options)
Without the need for power the four heavy segments of a one_half flyer would be 3 to 4 blocks lighter each (off.sh). So: one more segment beside them that light segments pull along, all its moves, and that gives nothing but redstone.
Every try: a flyer, a word, pullers with at least --light blocks of room below the push limit; the builder goes on from the blocks of the flyer. A control without the new segment gets the same steps."""
import argparse, collections, json, os, random, sys, time; from concurrent.futures import ThreadPoolExecutor
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), *4 * ['..']); sys.path.append(os.path.join(ROOT, 'tools')); import graphs, next_step
arg = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); add = arg.add_argument
add('exe'); add('out'); add('minutes', type=float); add('jobs', type=int); add('flyers', nargs='+'); add('--speed', required=True); add('--steps', type=int, default=4000); add('--light', type=int, default=1); add('--seed', type=int, default=1); a = arg.parse_args()
exe = os.path.abspath(a.exe); S = graphs.Space(exe, *map(int, a.speed.split('/'))); rng = random.Random(a.seed); os.makedirs(a.out + '/flyers', exist_ok=True); log = open(a.out + '/log.jsonl', 'a'); end = time.time() + 60 * a.minutes; starts = [(f, *graphs.look(exe, f)) for f in a.flyers]; best = collections.defaultdict(lambda: 99)
def one(n):
    if time.time() > end: return
    f, g, loads = starts[n % len(starts)]; kind = ('control', 'battery', 'battery', 'battery')[n // len(starts) % 4]; words, arrows = list(g[0]), dict(g[1]); r = random.Random(a.seed * 10 ** 6 + n); top = max(loads); best_ = None
    if kind == 'battery':
        for _ in range(60):
            w = r.randrange(len(S.words)); who = []
            for t in S.moves(w):
                can = [s for s in range(len(words)) if loads[s] <= top - a.light and s not in who and t in S.by['pull'][S.number[words[s]], w]]
                if not can: break
                who.append(r.choice(can))
            if len(who) < S.m: continue
            h = words + [S.words[w]], {**arrows, **{(len(words), 'pull', s): c for s, c in collections.Counter(who).items()}}; said = graphs.estimate(exe, h)
            if said and (best_ is None or said['burden'] < best_[0]): best_ = said['burden'], h
        if not best_: return
        g = best_[1]
    path = f'{a.out}/flyers/{n}'; t = time.time()
    try: got = graphs.build(exe, g, a.steps, r.randrange(10 ** 6), path, builders=1, old=f, seconds=max(1, end - t))
    except Exception as e: return print(type(e).__name__, flush=True)
    if not got: return
    level = next_step.level(got); log.write(json.dumps(dict(name=kind, moves=S.m, cycle=S.cycle, size=len(got), steps=a.steps, loads=got, seconds=round(time.time() - t, 2), start=f, graph=f'{kind} {n}', text=graphs.text(g), flyer=f'{n}.flyer')) + '\n'); log.flush()
    if level < best[kind]: best[kind] = level; print(f'{(end - time.time()) / 60:.1f} min left: {kind} {level:.3f}', *got, os.path.basename(f), n, flush=True)
print([round(next_step.level(l), 3) for _, _, l in starts], flush=True)
with ThreadPoolExecutor(a.jobs) as pool: list(pool.map(one, range(10 ** 5)))
