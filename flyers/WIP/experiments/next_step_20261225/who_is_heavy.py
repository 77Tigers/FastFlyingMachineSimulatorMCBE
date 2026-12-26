"""Which segments make the difference at the end, and do they reach further back or sideways? who_is_heavy.py MACHINE.jsonl (one graph)"""
import collections, sys, os
import numpy as np
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), *4 * ['..'], 'tools'))
import graphs, topology
rows = [r for r in graphs.rows_of(sys.argv[1]) if r['loads']]; text = next(r['text'] for r in rows if r['text']); words = graphs.parse(text)[0]; n = len(words)
L = np.array([r['loads'] for r in rows]); key = [(r['seed'], r['at']) for r in rows]; low = L.max(1).min()
print('arrows', dict(graphs.parse(text)[1])); print(f'{len(L)} builds, lightest PL{low}; builds with segment at more than PL{low}:')
over = (L > low).mean(0)
for s in np.argsort(-over): print(f'  segment {s:2} {words[s]} too heavy in {over[s]:.0%}, middle {np.median(L[:, s]):.0f}, spread {L[:, s].std():.2f}')
print('how many are too heavy in a build that did not get there:', dict(sorted(collections.Counter((l > low).sum() for l in L if l.max() > low).items())))
# Is it settled early who gets heavy? Of the spread of every load, the part between flyers with other luck from round 3 (5) on.
for at in (1, 2, 3, 5):
    g = collections.defaultdict(list)
    for l, k in zip(L, key):
        if k[1] == at: g[k].append(l)
    inside = np.mean([np.var(x, 0, ddof=1) for x in g.values()], 0); means = np.array([np.mean(x, 0) for x in g.values()]); between = np.maximum(0, means.var(0, ddof=1) - inside / 8)
    print(f'round {at}: of who weighs what {between.sum() / (between.sum() + inside.sum()):.0%} is settled')
# What the segment looks like when it branches, against what it weighs at the end.
for at in (3, 5):
    X, Y, S = [], [], []
    for r in rows:
        if r['at'] != at or not r['blocks']: continue
        f = topology.Flyer(dict(r['blocks'], text=text)); end = np.mean([l for l, k in zip(L, key) if k == (r['seed'], at)], 0); h = f.middle
        for s in range(n):
            p = np.array(sorted(f.needed[s] | {tuple(c) for v, q, *c in f.pistons if s in (v, q)})); m = p.mean(0); size = p.max(0) - p.min(0)
            near = np.array([h[b] if a == s else h[a] for a, b in f.arrows if s in (a, b)])
            X.append([f.loads[s], size[2], size[0] + size[1], m[2] - p[:, 2].min(), p[:, 2].max() - m[2], np.linalg.norm(near[:, :2] - h[s, :2], axis=1).mean(), np.linalg.norm(near[:, :2] - h[s, :2], axis=1).max()]); Y.append(end[s]); S.append(s)
    X, Y, S = np.array(X), np.array(Y), np.array(S); names = ['weight now', 'length', 'width+height', 'reaches back', 'reaches ahead', 'partners sideways', 'farthest partner sideways']
    for s in set(S): X[S == s] -= X[S == s].mean(0); Y[S == s] -= Y[S == s].mean()
    X /= X.std(0); print(f'round {at}, load of a segment at the end against itself in other flyers:')
    for k in range(1, len(names)):
        A = X[:, [0, k]]; c = np.linalg.lstsq(A, Y, rcond=None)[0]; e = Y - A @ c; se = np.sqrt(e.var() * np.diag(np.linalg.inv(A.T @ A))); print(f'  {names[k]:26} alone {np.corrcoef(X[:, k], Y)[0, 1]:+.2f}, beyond the weight now {c[1] / se[1]:+.1f} se')
