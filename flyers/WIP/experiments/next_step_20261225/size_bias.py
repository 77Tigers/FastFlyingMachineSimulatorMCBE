"""Is the fraction of the level against large flyers? size_bias.py LOG..   For graphs with short and long builds: how often a long one is a PL below the short ones, against what is said, by size; and how well other fractions say it."""
import collections, math, os, sys
import numpy as np
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), *4 * ['..'], 'tools'))
import graphs, next_step as n
def share(l): p = max(l); return p - 1 + sum(x == p for x in l) / len(l)  # two copies are the same, but light segments make it better
def near(l): p = max(l); h = sum(x == p for x in l); return p - 1 + h / sum(x >= p - 1 for x in l)  # the share among those at the PL or one below
def softer(a): return lambda l: max(l) - (max(l) - n.level(l)) ** a  # n at the PL: 1 - 1 / n ** a. 1 is the level, 0 only the PL
WAYS = dict(level=n.level, only_PL=max, share_of_all=share, share_of_heavy=near, **{f'softer {a}': softer(a) for a in (.35, .5, .7, 1.4)})
B = collections.defaultdict(list)
for f in sys.argv[1:]:
    for r in graphs.rows_of(f):
        if r.get('loads') and r.get('steps') and r.get('text') and r.get('moves'): B[r['text']].append((r['steps'], r['loads'], r['moves']))
rows = []
for t, b in B.items():
    least = min(s for s, *_ in b); short = [x for x in b if x[0] < 3 * least]; long = [x for x in b if x[0] >= 3 * least]
    if not long: continue
    best = min(max(l) for _, l, _ in short)
    for s, l, m in long: rows.append((m, len(l), best, short, math.log(s / least), max(l) < best))
came = np.array([r[5] for r in rows], float); size = np.array([r[1] for r in rows]); speed = np.array([r[0] for r in rows]); print(len(rows), 'long builds')
def fit(x):  # logistic, by Newton
    x = np.c_[np.ones(len(x)), x]; w = np.zeros(x.shape[1])
    for _ in range(40): p = 1 / (1 + np.exp(-x @ w)); w += np.linalg.solve((x * (p * (1 - p))[:, None]).T @ x + 1e-3 * np.eye(len(w)), x.T @ (came - p) - 1e-3 * w)
    se = np.sqrt(np.diag(np.linalg.inv((x * (p * (1 - p))[:, None]).T @ x + 1e-3 * np.eye(len(w))))); return p, w, se
loss = lambda p: -np.mean(np.log2(np.clip(np.where(came == 1, p, 1 - p), 1e-6, 1)))
for name, way in WAYS.items():
    x = np.array([[np.mean([way(l) for _, l, _ in r[3]]) - r[2], r[4], *(r[0] == m for m in (3, 5))] for r in rows], float); a, *_ = fit(x); b, w, se = fit(np.c_[x, size / 10])
    print(f'{name:15} loss {loss(a):.3f}, with the size as well {loss(b):.3f}; 10 segments more: chance x{math.exp(w[-1]):.2f} (+- {se[-1]:.2f} in the log)')
