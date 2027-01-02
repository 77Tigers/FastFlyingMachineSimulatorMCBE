"""Could a search learn from its own builds what the burden misses at its timing? own.py EXE LOG..   Within one timing: ridge on the features, added to the burden, trained on a part of its graphs and judged on the rest."""
import os, sys
import numpy as np, statistics as st
import learn, judge
D = learn.load(os.path.abspath(sys.argv[1]), sys.argv[2:]); keys = ['d_pow', 'd_red', 'torn']; there = D['load'] > -50; base = learn.value(learn.fit(D, keys), keys, D)
top = D['load'].max(1)[:, None]; w = 1.9 ** (D['load'] - top); w /= w.sum(1)[:, None]; F = {'size': np.log(there.sum(1))}
for k in D:
    if k[:2] == 'f_': F['heavy ' + k[2:]] = (w * D[k]).sum(1); F['all ' + k[2:]] = D[k].sum(1)
A = np.stack(list(F.values()), 1); rng = np.random.default_rng(0); rank = lambda a, b: st.correlation(judge.ranks(list(a)), judge.ranks(list(b)))
def ridge(X, y, a): m, s = X.mean(0), X.std(0) + 1e-6; Z = (X - m) / s; c = y.mean(); w = Z.T @ np.linalg.solve(Z @ Z.T + a * np.eye(len(Z)), y - c); return lambda Q: c + ((Q - m) / s) @ w
res = {}
for t in np.unique(D['name']):
    at = np.flatnonzero(D['name'] == t)
    for part in (.3, .8):
        for a in (30, 300, 3000):
            got = []
            for _ in range(20):
                p = rng.permutation(at); k = int(part * len(p)); tr, te = p[:k], p[k:]; off = D['y'] - base; f = ridge(A[tr], np.clip(off[tr] - np.median(off[tr]), -3, 3), a); got.append((rank(base[te], D['y'][te]), rank(base[te] + f(A[te]), D['y'][te])))
            res.setdefault((part, a), []).append((t, *np.mean(got, 0)))
for k, v in res.items(): print(k, f'burden {np.mean([x[1] for x in v]):+.3f}  learned {np.mean([x[2] for x in v]):+.3f} ', ' '.join(f'{x[0]} {x[2] - x[1]:+.2f}' for x in v))
