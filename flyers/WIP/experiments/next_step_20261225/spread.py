"""How much do builds of one graph differ? spread.py LOG..  For every graph with at least 6 builds: what does a kernel around the PLs of k other builds say about the next one? Prints the mean log loss in bits for kernels of different width (chances to be 0, 1, 2, .. PL away from a build that was seen, times `base` for every PL), for k = 1, 3 and 6,
and what the chance of a new best was against how often it came."""
import collections, json, sys
import numpy as np
G = collections.defaultdict(list)
for f in sys.argv[1:]:
    for r in map(json.loads, open(f)):
        if r.get('loads') and r.get('stage', 0) == 0 and max(r['loads']) < 99: G[f, r.get('graph') or r.get('name')].append(max(r['loads']))
G = {k: v for k, v in G.items() if len(v) >= 6}; print(len(G), 'graphs,', sum(map(len, G.values())), 'builds, spread (sd) of a graph', round(float(np.mean([np.std(v) for v in G.values()])), 2)); rng = np.random.default_rng(0)
def kernel(seen, base, x):
    d = np.abs(np.arange(-12, 13)); w = base ** d; w = w / w.sum(); return np.mean([w[12 + x - s] if abs(x - s) <= 12 else 0 for s in seen]) + 1e-6
for k in (1, 3, 6):
    out = {}
    for base in (.02, .05, .1, .2, .3, .45):
        loss, said, came = [], [], []
        for v in G.values():
            for _ in range(60):
                p = rng.permutation(len(v))[:k + 1]
                if len(p) <= k: continue
                seen, x = [v[i] for i in p[:k]], v[p[k]]; loss.append(-np.log2(kernel(seen, base, x))); said.append(sum(kernel(seen, base, y) for y in range(min(seen) - 8, min(seen)))); came.append(x < min(seen))
        out[base] = (round(float(np.mean(loss)), 2), f'new best: said {100 * np.mean(said):.0f} %, came {100 * np.mean(came):.0f} %')
    b = min(out, key=lambda b: out[b][0]); print(k, 'seen:', {x: o[0] for x, o in out.items()}, '| best', b, out[b][1])
