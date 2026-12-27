"""What tells how heavy a graph will be: strain, partners, estimate, against short builds from scratch: predict.py MOVES/CYCLE LOG.."""
import collections, sys; import numpy as np
from thin import graphs, EXE, partners, roots; from evolve import then; from strain import strain, WISH
S = graphs.Space(EXE, *map(int, sys.argv[1].split('/'))); best = {}
for f in sys.argv[2:]:
    for r in graphs.rows_of(f):
        if r['loads'] and r['steps'] <= 10000: best.setdefault(r['text'], []).append(then(r['loads'])[0])
R = []
for T, y in best.items():
    g = graphs.parse(T); i = S.inner(g)
    if not i: continue
    w, m = i; n = len(w); p = partners(n, m); total, per, _ = strain(S, w, m, each=True); e = graphs.loads_of(EXE, g)
    R.append((min(y), total, per.max(), sum(max(0, len(x) - 2) for x in p), sum(max(0, len(x) - 3) for x in p), n, len(roots(n, m)), then(e)[0] if e else 0))
A = np.array(R); names = 'strain,worst strain,extra partners,above three,size,roots,estimate'.split(','); print(len(A), 'graphs; correlation with the level:', {k: round(float(np.corrcoef(A[:, 0], A[:, j + 1])[0, 1]), 2) for j, k in enumerate(names)})
def fit(cols):
    X = np.column_stack([np.ones(len(A))] + [np.sqrt(A[:, c]) if c in (1, 2) else A[:, c] for c in cols]); k = np.arange(len(A)) % 5; miss = np.zeros(len(A))
    for q in range(5): c = np.linalg.lstsq(X[k != q], A[k != q, 0], rcond=None)[0]; miss[k == q] = X[k == q] @ c - A[k == q, 0]
    return round(float(miss.std()), 2), np.round(np.linalg.lstsq(X, A[:, 0], rcond=None)[0], 2).tolist()
print('spread of the level', round(float(A[:, 0].std()), 2)); [print('left over with', [names[c - 1] for c in cols], *fit(cols)) for cols in ([7], [1], [2], [3], [1, 3], [2, 3, 4], [1, 2, 3, 4], [7, 1, 2, 3, 4], [7, 1, 2, 3, 4, 5, 6])]
