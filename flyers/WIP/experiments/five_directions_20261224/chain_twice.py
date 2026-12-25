"""The lightest endless chain (tools/chain_floor.py) for any word, with pistons that may fire more than once per cycle.
chain_twice.py PL WORD [--lags 2,4 --steps=-2,-1 --turns same,quarter,half --shifts 0,1 --box SIDE LONG --time S --parallel N --most SHOTS --by push|pull|both]   WORD like 101010000 010100000: 1 for each tick at which it starts a move."""
import argparse, collections, itertools, math, os, sys, types
from concurrent.futures import ProcessPoolExecutor
import tiny
import chain_floor as F

def world(word, lag, most, pulls):
    c = len(word); n = c // math.gcd(c, lag); n *= math.ceil(8 / n)
    words = [sorted((t + lag * k) % c for t, on in enumerate(word) if on == '1') for k in range(n)]
    # only what moves segment 0 is asked for
    w = tiny.world(c, words, [k % 2 == 0 for k in range(n)], most, dict(push=(False,), pull=(True,), both=(False, True))[pulls], [0]); return w

if __name__ == '__main__':
    arg = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); add = arg.add_argument
    add('pl', type=int); add('word'); add('--lags', default='2,4,6'); add('--steps', default='-2,-1,0,1'); add('--turns', default='same,quarter,half'); add('--shifts', default='0,1'); add('--box', type=int, nargs=2, default=[4, 6])
    add('--time', type=float, default=30); add('--parallel', type=int, default=12); add('--most', type=int, default=3); add('--by', default='push', choices=['push', 'pull', 'both'])
    a = arg.parse_args(); a.relays, a.jobs = True, 1; jobs = []; shifts = list(map(int, a.shifts.split(',')))
    for lag in map(int, a.lags.split(',')):
        w = world(a.word, lag, a.most, a.by); b = types.SimpleNamespace(**vars(a)); b.lag = lag
        if len(w['segments']) % 2: w['segments'] *= 2; w['slime'] = [k % 2 == 0 for k in range(len(w['segments']))]; w = {**w, 'groups': [dict(victim=0, counts=[len(w['segments'][0])])]}
        jobs += [(b, w, turn, dy, dz, step, a.pl) for turn, dy, dz, step in itertools.product(a.turns.split(','), shifts, shifts, map(int, a.steps.split(','))) if not (turn in ('same', 'half') and dy < dz)]
    count = collections.Counter(); m = a.word.count('1'); print(f'{10 * m / len(a.word):.2f} bps, PL{a.pl}: {len(jobs)} ways', flush=True)
    with ProcessPoolExecutor(a.parallel) as pool:
        for j, (key, said, took, cells, pistons) in zip(jobs, pool.map(F.ask, jobs)):
            count[j[0].lag, said] += 1
            if said == 'yes': print('lag', j[0].lag, *key, f'{took:.0f} s', cells, [('pull' if d['sticky'] else 'push', [fire for fire, _ in d['roles'][0]['shots']], at) for d, at in pistons], flush=True)
    print(dict(count))
