"""When is it settled which way round loops go, and what does it say about the future at that moment? hub.py MACHINE.jsonl    (from machine.py: 8 futures of each flyer after rounds 1, 2, 3, 5)"""
import os, sys
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from folds import *
rows = t.graphs.rows_of(sys.argv[1]); text = next(r['text'] for r in rows if r['text']); L = tiles(text); E = edges(L); ends, blocks = collections.defaultdict(list), {}
for r in rows:
    if r['loads']: ends[r['at'], r['seed']].append(end(r['loads']))
    if r['blocks']: blocks[r['at'], r['seed']] = r['blocks']
X = {k: np.array(folds(b, L, E)) for k, b in blocks.items()}; seeds = sorted({s for _, s in X if all((a, s) in X for a in (1, 2, 3, 5))}); print(len(seeds), 'flyers; loops', L)
for a, b in ((1, 2), (2, 3), (3, 5)):
    U, V = (np.array([X[k, s] for s in seeds]) for k in (a, b)); print(f'round {a} to {b}: sides that stay as they are', ' '.join(f'{np.mean(U[:, k] == V[:, k]):.0%}' for k in range(len(E))))
for a in (1, 2, 3, 5):
    U = np.array([X[a, s] for s in seeds]); y = np.array([np.mean(ends[a, s]) for s in seeds]); print(f'round {a}: folded', ' '.join(f'{v:.0%}' for v in U.mean(0)), '| with the future', ' '.join(f'{np.corrcoef(U[:, k], y)[0, 1] if U[:, k].std() else 0:+.2f}' for k in range(len(E))), f'| number of folds {np.corrcoef(U.sum(1), y)[0, 1]:+.2f}  (luck {len(y) ** -.5:.2f})')
print('sides', [(L[i], L[j]) for i, j, _ in E])
