"""What is `lean`? Every piston stands between a segment behind (the pusher, or what is pulled) and one ahead. With the piston as fixed point lean has two parts: how far in front of the middle of the one behind it stands, and how far
behind the middle of the one ahead. So a segment that is worked on at its back and works at its front goes straight through, and one that has both at the same end is folded.
    folded.py EXE BLOCKS.jsonl"""
import os, sys
import numpy as np
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import topology as t
from checks import end, lean
from ideal import measures, of

exe = os.path.abspath(sys.argv[1]); rows = [r for log in sys.argv[2:] for r in t.graphs.rows_of(log)]; ideals = {g: of(exe, g) for g in {r['text'] for r in rows}}


def parts(r):
    f = t.Flyer(r); kind = {(v, s): k for v, k, s in f_arrows(r)}; both = {}
    for v, k, s in f_arrows(r): both.setdefault((v, s), set()).add(k)
    mid = f.middle[:, 2]; behind, ahead = [[] for _ in range(f.n)], [[] for _ in range(f.n)]  # pistons at the back and at the front of every segment
    a, b = [], []
    for v, s, y, z, x in f.pistons:
        if len(both[v, s]) > 1: continue  # both ways: which one this is was not saved
        back, front = (s, v) if kind[v, s] == 'push' else (v, s)
        a.append(x - mid[back]); b.append(mid[front] - x); ahead[back].append(x); behind[front].append(x)
    through = [np.mean(q) - np.mean(p) for p, q in zip(behind, ahead) if p and q]; w = [f.heavy[s] for s in range(f.n) if behind[s] and ahead[s]]
    m = measures(r, ideals[r['text']])
    needed = [np.array(sorted(f.needed[s])) for s in range(f.n) if f.needed[s]]
    return dict(lean=lean(r), at_front_of_back_one=np.mean(a), at_back_of_front_one=np.mean(b), straight_through=np.mean(through), straight_heavy=np.dot(w, through) / sum(w), folded_ones=np.mean([x < 1 for x in through]), long=np.mean([c[:, 2].max() - c[:, 2].min() for c in needed]), sideways=m['sideways'], more_glue=m['more_glue'], too_long=m['too_long'])
def f_arrows(r): return list(t.graphs.parse(r['text'])[1])


G = np.array([r['text'] for r in rows]); y = np.array([np.mean([end(e) for e in r['ends']]) for r in rows]); W = np.array([r['features']['weight'] for r in rows]); P = [parts(r) for r in rows]; names = list(P[0]); X = np.array([[p[k] for k in names] for p in P]); speed = [f"{r['moves']}/{r['cycle']}" for r in rows]
for m in sorted(set(speed)): print(m, ', '.join(f'{n} {v:.2f}' for n, v in zip(names, X[[s == m for s in speed]].mean(0))))
for g in set(G):
    for v in (X, y, W): v[G == g] -= v[G == g].mean(0)
col = lambda n: X[:, names.index(n)]
def fit(target, cols, first=None):
    A = np.column_stack(([first] if first is not None else []) + [col(c) for c in cols]); A = A / A.std(0); c = np.linalg.lstsq(A, target, rcond=None)[0]; e = target - A @ c; se = np.sqrt(e.var() * np.diag(np.linalg.inv(A.T @ A))); k = first is not None; said = np.zeros(len(target))
    for g in set(G): B = A[G != g]; said[G == g] = A[G == g] @ np.linalg.solve(B.T @ B + 20 * np.eye(B.shape[1]), B.T @ target[G != g])
    return ', '.join(f'{n} {v:+.1f}' for n, v in zip(cols, (c / se)[k:])) + f'   | on other graphs {np.corrcoef(said, target)[0, 1]:.3f}'
print('\nlean goes with:', ', '.join(f'{n} {np.corrcoef(col("lean"), col(n))[0, 1]:+.2f}' for n in names[1:]))
print('\nthe end, beside the weight:')
for c in (['lean'], ['at_front_of_back_one'], ['at_back_of_front_one'], ['at_front_of_back_one', 'at_back_of_front_one'], ['straight_through'], ['straight_heavy'], ['folded_ones'], ['lean', 'straight_through'], ['long'], ['straight_through', 'long'], ['straight_through', 'long', 'sideways']): print('  ', fit(y, c, W))
print('\nthe glue that is more than predicted:')
for c in (['sideways'], ['too_long'], ['sideways', 'too_long'], ['sideways', 'too_long', 'straight_through']): print('  ', fit(col('more_glue').copy(), c))
