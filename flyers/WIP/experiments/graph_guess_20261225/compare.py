"""How good is each guess on graphs that it did not see? compare.py [random|family|size]..   Linear prices (learn.py), boosted trees and the network."""
import sys, time, collections, json, os
import numpy as np
from data import load, OLD
from feats import NAMES, turned, OPT, slots, key, C, ways
import net
def canon(ws): return min(tuple(sorted(turned(w, k) for w in ws)) for k in range(0, C, 2))
def linear_f(r):
    f = collections.Counter()
    for v, k, s, c in r['arrows']:
        a, b = r['words'][v], r['words'][s]; can = sorted({t for t, q, *_ in OPT[a, b] if q == k}); K = key(a, b) * 2 + (k == 'pull'); f['p', K] += 1
        for t in can: f['m', K, slots(a)[t]] += c / len(can)
    f['reach'] = sum(b for b, _ in r['paper']); f['pistons'] = sum(p for _, p in r['paper']); return f
def linear(train, test):
    F = [linear_f(r) for r in train + test]; names = {k: i for i, k in enumerate(sorted({k for f in F[:len(train)] for k in f}, key=str))}; X = np.zeros((len(F), len(names) + 1))
    for i, f in enumerate(F):
        for k, v in f.items():
            if k in names: X[i, names[k]] = v
    size = np.array([len(r['words']) for r in train + test], float); X[:, -1] = size; X /= size[:, None]; y = np.array([np.mean(r['loads']) for r in train]); prior = np.zeros(X.shape[1]); prior[names['reach']], prior[names['pistons']], prior[-1] = 1, 1, 8; A = X[:len(train)]
    b = prior + np.linalg.solve(A.T @ A + 2 * np.eye(A.shape[1]) * len(y) / 1000, A.T @ (y - A @ prior)); return X[len(train):] @ b
def table(r):
    """One row per segment for the trees: itself, what comes in and goes out added up, the same of its neighbours, the graph."""
    X, src, dst, E = r['full']; n = len(X); m = E.shape[1]; i, o = np.zeros((n, m)), np.zeros((n, m)); np.add.at(i, dst, E); np.add.at(o, src, E); own = np.concatenate([X, i, o], 1); a, b = np.zeros_like(own), np.zeros_like(own); np.add.at(a, dst, own[src]); np.add.at(b, src, own[dst]); return np.concatenate([own, a[:, :17], b[:, :17], np.repeat(own.mean(0)[None], n, 0)], 1)
def trees(train, test):
    import lightgbm as lgb
    P = net.Pack([r['f'] for r in train + test]); X, E = P.X.cpu().numpy(), P.E.cpu().numpy()
    for i, r in enumerate(train + test): r['full'] = X[i, :P.n[i]], r['f'][1], r['f'][2], E[i, :P.m[i]]
    X, Z = np.concatenate([table(r) for r in train]), np.concatenate([table(r) for r in test]); y = np.concatenate([r['loads'] for r in train]); m = lgb.train(dict(objective='l2', learning_rate=.05, num_leaves=31, min_data_in_leaf=30, feature_fraction=.3, bagging_fraction=.8, bagging_freq=1, num_threads=2, verbose=-1), lgb.Dataset(X, y), 500); return np.split(m.predict(Z), np.cumsum([len(r['words']) for r in test])[:-1])
def over(l): return np.maximum(0, np.asarray(l) - 14).mean(-1)
def score(name, g, test):
    y = np.array([np.mean(r['loads']) for r in test]); k = max(5, len(y) // 20); top = np.argsort(y)[:k]; mine = np.argsort(g)[:k]; low = y < np.quantile(y, .2)
    print(f'  {name:16} correlation {np.corrcoef(g, y)[0, 1]:.3f}  off by {np.std(g - y):.2f}  best 5% found {len(set(top) & set(mine)) / k:.2f}  weight of its best 5% {y[mine].mean():.2f} (true best {y[top].mean():.2f}, all {y.mean():.2f})  among the lightest fifth {np.corrcoef(g[low], y[low])[0, 1]:.2f}', flush=True); return dict(name=name, corr=np.corrcoef(g, y)[0, 1])
if __name__ == '__main__':
    R, _ = load([OLD]); R = [r for r in R if r['paper']]; fam = [canon(r['words']) for r in R]; rng = np.random.default_rng(1)
    for how in [a for a in sys.argv[1:] if a in ('random', 'family', 'size')] or ['random', 'family', 'size']:
        if how == 'random': test = set(rng.permutation(len(R))[:len(R) // 5])
        elif how == 'family': fs = sorted(set(fam)); rng.shuffle(fs); out = {tuple(f) for f in fs[:len(fs) // 5]}; test = {i for i, f in enumerate(fam) if f in out}
        else: test = {i for i, r in enumerate(R) if len(r['words']) >= 7}
        A, B = [r for i, r in enumerate(R) if i not in test], [r for i, r in enumerate(R) if i in test]; print(how, len(A), 'learned from,', len(B), 'to guess'); t = time.time()
        score('linear prices', linear(A, B), B); T = trees(A, B); score('trees', np.array([x.mean() for x in T]), B); t = time.time(); G = net.Guess().fit(A); N = [x.mean(0) for x in G.loads([r['f'] for r in B])]; g = np.array([x.mean() for x in N]); score('network', g, B); print('  ', round(time.time() - t), 's')
        score('both', (g + np.array([x.mean() for x in T])) / 2, B); y = np.concatenate([r['loads'] for r in B]); print('   per segment: trees', np.corrcoef(np.concatenate(T), y)[0, 1].round(3), 'network', np.corrcoef(np.concatenate(N), y)[0, 1].round(3))
