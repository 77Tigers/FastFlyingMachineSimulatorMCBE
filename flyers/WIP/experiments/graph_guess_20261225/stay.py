"""Do graphs that are light after 5,000 steps stay the lightest after 40,000? Within every size, from the logs."""
import collections, numpy as np, hunt
b = collections.defaultdict(dict)
for r in hunt.read(): b[hunt.name(r['words'], r['arrows'])].setdefault(r['steps'], []).extend(r['runs'])
P = [(len(q[5000][0]), np.mean([hunt.cost(l) for l in q[5000]]), np.mean([hunt.cost(l) for l in q[40000]]), np.mean(q[5000]), np.mean(q[40000])) for q in b.values() if 5000 in q and 40000 in q]; P = np.array(P); print(len(P), 'graphs built with both')
x, y = P[:, 3].copy(), P[:, 4].copy()
for n in sorted(set(P[:, 0])):
    i = P[:, 0] == n
    if i.sum() < 8: x[i] = y[i] = np.nan; continue
    k = max(2, i.sum() // 4); print(int(n), 'segments:', i.sum(), 'correlation of the averages', np.corrcoef(P[i, 3], P[i, 4])[0, 1].round(2), 'of what is above 14', np.corrcoef(np.log(P[i, 1]), np.log(P[i, 2]))[0, 1].round(2), '; the best quarter after 40,000 steps is in the best quarter after 5,000:', round(len(set(np.argsort(P[i, 1])[:k]) & set(np.argsort(P[i, 2])[:k])) / k, 2), '; lighter by', (P[i, 3] - P[i, 4]).mean().round(2)); x[i] -= x[i].mean(); y[i] -= y[i].mean()
g = ~np.isnan(x); print('all, size taken out:', np.corrcoef(x[g], y[g])[0, 1].round(2))
