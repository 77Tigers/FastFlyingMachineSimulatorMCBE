"""Learns from built graphs what each kind of move and partner costs: learn.py EXE OUT.json WILD LOG.jsonl..   Fits the real weight of the graphs of the logs (all built with the same steps) with a cost per kind of move, per kind of
partner, per plane of reach and per piston at the busiest moment. paper.py find uses that with LEARNED=OUT.json. WILD: how much the choice may stray, in hundredths of a block per move."""
import sys, json, os, random, collections
import numpy as np
from concurrent.futures import ThreadPoolExecutor
import paper as P
P.exe = os.path.abspath(sys.argv[1]); out, wild = sys.argv[2], int(sys.argv[3]); rows = [json.loads(l) for f in sys.argv[4:] for l in open(f)]; rows = [r for r in rows if r['loads']]; cache = out + '.features'; known = json.load(open(cache)) if os.path.exists(cache) else {}
def moves(words, arrows):
    """Which move each arrow makes is not in the logs, only how many: every one that it can make counts for its share."""
    f = collections.Counter()
    for v, k, s, c in arrows:
        can = sorted({t for t, kind, *_ in P.options(words[v], words[s]) if kind == k}); f[P.key(words[v], words[s]) + ' ' + k] += 1
        for t in can: f[P.key(words[v], words[s], k, t)] += c / len(can)
    return f
def one(r):
    a = [tuple(x) for x in r['arrows']]; name = json.dumps([r['words'], a])
    if name not in known:
        seg = r.get('paper') or (P.solve(r['words'], a, 4, 1) or [None])[0]
        known[name] = seg and dict(moves(r['words'], a), reach=sum(b for b, _ in seg), pistons=sum(p for _, p in seg))
    return (r, known[name]) if known[name] else None
with ThreadPoolExecutor(12) as pool: got = [g for g in pool.map(one, rows) if g]
json.dump(known, open(cache, 'w')); names = sorted({k for _, f in got for k in f}); index = {k: i for i, k in enumerate(names)}; X = np.zeros((len(got), len(names) + 1)); y = np.array([sum(r['loads']) for r, _ in got], float); size = np.array([len(r['words']) for r, _ in got], float)
for i, (_, f) in enumerate(got):
    for k, v in f.items(): X[i, index[k]] = v
X[:, -1] = size; X /= size[:, None]; y /= size; prior = np.zeros(X.shape[1])
prior[index['reach']], prior[index['pistons']], prior[-1] = 1, 1, 8
def fit(X, y, w=2.0): return prior + np.linalg.solve(X.T @ X + w * np.eye(X.shape[1]) * len(y) / 1000, X.T @ (y - X @ prior))
order = list(range(len(y))); random.Random(1).shuffle(order); guess = np.zeros(len(y))
for k in range(5): test = order[k::5]; train = [i for i in order if i not in set(test)]; guess[test] = X[test] @ fit(X[train], y[train])
b = fit(X, y); print(len(y), 'graphs,', len(names), 'kinds; guess of graphs that it did not see: correlation', np.corrcoef(guess, y)[0, 1].round(2), 'off by', (guess - y).std().round(2), 'of', y.std().round(2), '; reach', b[index['reach']].round(2), 'pistons', b[index['pistons']].round(2))
lone = [b[i] for k, i in index.items() if ' ' in k]; json.dump(dict(cost={k: int(round(100 * b[i])) for k, i in index.items()}, new=int(100 * np.median(lone)), wild=wild), open(out, 'w'))
show = sorted((b[i], k) for k, i in index.items() if k.count(' ') == 2); name = lambda k: f"{P.NAMES[k.split()[0]]} {k.split()[2]}ed by {P.NAMES[k.split()[1]]}"
print('cheap partners:', ', '.join(f'{name(k)} {c:+.1f}' for c, k in show[:7])); print('dear partners:', ', '.join(f'{name(k)} {c:+.1f}' for c, k in show[-5:]))
