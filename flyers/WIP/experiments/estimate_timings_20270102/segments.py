"""Which segments get heavier than the estimate says? segments.py EXE LOG.. -- FEATURE..   Regression over all segments of (built - estimated load), within each graph, on the features of learn.py; then what every other feature would still explain. Signs and sizes are for people: a builder moves weight from heavy segments to light ones, so all of it is flatter than in truth."""
import os, sys
import numpy as np
import learn
if __name__ == '__main__':
    cut = sys.argv.index('--'); D = learn.load(os.path.abspath(sys.argv[1]), sys.argv[2:cut]); keys = sys.argv[cut + 1:]; import judge
    rows = list(judge.read(sys.argv[2:cut])); known = judge.said(os.path.abspath(sys.argv[1]), rows); rows = [r for r, _ in rows if judge.burden(known[r['text']]) is not None]
    there = D['load'] > -50; built = np.zeros_like(D['load'])
    for i, r in enumerate(rows): built[i, :r['size']] = r['loads']
    mid = lambda a: a - ((a * there).sum(1) / there.sum(1))[:, None]  # within the graph; this is no score
    y = mid(built - D['load'])[there]; names = [k for k in D if k[:2] == 'f_']; X = {k: mid(D[k])[there] for k in names}; timing = np.repeat(D['name'][:, None], there.shape[1], 1)[there]
    def solve(ks, at): A = np.stack([X[k][at] for k in ks], 1); w = np.linalg.solve(A.T @ A + .1 * np.eye(len(ks)), A.T @ y[at]); return w, A @ w
    all_ = np.ones(len(y), bool); base = ['f_' + k for k in keys]; w, p = solve(base, all_); print(f'{len(y)} segments, spread {y.std():.2f}, explained {100 * (1 - ((y - p) ** 2).sum() / (y ** 2).sum()):.1f}%', dict(zip(keys, np.round(w, 2).tolist())))
    got = []
    for k in names:
        if k in base or X[k].std() < 1e-9: continue
        w, q = solve(base + [k], all_); each = [solve(base + [k], timing == t)[0][-1] for t in np.unique(timing)]; got.append((((y - p) ** 2).sum() / (y ** 2).sum() - ((y - q) ** 2).sum() / (y ** 2).sum(), k, w[-1], min(each), max(each)))
    for g, k, w, lo, hi in sorted(got, reverse=True)[:18]: print(f'{k[2:]:10} explains {100 * g:4.1f}% more, {w:+.2f} each ({lo:+.2f} to {hi:+.2f} at one timing)')
