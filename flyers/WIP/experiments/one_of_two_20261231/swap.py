"""A flyer in which two segments swap roles: whoever wins a race decides which of the twins A and B moves early. swap.py OUT.json CYCLE PL SECONDS JOBS BOX F=0+8 A=2+4 B=4+6 T=2+10 [--one-t] [--glue 1,2]
F and its twin (and T and its twin) do the same. The race is at tick 0, see `race` in fit.py: only the outcome in which the half z < 1 goes first is solved, the other one is its mirror image."""
import sys, json, itertools, collections, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import fit, exact_layout as E
def lives(c, words, twins, most, jobs, race=0):
    n, out = len(words), {}
    asks = [f"{half}:{kind}:0:{'+'.join(map(str, (v, *some)))}" for v in range(n) for some in itertools.combinations([s for s in range(n) if s != v], 2) for kind in ('pull', 'push') for half in 'LR']
    with ThreadPoolExecutor(jobs) as pool: found = list(pool.map(lambda m: fit.ask(c, words, list(range(n)), [m], most, 1, 300, race), asks))
    for one in itertools.chain(*found):
        if len({a for t, a, b in one.one[0] if t == race}) == 1: out.setdefault(one.key, one)
    out, start = list(out.values()), lambda x: next(a for t, a, b in x.one[0] if t == race)
    while True:  # only those of which the mirror image can be there
        there = {(x.who[0][1], x.who[0][2], start(x)) for x in out}; some = [x for x in out if (x.who[0][1], twins[x.who[0][2]], start(x)) in there]
        if len(some) == len(out): return out
        out = some
if __name__ == '__main__':
    out, c, pl, seconds, jobs = sys.argv[1], *map(int, sys.argv[2:6]); box = tuple(map(int, sys.argv[6].split(','))); on = {k: tuple(map(int, v.split('+'))) for k, v in (x.split('=') for x in sys.argv[7:] if '=' in x)}
    ticks = [on['F'], on['F'], on['A'], on['B'], *[on['T']] * (0 if 'T' not in on else 1 if '--one-t' in sys.argv else 2)]; twins = [1, 0, 3, 2, 5, 4] if len(ticks) == 6 else [1, 0, 3, 2, 4][:len(ticks)]
    words = [''.join('m' if t in w else '.' for t in range(c)) for w in ticks]; began = time.time(); some = lives(c, words, twins, 3, jobs)
    can = collections.Counter(m for x in some for m in x.made); print(f'{time.time() - began:.0f} s: {len(some)} lives', {(s, t): can[s, t] for s in range(len(ticks)) for t in sorted(ticks[s])}, flush=True)
    options = [g for g in itertools.product((True, False), repeat=len(ticks)) if g[0] and g[0] == g[1]]; pick = sys.argv[sys.argv.index('--glue') + 1].split(',') if '--glue' in sys.argv else range(len(options))
    if any(not can[s, t] for s in range(len(ticks)) for t in ticks[s]): raise SystemExit('some move cannot be made')
    for k in pick if seconds else ():
        d = fit.solve(c, [E.Track(c, w) for w in ticks], twins, options[int(k)], list(some), box, pl, seconds, jobs, race=0)
        if d: d['race'] = 0; Path(out).write_text(json.dumps(d)); print('glue', options[int(k)]); print(fit.fly(d, str(Path(out).with_suffix('.flyer')))); break
