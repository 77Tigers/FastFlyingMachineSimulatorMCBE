"""9: the weight falls but the PL does not: is the price of a block to blame? Scrambled flyers of sched.py, one straight cooling, other prices.   price.py PLACEMENTS FLYERS HEATS(comma) NAME..
NAME = A-B[p]: a block on a segment costs A times as much as the one before at first, B times at last; p: the segments that were the heaviest lately seem heavier, as in the real builder (1.4-1.6pa is what that has), a: it looks mostly near heavy segments."""
import sys; import lab, sched; from sched import *
lab.EXE = lab.EXE.replace('gc-lab4.exe', 'gc-lab11.exe')
over = lambda loads, limit: sum(max(0, l - limit) for l in loads)
def table(steps, heats, names, graphs):
    v = {}
    for x in rows('price'):
        if x['key'][4] == steps and 'best' in x and x['key'][2] in names and x['key'][3] in heats: v.setdefault(tuple(x['key'][:2]), {})[tuple(x['key'][2:4])] = x['best']
    every = [(n, h) for h in heats for n in names]; v = {k: d for k, d in v.items() if len(d) == len(every)}; print(f'{len(v)} flyers; against the mean of all prices from the same flyer: PL, level, weight; per graph the level')
    # so many blocks are too many for the lowest PL that anything reached for this graph
    low = {g: min(max(b) for (q, _), d in v.items() if q == g for b in d.values()) for g in {k[0] for k in v}}; res = {}
    for e in every:
        d = {k: [f(x[e]) - np.mean([f(b) for b in x.values()]) for f in (max, level, weight, lambda b: over(b, low[k[0]]))] for k, x in v.items()}; a = np.array(list(d.values())); m, s = a.mean(0), a.std(0, ddof=1) / len(a) ** .5; res[e] = m
        print(f'{e[0]:10} heat {e[1]:>5}: PL {m[0]:+.2f} +- {s[0]:.2f}, level {m[1]:+.2f} +- {s[1]:.2f}, weight {m[2]:+.2f} +- {s[2]:.2f}, blocks above the best PL {m[3]:+.2f} +- {s[3]:.2f} |', *(f'{g} {np.mean([q[1] for k, q in d.items() if k[0] == g]):+.2f}' for g in graphs))
if __name__ == '__main__':
    steps, flyers, heats, names = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3].split(','), sys.argv[4:]
    run('price', [([g, s, n, h, steps], g, begin(g, s), ['--phases', f'{steps}:{h}:0', '--growth', n.rstrip('pa').replace('-', ','), '--seed', s] + (['--press'] if 'p' in n else []) + (['--aim'] if 'a' in n else [])) for s in range(1, flyers + 1) for n in names for h in heats for g in GRAPHS if os.path.exists(begin(g, s))], slim=lambda r: dict(begin=r['begin'], end=r['end'], best=r['best']))
    table(steps, heats, names, list(GRAPHS))
