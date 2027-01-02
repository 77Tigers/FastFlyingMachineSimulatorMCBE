"""What says more about a whole flyer than the burden does? whole.py EXE LOG.. -- FEATURE..   Built level minus the burden (with the fitted weights of these features), within each timing, against properties of the whole graph: totals and the highest of every feature, loops, sizes. Link (rank correlation) per property. For people to look at, no score."""
import os, statistics as st, sys
import numpy as np
import learn, judge
if __name__ == '__main__':
    cut = sys.argv.index('--'); logs = sys.argv[2:cut]; keys = sys.argv[cut + 1:]; D = learn.load(os.path.abspath(sys.argv[1]), logs); off = D['y'] - learn.value(learn.fit(D, keys), keys, D); there = D['load'] > -50; G = {}
    for k in D:
        if k[:2] == 'f_': G['all ' + k[2:]] = D[k].sum(1); G['most ' + k[2:]] = D[k].max(1)
    size = there.sum(1); G['size'] = size; G['loops'] = D['f_feeds'].sum(1) - size + 1; G['roots'] = (D['f_feeds'] * 0 + (D['f_serves'] > 2)).sum(1); G['ends'] = ((D['f_serves'] == 0) & there).sum(1); best = np.sort(D['load'], 1)[:, ::-1]; G['top - second'] = best[:, 0] - best[:, 1]; G['near top'] = (D['load'] > best[:, :1] - 1.5).sum(1)
    got = []
    for k, v in G.items():
        r = []
        for n in np.unique(D['name']):
            at = D['name'] == n
            if np.ptp(v[at]) > 0: r.append((st.correlation(judge.ranks(list(v[at])), judge.ranks(list(off[at]))), at.sum()))
        if r: got.append((sum(c * n for c, n in r) / sum(n for _, n in r), k, min(c for c, _ in r), max(c for c, _ in r), len(r)))
    for c, k, lo, hi, n in sorted(got, key=lambda g: -abs(g[0]))[:26]: print(f'{k:18} {c:+.2f} ({lo:+.2f} to {hi:+.2f}, {n} timings)')
