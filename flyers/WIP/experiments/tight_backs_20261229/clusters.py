"""Do clusters of tight segments that depend on each other tell more than the estimate about how light a graph gets? clusters.py ASKED.jsonl
Tight: the estimate says it has at most SPARE blocks left at the push limit of the graph. All numbers are compared within one log and speed (and graphs of one shape count once); errors are for logs that were left out."""
import collections, json, os, sys; import networkx as nx, numpy as np
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../../../tools')); import next_step
def features(L, A, strain):
    """A: [victim, kind, source, moves]."""
    n, L = len(L), np.array(L, float); top = np.ceil(next_step.level(L) - 1e-9); out = {}; pairs = {tuple(sorted((v, s))) for v, _, s, _ in A if v != s}
    near = collections.Counter(x for p in pairs for x in p); seg = np.zeros(n)
    for (v, _, s, _), q in zip(A, strain): seg[v] += q; seg[s] += q
    # What we have already.
    out['level'] = next_step.level(L); out['pair'] = max(L[v] + L[s] for v, _, s, _ in A) / 2; out['strain'] = (seg ** 2).sum() ** .25
    for b in (1.6, 3): out[f'sum{b}'] = np.log((b ** L).sum()) / np.log(b)
    out['size'] = np.log(n); out['arrows'] = len(A) / n
    # New: threshold.
    for spare in (0, 1, 2):
        T = {i for i in range(n) if L[i] > top - spare - 1 + 1e-9}; U = nx.Graph(); U.add_nodes_from(T); U.add_edges_from(p for p in pairs if set(p) <= T); D = nx.DiGraph(); D.add_nodes_from(T); D.add_edges_from((s, v) for v, _, s, _ in A if v in T and s in T)
        big = max(nx.connected_components(U), key=len) if T else (); loop = max(map(len, nx.strongly_connected_components(D)), default=0); out[f'count{spare}'] = len(T); out[f'cluster{spare}'] = len(big); out[f'inside{spare}'] = U.number_of_edges(); out[f'rings{spare}'] = U.number_of_edges() - len(T) + nx.number_connected_components(U); out[f'loop{spare}'] = loop if loop > 1 else 0
    # New: no threshold, a block more counts b times as much; how strongly heavy partners hang together.
    for b in (1.6, 3):
        M = np.zeros((n, n))
        for i, j in pairs: M[i, j] = M[j, i] = b ** ((L[i] + L[j]) / 2)
        out[f'knot{b}'] = np.log(max(np.linalg.eigvalsh(M)[-1], 1e-9)) / np.log(b); out[f'links{b}'] = np.log(M.sum()) / np.log(b)
    out['three'] = sum(k >= 3 for k in near.values()); out['four'] = sum(k >= 4 for k in near.values())
    out['tight_partners'] = np.log(sum(1.6 ** L[i] * near[i] for i in range(n))) / np.log(1.6)
    return out
OLD = ['level', 'pair', 'strain', 'sum1.6', 'sum3', 'size', 'arrows']
def centred(M, groups):
    M = M.copy()
    for g in np.unique(groups): M[groups == g] -= M[groups == g].mean(0)
    return M
def error(X, y, folds):
    miss = np.zeros(len(y))
    for f in np.unique(folds):
        a = folds != f; c = np.linalg.solve(X[a].T @ X[a] + 1e-6 * a.sum() * np.eye(X.shape[1]), X[a].T @ y[a]); miss[~a] = X[~a] @ c - y[~a]
    return miss
if __name__ == '__main__':
    seen, R = set(), []
    for r in map(json.loads, open(sys.argv[1])):
        k = (r['speed'], r['source'], r['shape'])
        if k in seen: continue
        seen.add(k); R.append(dict(features(r['loads'], r['arrows'], r['strain']), y=np.median([l for _, l in r['built']]), speed=r['speed'], source=r['source'], same=r['same']))
    many = collections.Counter((r['speed'], r['source']) for r in R); R = [r for r in R if many[r['speed'], r['source']] >= 30 and r['same']]; new = [k for k in R[0] if k not in OLD and k not in ('y', 'speed', 'source', 'same')]
    for speed in (2.5, 3.0, 3.33, 3.57, 'all'):
        q = [r for r in R if speed in ('all', r['speed'])]
        if len({r['source'] for r in q}) < 3: continue
        g = np.array([f"{r['speed']}{r['source']}" for r in q]); fold = np.array([r['source'] for r in q]); y = centred(np.array([[r['y']] for r in q]), g)[:, 0]; X = lambda names: (lambda M: M / (M.std(0) + 1e-9))(centred(np.array([[r[k] for k in names] for r in q], float), g))
        # The odd builds that went quite wrong would decide everything otherwise.
        y = np.clip(y, *np.quantile(y, (.01, .99))); base = error(X(OLD), y, fold); rms = lambda m: np.sqrt((m ** 2).mean()); print(f'\n{speed} bps: {len(q)} graphs, {len(set(fold))} logs; spread {rms(y):.3f}, left over with what we have {rms(base):.3f} (with the sum alone {rms(error(X(["sum3", "strain"]), y, fold)):.3f})')
        rows = []
        for k in new:
            z = error(X(OLD), X([k])[:, 0], fold); m = error(X(OLD + [k]), y, fold); logs = np.array([rms(base[fold == f]) - rms(m[fold == f]) for f in np.unique(fold)])
            rows.append((rms(m), k, np.corrcoef(X([k])[:, 0], y)[0, 1], np.corrcoef(base, z)[0, 1], (logs > 0).sum(), len(logs)))
        for e, k, c, p, a, b in sorted(rows)[:8]: print(f'   + {k:15} left over {e:.3f}  better in {a} of {b} logs   correlation with the level {c:+.2f}, beyond what we have {p:+.2f}')
        print(f'   + all of them     left over {rms(error(X(OLD + new), y, fold)):.3f}')
