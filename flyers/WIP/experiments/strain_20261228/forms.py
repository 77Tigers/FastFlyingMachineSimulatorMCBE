"""Ways to put the loads of the estimate and the strain into one number: forms.py ASKED.jsonl. Per form: error over all sources (a constant each, slope from the other sources), at six speeds, and the correlation where graphs are single changes of one graph."""
import sys, collections, numpy as np
from fit import R, X, Y, G, test, next_step
def segs(r):
    n = len(r['loads']); s = np.zeros(n); [(s.__setitem__(v, s[v] + q), s.__setitem__(x, s[x] + q)) for (v, k, x, m), q in zip(r['arrows'], r['strain'])]; return np.array(r['loads'], float), s
P = [segs(r) for r in R]
def put(name, f):
    for x, (L, s), r in zip(X, P, R): x[name] = f(L, s, r)
pairs = lambda r: [(a[0], a[2]) for a in r['arrows']]
for c in (.3, .6, 1.): put(f'pair of L+{c}√s', lambda L, s, r: (lambda W: max(W[a] + W[b] for a, b in pairs(r)) / 2)(L + c * np.sqrt(s)))
for c in (.1, .2, .4): put(f'pair of L+{c}s', lambda L, s, r: (lambda W: max(W[a] + W[b] for a, b in pairs(r)) / 2)(L + c * s))
put('pair+arrow own', lambda L, s, r: max((L[a[0]] + L[a[2]]) / 2 + .5 * np.sqrt(q) for a, q in zip(r['arrows'], r['strain'])))
put('worst three', lambda L, s, r: np.sqrt(np.sort(s)[-3:].sum())); put('worst six', lambda L, s, r: np.sqrt(np.sort(s)[-6:].sum())); put('sum', lambda L, s, r: sum(r['strain'])); put('cut', lambda L, s, r: min(12, np.sqrt(sum(r['strain']))))
put('log', lambda L, s, r: np.log(1 + sum(r['strain']))); put('logworst', lambda L, s, r: np.log(1 + s.max()))
les = [i for i, g in enumerate(G) if 'lessons' in g[1]]; rest = [i for i, g in enumerate(G) if 'lessons' not in g[1]]; near = [g for g in sorted(set(G)) if 'swaps' in g[1] or 'near' in g[1]]
rms = lambda o: np.sqrt(np.mean([(m ** 2).mean() for m in o.values()]))
def slope(names, rows, groups):
    M = np.array([[X[i][k] for k in names] for i in rows]); y = Y[rows].copy(); g = np.array(groups)
    for z in set(groups): M[g == z] -= M[g == z].mean(0); y[g == z] -= y[g == z].mean()
    return np.linalg.lstsq(M, y, rcond=None)[0]
for s in [['level'], ['pair'], ['pair', 'total'], ['pair', 'segment'], ['pair', 'sum'], ['pair', 'cut'], ['pair', 'log'], ['pair', 'logworst'], ['pair', 'worst three'], ['pair', 'worst six'], ['pair', 'level', 'log']] + [[k] for k in X[0] if 'pair of' in k or 'own' in k] + [['pair of L+0.3√s', 'log']]:
    c = slope(s, rest, [G[i][1] for i in rest]); cor = [np.corrcoef(np.array([[X[i][k] for k in s] for i in range(len(R)) if G[i] == g]) @ c, Y[[i for i in range(len(R)) if G[i] == g]])[0, 1] for g in near]
    print(f"{'+'.join(s):28} sources {rms(test(s, rest, [G[i][1] for i in rest], True)):.3f}  six speeds {rms(test(s, les, [G[i][0] for i in les], False)):.3f}  same, own constant {rms(test(s, les, [G[i][0] for i in les], True)):.3f}  single changes", ' '.join(f'{x:.2f}' for x in cor), np.round(c, 2))
