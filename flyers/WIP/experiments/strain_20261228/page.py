"""The formula of the page with and without strain, on bank and random graphs, tested on cycles that it was not fitted on."""
import json, collections, numpy as np
R = [dict(json.loads(l), of=f) for f in ('bank', 'random', 'tonight') for l in open(f'out/page_{f}.jsonl')]
def look(r):
    A = [a.split() for a in r['graph'].split('\n') if a.startswith('arrow')]; seg = np.zeros(len(r['loads']))
    if any(int(x) >= len(seg) for a in A for x in (a[1], a[3])): return None
    for a, q in zip(A, r['strain']): seg[int(a[1])] += q; seg[int(a[3])] += q
    return max(r['loads'][int(a[1])] + r['loads'][int(a[3])] for a in A) / 2, np.sqrt(seg.max()), np.sqrt(sum(r['strain']))
L = [look(r) for r in R]; R = [r for r, l in zip(R, L) if l]; L = np.array([l for l in L if l]); y = np.array([r['pl'] for r in R], float); g = np.array([' in '.join(r['graph'].split('\n')[0].split()[2:4]) for r in R]); of = np.array([r['of'] for r in R])
print(len(R), collections.Counter(g))
for n, c in (('pair', [0]), ('pair+worst', [0, 1]), ('pair+total', [0, 2])):
    D = np.c_[L[:, c], np.ones(len(R))]; miss = np.zeros(len(R))
    for q in set(g): miss[g == q] = D[g == q] @ np.linalg.lstsq(D[g != q], y[g != q], rcond=None)[0] - y[g == q]
    print(f'{n:12}', 'all', round(np.sqrt((miss ** 2).mean()), 3), {str(k): float(round(np.sqrt((miss[of == k] ** 2).mean()), 3)) for k in set(of)}, 'by speed', {str(q): float(round(np.sqrt((miss[g == q] ** 2).mean()), 2)) for q in sorted(set(g)) if (g == q).sum() > 25}, np.linalg.lstsq(D, y, rcond=None)[0].round(2))
