"""Per timing (moves and cycle) the lightest rhythm that was measured, against a formula with only the moves and the cycle. Regular: the same run and rest over and over. Each time one timing is left out of the fit. usage: python fit3.py MEASURED.jsonl.."""
import json, math, sys; import numpy as np; from scipy.optimize import minimize
best = {}
for f in sys.argv[1:]:
    for l in open(f):
        r = json.loads(l); k = (r['moves'], r['cycle'])
        if r['pl'] and r['pl'] < 99: best[k] = min(r['pl'], best.get(k, 999))
# What holds for a cycle holds for twice that cycle.
for (m, c), p in list(best.items()):
    for (a, b) in best:
        if a % m == 0 and a * c == b * m: best[a, b] = min(best[a, b], p)
def options(m, c): return [(math.ceil(m / k), not (m % k or c % k), k, m % k > 0, (c - 2 * m) % k > 0) for k in range(1, (c - 2 * m) // 4 + 1)]
forms = dict(both=lambda x, L, k, u, r: x[0] + x[1] * L, times=lambda x, L, k, u, r: x[0] * L, runs=lambda x, L, k, u, r: x[0] * L + x[1] * u, rests=lambda x, L, k, u, r: x[0] * L + x[1] * u + x[2] * r, many=lambda x, L, k, u, r: x[0] * L + x[1] * u + x[2] * (k > 2), )
def say(x, form, m, c): return min((x[3] + x[4] * L) if reg else form(x, L, k, u, r) for L, reg, k, u, r in options(m, c))
def fit(form, some): return min((minimize(lambda x: sum(abs(say(x, form, *k) - best[k]) for k in some), x0, method='Nelder-Mead', options=dict(maxiter=4000, fatol=1e-4)) for x0 in ([1, 3, 1, 0, 2.6], [3, 2, 1, 0, 2.6])), key=lambda r: r.fun).x
print(len(best), 'timings')
for name, form in forms.items():
    off = {k: best[k] - say(fit(form, [q for q in best if q != k]), form, *k) for k in best}; a = np.abs(list(off.values())); mixed = np.abs([v for k, v in off.items() if not (say((99, 99, 99, 0, 2.6), lambda *_: 99, *k) < 99 and say(fit(form, best), form, *k) == say((99, 99, 99, *fit(form, best)[3:]), lambda *_: 99, *k))])
    print(name, np.round(fit(form, best), 2), f'off by {a.mean():.2f}, within 1: {np.mean(a <= 1):.0%}, within 2: {np.mean(a <= 2):.0%}, most {a.max():.1f}; {len(mixed)} mixed ones: {mixed.mean():.2f}')
    print('  worst', sorted(((round(float(v), 1), f'{k[0]}/{k[1]}', best[k]) for k, v in off.items()), key=lambda t: -abs(t[0]))[:6])
