"""What makes flyers of the same graph different, not better? differ.py BLOCKS.jsonl (from fate_blocks.py)
Every function of topology.py and the features, inside of each graph: how it goes with the end, and which of them say the same thing. Then the independent directions in which flyers differ."""
import math, os, sys
import numpy as np
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import topology as t
from checks import lean, end
rows = t.graphs.rows_of(sys.argv[1]); G = np.array([r['text'] for r in rows]); y = np.array([np.mean([end(e) for e in r['ends']]) for r in rows])
names = [*rows[0]['features'], *(f.__name__ for f in t.TESTS), 'lean']
X = np.array([[*r['features'].values(), *(f(F) for f in t.TESTS), lean(r)] for r in rows for F in [t.Flyer(r)]])
for g in set(G):
    for v in (X, y): v[G == g] -= v[G == g].mean(0); v[G == g] /= np.maximum(v[G == g].std(0), 1e-9)
keep = X.std(0) > .5; X, names = X[:, keep], [n for n, k in zip(names, keep) if k]
C = np.corrcoef(X.T); r = X.T @ y / len(y)
print(f'{len(y)} flyers, {len(set(G))} graphs; by chance alone a function goes with the end by about +-{1 / math.sqrt(len(y)):.2f}')
for k in np.argsort(abs(r)):
    per = [np.corrcoef(X[G == g, k], y[G == g])[0, 1] for g in sorted(set(G))]; other = np.argsort(-abs(C[k]))[1]
    print(f'  {names[k]:20} with the end {r[k]:+.2f}, per graph from {min(per):+.2f} to {max(per):+.2f}; most like {names[other]} ({C[k, other]:+.2f})')
w, V = np.linalg.eigh(C); w, V = w[::-1], V[:, ::-1]; Z = X @ V; Z /= Z.std(0)
rng = np.random.default_rng(1); chance = np.mean([np.linalg.eigvalsh(np.corrcoef(np.column_stack([rng.permutation(c) for c in X.T]).T))[::-1] for _ in range(50)], 0)
print('directions in which flyers differ more than by chance:', sum(w > chance))
for k in range(sum(w > chance)):
    top = np.argsort(-abs(V[:, k]))[:6]; print(f'  {w[k] / len(w):4.0%} of the differences, with the end {Z[:, k] @ y / len(y):+.2f}:', ', '.join(f"{'+' if V[i, k] > 0 else '-'}{names[i]}" for i in top))
