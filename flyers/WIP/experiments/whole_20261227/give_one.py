"""Thin graphs in which every only pulled segment gives GIVE moves: give_one.py MOVES/CYCLE SIZE SECONDS SEED OUT_PREFIX GIVE"""
import collections, random, sys, time, thin; from thin import graphs, EXE, roots, partners
give = int(sys.argv[6]); usual = thin.cost
def cost(n, made): g = collections.Counter(s for _, s in made.values()); return usual(n, made) + 2 * sum(abs(g[v] - give) for v in roots(n, made)) + .3 * sum(max(0, x - 5) for x in g.values())
thin.cost = cost; S = graphs.Space(EXE, *map(int, sys.argv[1].split('/'))); rng = random.Random(int(sys.argv[4])); end = time.time() + float(sys.argv[3]); found = []
while time.time() < end:
    b = thin.search(S, int(sys.argv[2]), 6, rng)
    if b: g = collections.Counter(s for _, s in b[2].values()); found.append((b[0], [g[v] for v in roots(len(b[1]), b[2])], sorted((len(x) for x in partners(len(b[1]), b[2])), reverse=True), b))
found.sort(key=lambda x: x[0])
for k, (c, g, p, b) in enumerate(found[:4]): open(f'{sys.argv[5]}_{sys.argv[4]}_{k}.t', 'w').write(graphs.text(S.graph(b[1:]))); print(round(c, 2), 'roots give', g, 'partners', p, flush=True)
