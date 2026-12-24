"""tiny.py for all sets of words: tiny_sweep.py PL SECONDS SEGMENTS MOVES TICKS [--odd] [--each SECONDS] [--out DIR]   Prints every set that flies, or for which the time was up."""
import argparse, collections, itertools, os, random, sys, time
from concurrent.futures import ProcessPoolExecutor, as_completed
import tiny
def words(moves, ticks, step):
    return [''.join('1' if t in p else '0' for t in range(ticks)) for p in itertools.combinations(range(0, ticks, step), moves) if all((b - a - 1) % ticks >= 1 for a, b in zip(p, p[1:] + p[:1]))]
def sets(moves, ticks, n, step):
    turn = lambda w, t: w[t:] + w[:t]; seen = {}
    for s in itertools.combinations_with_replacement(words(moves, ticks, step), n):
        # the clock can start anywhere: only the first of all turns
        seen[min(tuple(sorted(turn(w, t) for w in s)) for t in range(0, ticks, step))] = 1
    out = list(seen); c = ticks
    out = [s for s in out if tiny.possible(tiny.world(c, [[t for t, on in enumerate(w) if on == '1'] for w in s], [True] * n, 9))]
    random.Random(1).shuffle(out); return out
def one(j):
    s, colours, a = j; name = '_'.join(s) + ('_same' if len(set(colours)) == 1 else ''); 
    if time.time() > a.end: return name, 'not tried', 0, '', []
    return name, *tiny.ask(s, colours, a.pl, os.path.join(a.out, name + '.flyer') if a.out else None, a.each, 1, a.side, a.long)
if __name__ == '__main__':
    arg = argparse.ArgumentParser(description=__doc__); add = arg.add_argument
    add('pl', type=int); add('seconds', type=float); add('segments', type=int); add('moves', type=int); add('ticks', type=int); add('--odd', action='store_true'); add('--each', type=float, default=20); add('--out'); add('--side', type=int, default=3); add('--long', type=int, default=6); add('--parallel', type=int, default=8); add('--same', action='store_true')
    a = arg.parse_args(); a.end = time.time() + a.seconds
    if a.out: os.makedirs(a.out, exist_ok=True)
    all_ = sets(a.moves, a.ticks, a.segments, 1 if a.odd else 2); print(f'{a.moves} moves in {a.ticks} ticks, {10 * a.moves / a.ticks:.2f} bps, PL{a.pl}: {len(all_)} sets', flush=True)
    colours = [c for c in itertools.product((True, False), repeat=a.segments) if c[0] and (a.same or len(set(c)) == min(2, a.segments))]
    count = collections.Counter()
    with ProcessPoolExecutor(a.parallel) as pool:
        for f in as_completed([pool.submit(one, (s, c, a)) for s in all_ for c in colours]):
            name, said, took, flies, cells = f.result(); count[said] += 1
            if said == 'yes': print(name, f'{took:.0f} s', flies.replace('\n', ' | '), cells, flush=True)
    print(dict(count))
