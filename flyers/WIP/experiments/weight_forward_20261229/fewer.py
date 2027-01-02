"""Which terms of relearn.py are needed: fewer.py LESSON.. Error and correlation over four parts of the logs that were left out, with fewer terms."""
import collections, sys; import numpy as np; import relearn as L
from concurrent.futures import ThreadPoolExecutor
R = L.rows(sys.argv[1:]); many = collections.Counter(r[5] for r in R); R = [r for r in R if many[r[5]] >= 20]; groups = sorted({r[5] for r in R}); np.random.default_rng(1).shuffle(groups); half = [set(groups[i::4]) for i in range(4)]
P = [(L.pack([r for r in R if r[5] not in h]), L.pack([r for r in R if r[5] in h])) for h in half]
sets = {'as it is': [], 'base': [8, 9], 'pull2': [2, 8, 9], 'pull2 pull3': [2, 3, 8, 9], 'strain': [7, 8, 9], 'pull2 strain': [2, 7, 8, 9], 'pull2 pull3 strain': [2, 3, 7, 8, 9], '+ made2': [2, 3, 4, 7, 8, 9], '+ partners': [0, 1, 2, 3, 7, 8, 9], 'all': range(10)}
for name, keep in sets.items():
    e, c = [], []
    for A, B in P:
        p = L.fit(A, keep) if len(keep) else L.OLD; m = np.clip(L.miss(p, B), -3, 3); e.append((m ** 2).mean() ** .5); c.append(np.corrcoef(L.off(L.say(p, B), B[5]), L.off(B[4], B[5]))[0, 1])
    print(f'{name:20}', 'errors', np.round(e, 3), 'correlations', np.round(c, 3), np.round(p, 2) if len(keep) else '', flush=True)
