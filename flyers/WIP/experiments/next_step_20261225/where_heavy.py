"""Does it matter where the heavy segments are? where_heavy.py LOG..   For graphs with short and long builds: is a long one a PL below the short ones, and does the place of the heavy segments of the lightest short one say more than the chance of tools/next_step.py? Learned from one half of the graphs, tested on the other, for each half."""
import collections, math, os, random, sys
import numpy as np
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), *4 * ['..'], 'tools'))
import graphs, next_step as n
B = collections.defaultdict(lambda: collections.defaultdict(list))
for f in sys.argv[1:]:
    for r in graphs.rows_of(f):
        if r.get('loads') and r.get('steps') and r.get('text') and r.get('cycle'): B[r['moves']][r['text']].append((r['steps'], r['loads']))
def places(text, loads):
    words, arrows = graphs.parse(text); near = collections.defaultdict(set); pushed = {v for v, k, _ in arrows if k == 'push'}
    for v, _, s in arrows: near[v].add(s); near[s].add(v)
    pl = max(loads); heavy = {i for i, l in enumerate(loads) if l == pl}; groups, left = 0, set(heavy)
    while left:
        walk = [left.pop()]; groups += 1
        while walk:
            for b in near[walk.pop()] & left: left.discard(b); walk.append(b)
    roots = [i for i in range(len(words)) if i not in pushed] or [0]; far = {i: 0 for i in roots}; walk = list(roots)
    for a in walk:
        for b in near[a]:
            if b not in far: far[b] = far[a] + 1; walk.append(b)
    room = [sum(pl - 1 - loads[b] for b in near[h] - heavy) for h in heavy]
    return dict(groups=groups, heavy=len(heavy), share_in_groups=groups / len(heavy), from_root=np.mean([far.get(h, 9) for h in heavy]), root_heavy=float(any(r in heavy for r in roots)), least_room=min(room), partners=max(len(near[h]) for h in heavy), size=len(words))
rows = []
for m, b in B.items():
    names = sorted(b); random.Random(1).shuffle(names)
    for part in range(2):
        others = [[(s, n.level(l), len(l)) for s, l in b[g]] for g in names[1 - part::2]]; learned = n.Learned().from_builds(others); first = [x[0][1] - float(learned.lighter(x[0][0], x[0][2])) for x in others]
        for g in names[part::2]:
            least = min(s for s, _ in b[g]); short = [x for x in b[g] if x[0] < 3 * least]; q = n.Graph(learned, float(np.median(first)), .5, len(b[g][0][1])); [q.saw(n.level(l), s) for s, l in short]; best = min(max(l) for _, l in short); w = places(g, min((l for _, l in short), key=n.level))
            for s, l in b[g]:
                if s >= 3 * least: c = min(.999, max(.001, q.chance(s, best - 1))); rows.append((part, m, math.log(c / (1 - c)), w, max(l) < best))
came = np.array([r[4] for r in rows], float); half = np.array([r[0] for r in rows]); base = np.array([[r[2]] for r in rows]); keys = list(rows[0][3])
def test(x):
    x = np.c_[np.ones(len(x)), (x - x.mean(0)) / (x.std(0) + 1e-9)]; p = np.zeros(len(x)); ws = []
    for h in range(2):
        t = half != h; w = np.zeros(x.shape[1])
        for _ in range(40): q = 1 / (1 + np.exp(-x[t] @ w)); w += np.linalg.solve((x[t] * (q * (1 - q))[:, None]).T @ x[t] + np.eye(len(w)), x[t].T @ (came[t] - q) - w)
        p[~t] = 1 / (1 + np.exp(-x[~t] @ w)); ws.append(w[-1])
    return -np.log2(np.clip(np.where(came == 1, p, 1 - p), 1e-4, 1)), ws
b0, _ = test(base); print(len(rows), f'long builds; the chance alone {b0.mean():.4f}')
for k in keys:
    l, w = test(np.c_[base, [r[3][k] for r in rows]]); d = l - b0; print(f'  with {k:16} {l.mean():.4f} ({d.mean():+.4f} +- {d.std() / len(d) ** .5:.4f}), weight in both halves {w[0]:+.2f} {w[1]:+.2f}')
l, _ = test(np.c_[base, [[r[3][k] for k in keys] for r in rows]]); d = l - b0; print(f'  with all              {l.mean():.4f} ({d.mean():+.4f} +- {d.std() / len(d) ** .5:.4f})')
