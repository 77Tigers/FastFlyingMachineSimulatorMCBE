"""Other forms than one term per segment: forms.py EXE LOG.. -- FEATURE..   Each form fitted on all timings but one and judged on that one."""
import io, contextlib, os, sys
import numpy as np
from scipy.optimize import least_squares
import learn, judge
cut = sys.argv.index('--'); logs = sys.argv[2:cut]; keys = sys.argv[cut + 1:]; D = learn.load(os.path.abspath(sys.argv[1]), logs)
rows = list(judge.read(logs)); known = judge.said(os.path.abspath(sys.argv[1]), rows); rows = [r for r, _ in rows if judge.burden(known[r['text']]) is not None]
arrows = [[(int(p[1]), int(p[3])) for p in map(str.split, r['text'].splitlines()) if p and p[0] == 'arrow'] for r in rows]; most = max(map(len, arrows)); n = D['load'].shape[1]
a = np.array([[x for x, _ in l] + [n] * (most - len(l)) for l in arrows]); b = np.array([[x for _, x in l] + [n] * (most - len(l)) for l in arrows]); D['a'] = a; D['b'] = b
def soft(e, B): top = e.max(1); return top + np.log((B ** (e - top[:, None])).sum(1)) / np.log(B)
def e_(p, D): return D['load'] + sum(w * D['f_' + k] for w, k in zip(p, keys))
def pad(e): return np.concatenate([e, np.full((len(e), 1), -99.)], 1)
def pair(e, D): e = pad(e); k = np.arange(len(e))[:, None]; return (e[k, D['a']] + e[k, D['b']]) / 2
def eased(e, D, w):  # the lightest partner takes a part of what a segment has more than it
    q = pad(e); k = np.arange(len(e))[:, None]; low = q.copy()
    for s, t in (('a', 'b'), ('b', 'a')): np.minimum.at(low, (k, D[s]), q[k, D[t]])
    low = low[:, :-1]; return e - w * np.maximum(0, e - low)
def spread_(e, D, w, times):  # weight moves from heavy segments to lighter partners
    for _ in range(times):
        q = pad(e); k = np.arange(len(e))[:, None]; d = np.where(D['a'] < n, q[k, D['a']] - q[k, D['b']], 0) * w; out = np.zeros_like(q); np.add.at(out, (k, D['a']), -d); np.add.at(out, (k, D['b']), d); e = e + out[:, :-1]
    return e
S = lambda x: 1 / (1 + np.exp(-x))
forms = {'segments': (0, lambda q, e, D, B: soft(e, B)), 'pairs': (0, lambda q, e, D, B: soft(pair(e, D), B)), 'both': (1, lambda q, e, D, B: S(q[0]) * soft(e, B) + (1 - S(q[0])) * soft(pair(e, D), B)), 'eased': (1, lambda q, e, D, B: soft(eased(e, D, S(q[0])), B)), 'spread 1': (1, lambda q, e, D, B: soft(spread_(e, D, .2 * S(q[0]), 1), B)), 'spread 4': (1, lambda q, e, D, B: soft(spread_(e, D, .15 * S(q[0]), 4), B)), 'size': (1, lambda q, e, D, B: soft(e, B) + q[0] * np.log((D['load'] > -50).sum(1)))}
def fit(D, form, m, start=None):
    own = [D['name'] == t for t in np.unique(D['name'])]
    def miss(p):
        d = D['y'] - form(p[1:1 + m], e_(p[1 + m:], D), D, 1 + np.exp(p[0]))
        for at in own: d[at] = (d[at] - np.median(d[at])) / max(1., np.sqrt(at.sum() / 50))
        return np.concatenate([d / 1.5, .05 * np.asarray(p[1:]) * len(d) ** .5 * .3])
    return least_squares(miss, [0.] + [0.] * m + [.05] * len(keys) if start is None else start, loss='soft_l1', max_nfev=60).x
for name, (m, form) in forms.items():
    start = fit(D, form, m); out = {}
    for t in np.unique(D['name']):
        p = fit(learn.some(D, D['name'] != t), form, m, start); own = learn.some(D, D['name'] == t); out[t] = list(zip(form(p[1:1 + m], e_(p[1 + m:], own), own, 1 + np.exp(p[0])), own['y']))
    with contextlib.redirect_stdout(io.StringIO()): got = judge.table(out)
    print(f"{name:10} order {np.mean([v[0] for v in got.values()]):+.3f}  part {100 * np.mean([v[4] for v in got.values()]):.0f}%  worst {100 * min(v[4] for v in got.values()):.0f}%  B {1 + np.exp(start[0]):.2f}  {np.round(start[1:], 2)}", flush=True)
