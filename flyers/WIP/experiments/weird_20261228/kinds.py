"""The best new designs of every kind of back (classes.py), not only of the cheapest: kinds.py EXE OUT MINUTES JOBS --speed M/C [--think 120] [--per 6] [--most 40] [--long 8,10,12] [--roots 1]
Draws designs (graphs.Space.design) for THINK seconds, keeps the PER with the least burden of each kind, of the MOST cheapest kinds, and builds them as helix.py does."""
import collections, random, time, helix, classes; from helix import graphs
from concurrent.futures import ThreadPoolExecutor
if __name__ == '__main__':
    arg, add = helix.options(__doc__); add('--think', type=float, default=120); add('--per', type=int, default=6); add('--most', type=int, default=40); add('--long', type=helix.many, default=[8, 10, 12]); add('--roots', type=int, default=1)
    a = arg.parse_args(); a.exe = helix.os.path.abspath(a.exe); S = graphs.Space(a.exe, *map(int, a.speed.split('/'))); rng = random.Random(a.seed); end = time.time() + a.think; found = collections.defaultdict(dict)
    norm = lambda w: min(w[i:] + w[:i] for i in range(0, len(w), 2))[::2]
    while time.time() < end:
        d = S.design(rng.choice(a.long), rng)
        if not d: continue
        g = S.graph(d[0]); way = classes.way(*g)
        if way[0] == a.roots and graphs.whole(g): found[way + (norm(g[0][0]),)][graphs.text(g)] = d[1], g
    burden = lambda g: (graphs.estimate(a.exe, g) or {}).get('burden', 99); kinds = {}
    with ThreadPoolExecutor(a.jobs) as pool:
        for k, all_ in sorted(found.items(), key=lambda x: min(c for c, _ in x[1].values()))[:3 * a.most]:
            some = sorted(all_.values(), key=lambda x: x[0])[:4 * a.per]; kinds[k] = sorted(zip(pool.map(lambda x: burden(x[1]), some), range(len(some)), [g for _, g in some]))[:a.per]
    kinds = sorted(kinds.items(), key=lambda x: x[1][0][0])[:a.most]; print(len(found), 'kinds;', *[f'{k}: {b[0][0]:.1f}' for k, b in kinds[:20]], sep='\n  ', flush=True)
    helix.run(a, 'kinds', [(str(k), g) for k, b in kinds for _, _, g in b])
