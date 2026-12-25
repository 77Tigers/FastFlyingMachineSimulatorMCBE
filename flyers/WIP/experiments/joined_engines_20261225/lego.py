"""Engines as pieces (the user's idea): a piece has a gap, a segment that lacks N moves, and a plug, a segment that can move something N times. lego.py EXE OUT MINUTES [--more] FLYER..
Families: `ring of K`: K copies of one engine in a circle, each fills the gap of the next one, T ticks later (3 copies: 0, 4 or 8). The gap is any arrow, all its moves or one of them; the plug is any segment that moves at the right ticks, so
also one with little to do. `gives`: two copies or two engines, only one has a gap, and the other fills it with a segment that has room, for nothing in return.
--more: pieces with two gaps and two plugs: of every ring in OUT/log.jsonl the 14 best single exchanges, two at a time."""
import itertools, os, sys
import grow, screen
more = '--more' in sys.argv; args = [a for a in sys.argv if a != '--more']; exe, out, minutes, flyers = os.path.abspath(args[1]), args[2], float(args[3]), args[4:]; E = {}; graphs = {}; rings = {}
for f in flyers:
    starts, jobs = grow.read(exe, f); E[os.path.basename(f)[:-6].replace('_segments', '')] = (starts, {(v, k, s): m for v, j in enumerate(jobs) for (k, s, _), m in j.items()})
def put(name, g):
    if screen.whole(g): graphs[name] = g
def fill(g, gap, plug, many):
    v, k, s = gap; g[v, k, s] -= many; g[v, k, plug] = g.get((v, k, plug), 0) + many
for a, (starts, arrows) in E.items():
    n = len(starts)
    for K, turn in ((2, 0), (3, 0), (3, 4), (3, 8)):
        for (v, k, s), m in arrows.items():
            for many, x in itertools.product(sorted({m, 1}, reverse=True), range(n)):
                if (starts[x] + turn - starts[v]) % 12 != (8 if k == 'pull' else 4): continue
                g = {(w + n * c, kind, z + n * c): c2 for c in range(K) for (w, kind, z), c2 in arrows.items()}
                for c in range(K): fill(g, (v + n * c, k, s + n * c), x + n * ((c + 1) % K), many)
                rings[f'{a} ring of {K}, {turn} ticks: {x} for {s}{"<>"[k == "push"]}{v}, {many} of {m}'] = (a, K, turn, (v, k, s), x, many)
                put(f'{a} ring of {K}, {turn} ticks: {x} for {s}{"<>"[k == "push"]}{v}, {many} of {m}', ([(t + turn * c) % 12 for c in range(K) for t in starts], {q: c for q, c in g.items() if c}, K))
for (a, (sa, ja)), (b, (sb, jb)) in itertools.product(E.items(), repeat=2):
    n = len(sa); gives = lambda x: sum(m for (_, _, s), m in jb.items() if s == x)
    for turn in (0, 4, 8):
        sc = [(s + turn) % 12 for s in sb]
        for (v, k, s), m in ja.items():
            for x in range(len(sb)):
                if (sc[x] - sa[v]) % 12 != (8 if k == 'pull' else 4) or gives(x) > 4: continue
                g = {**ja, **{(w + n, kind, z + n): c for (w, kind, z), c in jb.items()}}; fill(g, (v, k, s), x + n, m); put(f'{b} gives {a}: {x} for {s}{"<>"[k == "push"]}{v}, {turn} ticks', (sa + sc, {q: c for q, c in g.items() if c}, 2))
if more:
    import collections, json, statistics as st
    got = collections.defaultdict(list); [got[r['name']].append(screen.price(r['loads'], r['engines'])) for r in map(json.loads, open(os.path.join(out, 'log.jsonl'))) if r['loads'] and r['name'] in rings]
    families = collections.defaultdict(list); [families[name.split(':')[0]].append(name) for name in sorted(got, key=lambda g: st.mean(got[g]))]; graphs = {}
    for family, names in families.items():
        for one, two in itertools.combinations(names[:14], 2):
            (a, K, turn, *first), (*_, gap, plug, many) = rings[one], rings[two]; starts, arrows = E[a]; n = len(starts)
            if gap == first[0]: continue
            g = {(w + n * c, kind, z + n * c): m for c in range(K) for (w, kind, z), m in arrows.items()}
            for c in range(K):
                for (v, k, s), x, m in (first, (gap, plug, many)): fill(g, (v + n * c, k, s + n * c), x + n * ((c + 1) % K), m)
            put(f'{family} twice: {one.split(": ")[1]} and {two.split(": ")[1]}', ([(t + turn * c) % 12 for c in range(K) for t in starts], {q: c for q, c in g.items() if c}, K))
import collections; print(collections.Counter(g.split(':')[0] for g in graphs))
screen.run(exe, out, minutes, graphs)
