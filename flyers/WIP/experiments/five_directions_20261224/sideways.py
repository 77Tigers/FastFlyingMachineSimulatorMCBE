"""What makes a flyer heavier than on paper (paper.py)? sideways.py EXE LOG.jsonl..   Fits real - paper per segment to simple things that a graph has, over the graphs of these logs (all built with the same steps)."""
import sys, json, os, random
import numpy as np
from concurrent.futures import ThreadPoolExecutor
import paper as P
P.exe = os.path.abspath(sys.argv[1]); rows = [json.loads(l) for f in sys.argv[2:] for l in open(f)]; rows = [r for r in rows if r['loads']]; random.Random(1).shuffle(rows); rows = rows[:260]
def one(r):
    a = [tuple(x) for x in r['arrows']]; got = P.solve(r['words'], a, 4, 1); return (r, a, got) if got else None
with ThreadPoolExecutor(12) as pool: got = [g for g in pool.map(one, rows) if g]
X, y, names = [], [], ['one', 'arrows per segment', 'share of pulls', 'mmmwmw and mmwmmw share', 'reach', 'most pistons', 'different words around']
for r, a, (seg, _, _) in got:
    n = len(r['words']); kinds = [P.NAMES[w][0] for w in r['words']]; paper = sum(4 + b + P.POWER + p for b, p in seg) / n
    X.append([1, len(a) / n, sum(c for _, k, _, c in a if k == 'pull') / (4 * n), sum(k != 'A' for k in kinds) / n, sum(b for b, _ in seg) / n, max(p for _, p in seg), len({w for w in r['words']}) / n]); y.append(sum(r['loads']) / n - paper)
X, y = np.array(X), np.array(y); print(len(y), 'graphs; heavier than on paper by', y.mean().round(1), '+-', y.std().round(1))
for i, name in enumerate(names[1:], 1): print(f'  {name:28} correlation {np.corrcoef(X[:, i], y)[0, 1]:+.2f}')
w, *_ = np.linalg.lstsq(X, y, rcond=None); print('fit', dict(zip(names, w.round(2))), 'left over', (y - X @ w).std().round(2))
real = np.array([sum(r['loads']) / len(r['words']) for r, _, _ in got]); print('real weight against paper: correlation', np.corrcoef(real, real - y)[0, 1].round(2), 'against paper + fit', np.corrcoef(real, real - y + X @ w)[0, 1].round(2))
