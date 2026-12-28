"""Does strain predict what is built, at speeds that it was not fitted on? fit.py ASKED.jsonl"""
import collections, json, os, sys; import numpy as np
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../../../tools')); import next_step
R = [json.loads(l) for l in open(sys.argv[1])]
def look(r):
    A, s, n, L = r['arrows'], np.array(r['strain']), len(r['loads']), r['loads']; seg = np.zeros(n); near = collections.defaultdict(set)
    for (v, k, x, m), q in zip(A, s): seg[v] += q; seg[x] += q; near[v].add(x); near[x].add(v)
    pair = max(L[a[0]] + L[a[2]] for a in A) / 2; both = max(L[v] + np.sqrt(seg[v]) for v in range(n)); area = max(seg[v] + sum(seg[x] for x in near[v]) for v in range(n))
    return dict(level=next_step.level(L), pair=pair, total=np.sqrt(s.sum()), segment=np.sqrt(seg.max()), arrow=np.sqrt(s.max()), four=(seg ** 2).sum() ** .25, area=np.sqrt(area), each=np.sqrt(s.sum() / n), size=np.log(n), partners=max(map(len, near.values())))
X = [look(r) for r in R]; Y = np.array([min(l for _, l in r['built']) for r in R]); G = [(r['speed'], r['source']) for r in R]
def test(names, rows, groups, own):
    """Error on each group, fitted on the other groups. own: every group its own constant (builds with other steps), else one constant for all."""
    M = np.array([[X[i][k] for k in names] for i in rows]); y = Y[rows]; g = np.array(groups); out = {}
    for q in sorted(set(groups)):
        a, b = g != q, g == q
        if own: Mc = M.copy(); yc = y.copy(); [(Mc.__setitem__(g == z, M[g == z] - M[g == z].mean(0)), yc.__setitem__(g == z, y[g == z] - y[g == z].mean())) for z in set(groups)]; c = np.linalg.lstsq(Mc[a], yc[a], rcond=None)[0]; miss = Mc[b] @ c - yc[b]
        else: D = np.c_[M, np.ones(len(M))]; c = np.linalg.lstsq(D[a], y[a], rcond=None)[0]; miss = D[b] @ c - y[b]
        out[q] = miss
    return out
sets = [['level'], ['pair'], ['level', 'pair'], ['total'], ['segment']] + [['pair', k] for k in ('total', 'segment', 'arrow', 'four', 'area', 'each', 'size', 'partners')] + [['level', 'segment'], ['pair', 'segment', 'arrow'], ['pair', 'area', 'arrow'], ['pair', 'four', 'size']]
if __name__ == '__main__':
    lesson = [i for i, g in enumerate(G) if 'lessons' in g[1]]; print(len(lesson), 'graphs at six speeds, one constant, error at the speed that was left out')
    for s in sets:
        o = test(s, lesson, [G[i][0] for i in lesson], False); print(f"{'+'.join(s):22}", ' '.join(f'{q}: {np.sqrt((m ** 2).mean()):.2f}' for q, m in o.items()), ' all', round(float(np.sqrt(np.mean([(m ** 2).mean() for m in o.values()]))), 3))
    rest = [i for i, g in enumerate(G) if 'lessons' not in g[1]]; groups = [G[i][1][:46] for i in rest]; print(len(rest), 'other graphs,', len(set(groups)), 'sources, a constant each, left out in turn')
    for s in sets:
        o = test(s, rest, groups, True); print(f"{'+'.join(s):22}", 'all', round(float(np.sqrt(np.mean([(m ** 2).mean() for m in o.values()]))), 3))
