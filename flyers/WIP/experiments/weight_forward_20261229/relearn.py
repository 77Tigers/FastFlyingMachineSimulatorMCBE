"""A better number to choose graphs by: relearn.py LESSON.. (lines with loads, strain, arrows, built). Fits what a segment is heavier for more partners, pulls and so on, on some logs and tests on others."""
import collections, json, sys
import numpy as np
from scipy.optimize import least_squares
NAMES = ['partners 3+', 'partners 4+', 'got pulls 2+', 'got pulls 3+', 'made pulls 2+', 'made pushes 4+', 'pushers 2+', 'strain', 'base', 'torn']
def rows(files, most=10 ** 9):
    out = []
    for f in files:
        for r in map(json.loads, open(f)):
            n = len(r['words']); near, by, F = collections.defaultdict(set), collections.defaultdict(set), np.zeros((n, 8)); got, made, push, seg = np.zeros(n), np.zeros(n), np.zeros(n), np.zeros(n)
            for (v, k, s, c), q in zip(r['arrows'], r['strain']):
                near[v].add(s); near[s].add(v); seg[v] += q; seg[s] += q
                if k == 'pull': got[v] += c; made[s] += c
                else: by[v].add(s); push[s] += c
            P = np.array([len(near[i]) for i in range(n)]); B = np.array([len(by[i]) for i in range(n)])
            F[:, 0] = np.maximum(0, P - 2); F[:, 1] = np.maximum(0, P - 3); F[:, 2] = np.maximum(0, got - 1); F[:, 3] = np.maximum(0, got - 2); F[:, 4] = np.maximum(0, made - 1); F[:, 5] = np.maximum(0, push - 3); F[:, 6] = np.maximum(0, B - 1); F[:, 7] = np.sqrt(seg)
            y = [b[1] if isinstance(b, list) else b for b in r['built']]; out.append((np.array(r['loads'], float), F, float((seg ** 2).sum() ** .25), float(np.mean(y)), r['speed'], f"{r['speed']} {r['source']}", r.get('burden', 0)))
    return out
def pack(R):
    """All in one table, so that it is quick."""
    at = np.repeat(np.arange(len(R)), [len(r[0]) for r in R]); return np.concatenate([r[0] for r in R]), np.concatenate([r[1] for r in R]), at, np.array([r[2] for r in R]), np.array([r[3] for r in R]), np.unique([r[5] for r in R], return_inverse=True)[1]
def say(p, T):
    L, F, at, torn, y, g = T; w = L + F @ p[:8]; b = 1 + np.exp(p[8]); top = np.zeros(len(y)); np.maximum.at(top, at, w); s = np.zeros(len(y)); np.add.at(s, at, b ** (w - top[at])); return top + np.log(s) / np.log(b) + p[9] * torn
def off(z, g):
    m = np.bincount(g, z) / np.maximum(1, np.bincount(g)); return z - m[g]
def miss(p, T, slope=None): z = say(p, T); return off(T[4], T[5]) - off(z, T[5])
OLD = np.array([0.] * 8 + [np.log(2), .5])
def fit(T, keep=range(10), start=OLD):
    keep = list(keep)
    def f(q): p = start.copy(); p[keep] = q; return np.concatenate([np.clip(miss(p, T), -3, 3), .5 * (q - OLD[keep]) * np.sqrt(len(T[4])) * .02])
    p = start.copy(); p[keep] = least_squares(f, start[keep], loss='soft_l1', f_scale=.5).x; return p
def tell(name, p, T):
    m = miss(p, T); z, y = off(say(p, T), T[5]), off(T[4], T[5]); print(f'{name:28} error {np.sqrt((np.clip(m, -3, 3) ** 2).mean()):.3f}  correlation {np.corrcoef(z, y)[0, 1]:.3f}')
if __name__ == '__main__':
    R = rows(sys.argv[1:]); many = collections.Counter(r[5] for r in R); R = [r for r in R if many[r[5]] >= 20]; groups = sorted({r[5] for r in R}); print(len(R), 'graphs', len(groups), 'logs')
    rng = np.random.default_rng(1); rng.shuffle(groups); half = [set(groups[i::4]) for i in range(4)]
    for i, h in enumerate(half):
        A, B = pack([r for r in R if r[5] not in h]), pack([r for r in R if r[5] in h]); p = fit(A); tell(f'fold {i} burden as it is', OLD, B); tell('   relearned', p, B)
    p = fit(pack(R)); print({k: round(float(v), 3) for k, v in zip(NAMES, p)}, 'base', round(1 + float(np.exp(p[8])), 2))
