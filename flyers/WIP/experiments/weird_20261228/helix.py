"""Several strands side by side that lack each other's start times: helix.py EXE OUT MINUTES JOBS --speed 4/12 [--strands 2,3,4] [--long 5,6,7,8] [--far 5] [--steps 12000] [--again N]
A strand is a plain ladder: its root is only pulled, every other segment is pushed by the one behind it and pulled once by the one in front. All strands are the same, each `d` ticks later than the one before (and the last one is
in time with the first again). Every move of a root has a puller of its own: segment i <= FAR of any strand. All such graphs, those with the least burden first; every build goes into OUT/log.jsonl like one of breed.py. --again N: then the N lightest again and again with more steps."""
import argparse, itertools, json, os, random, sys, time; from concurrent.futures import ThreadPoolExecutor
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), *4 * ['..']); sys.path.append(os.path.join(ROOT, 'tools')); import graphs, next_step
def strands(space, k, d, long, far, distinct=True, more=None):
    """more: (strand, how many further, from segment, up to segment): those segments of every strand are also pulled by that one, for the move that it can."""
    n, c = space.m, space.cycle; later = lambda w, by: w[-(by % c):] + w[:-(by % c)] if by % c else w; first = '10' * n + '0' * (c - 2 * n)
    words = [space.number[later(first, b * d - 4 * i)] for b in range(k) for i in range(long)]; at = lambda b, i: b % k * long + i; ways = []
    for t in space.moves(words[0]): ways.append([(b, i) for b in range(k) for i in range(min(far + 1, long)) if (b, i) != (0, 0) and t in space.by['pull'][words[at(b, i)], words[0]]])
    for who in itertools.product(*ways):
        if distinct and len(set(who)) < n: continue
        made = {}
        for b in range(k):
            for t, (o, i) in zip(space.moves(words[0]), who): made[at(b, 0), (t + b * d) % c] = 'pull', at(b + o, i)
            for i in range(1, long):
                v = at(b, i); back = min(space.by['pull'][words[at(b, i + 1)], words[v]], default=None) if i + 1 < long else None
                for t in space.moves(words[v]): made[v, t] = ('pull', at(b, i + 1)) if t == back else ('push', at(b, i - 1))
                if more and more[2] <= i <= more[3] and i + more[1] < long:
                    q = at(b + more[0], i + more[1]); can = [t for t in space.by['pull'][words[q], words[v]] if t != back]
                    if can: made[v, can[0]] = 'pull', q
        yield who, (tuple(words), made)
def options(doc):
    """What every script needs that builds a whole family of graphs with `run`."""
    arg = argparse.ArgumentParser(description=doc, formatter_class=argparse.RawDescriptionHelpFormatter); add = arg.add_argument; add('exe'); add('out'); add('minutes', type=float); add('jobs', type=int); add('--speed', default='4/12'); add('--steps', type=int, default=12000); add('--again', type=int, default=0); add('--seed', type=int, default=1); return arg, add
many = lambda s: [int(x) for x in s.split(',')]
def main():
    arg, add = options(__doc__); add('--strands', type=many, default=[2, 3, 4]); add('--long', type=many, default=[5, 6, 7, 8]); add('--far', type=int, default=5); add('--more', action='store_true', help='also graphs where other segments are pulled twice')
    a = arg.parse_args(); a.exe = os.path.abspath(a.exe); m, c = map(int, a.speed.split('/')); space = graphs.Space(a.exe, m, c); all_ = []
    for k, long in itertools.product(a.strands, a.long):
        for d in range(0, c, 2):
            if k * d % c == 0 and (d or k == 1): all_ += [(f'{k} strands of {long}, {d} later, root pulled by ' + ' '.join(f'{b}.{i}' for b, i in who), space.graph(inner)) for who, inner in strands(space, k, d, long, a.far)]
            if a.more and k * d % c == 0 and d: all_ += [(f'{k} strands of {long}, {d} later, root pulled by ' + ' '.join(f'{b}.{i}' for b, i in who) + f', {lo} to {hi} by {b}+{e}', space.graph(inner)) for b in range(1, k) for e in (0, 1, 2) for lo in (1, 2, 3) for hi in range(lo, long) for who, inner in strands(space, k, d, long, a.far, more=(b, e, lo, hi)) if len({w for w in who}) == m]
    run(a, 'helix', all_)
def run(a, family, all_):
    """All these (name, graph), those with the least burden first, and --again: the lightest again and again."""
    m, c = map(int, a.speed.split('/')); os.makedirs(a.out + '/flyers', exist_ok=True); rng = random.Random(a.seed); began = time.time(); end = began + 60 * a.minutes; log = open(a.out + '/log.jsonl', 'a')
    seen = set(); all_ = [x for x in all_ if (key := graphs.text(x[1])) not in seen and not seen.add(key)]
    burden = lambda g: (graphs.estimate(a.exe, g) or {}).get('burden', 99)
    with ThreadPoolExecutor(a.jobs) as pool: order = sorted(zip(pool.map(lambda x: burden(x[1]), all_), range(len(all_))))
    print(len(all_), 'graphs, burden', round(order[0][0], 2), 'to', round(order[-1][0], 2), flush=True); best = {}
    def one(i, steps):
        if time.time() > end: return
        name, g = all_[i]; seed = rng.randrange(10 ** 6); path = f'{a.out}/flyers/{i}_{seed}'; t = time.time()
        try: loads = graphs.build(a.exe, g, steps, seed, path, builders=1, seconds=max(1, end - t))
        except Exception: return
        if not loads: return
        top = max(loads); level = next_step.level(loads); log.write(json.dumps(dict(name=family, moves=m, cycle=c, size=len(loads), seed=seed, steps=steps, loads=loads, seconds=round(time.time() - t, 2), graph=name, text=graphs.text(g), flyer=os.path.basename(path) + '.flyer')) + '\n'); log.flush()
        if level < best.get(i, 99): best[i] = level
        if level <= min(best.values()): print(f'{(time.time() - began) / 60:.1f} min PL{top} {level:.2f} {steps} steps, burden {dict((j, b) for b, j in order)[i]:.2f}: {name}: {" ".join(map(str, loads))} {os.path.basename(path)}', flush=True)
    with ThreadPoolExecutor(a.jobs) as pool:
        list(pool.map(lambda x: one(x[1], a.steps), order)); steps = a.steps
        while a.again and time.time() < end: steps *= 3; list(pool.map(lambda i: one(i, steps), [i for i in sorted(best, key=best.get)[:a.again] for _ in range(4)]))
    print(len(best), 'built; lightest:', *[f'{best[i]:.2f} {all_[i][0]}' for i in sorted(best, key=best.get)[:12]], sep='\n  ')
if __name__ == '__main__': main()
