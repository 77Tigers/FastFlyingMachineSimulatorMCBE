"""Which properties of segments make flyers heavier than the estimate says, at any timing? learn.py EXE LOG.. -- FEATURE..   ('all': every one alone on top of what is there)
Built level = constant + log_B(sum over segments of B^(load + sum of weight * feature)): the form of `Estimate::burden`, never a mean. The weights are fitted on all timings but one and judged on that one, in turn."""
import collections, json, os, sys
import numpy as np
from scipy.optimize import least_squares
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), *4 * ['..']); sys.path.append(os.path.join(ROOT, 'tools')); import graphs
import judge
def features(r, s):
    """{name: one number per segment}"""
    words, arrows = [], []
    for line in r['text'].splitlines():
        p = line.split()
        if p and p[0] == 'word': words.append([int(x) for x in p[1]])
        elif p and p[0] == 'arrow': arrows.append((int(p[1]), p[2] == 'pull', int(p[3]), int(p[4])))
    n, c, m = len(words), len(words[0]), sum(words[0]); F = collections.defaultdict(lambda: np.zeros(n))
    half = lambda w: np.cumsum([w[t] + w[t - 1] for t in range(c)] * 2)  # half blocks done after each tick
    at = np.array([half(w) for w in words], float); even = np.arange(2 * c) * (2 * m / c)
    turn = lambda w: min(tuple(w[k:] + w[:k]) for k in range(c)); partners = collections.defaultdict(set); rhythm = [turn(w) for w in words]
    for a, (d, pull, z, k) in enumerate(arrows):
        gap = at[d] - at[z]; stir = (gap.max() - gap.min()) / 2
        for i in (d, z): F['stir'][i] += stir; F['stirmax'][i] = max(F['stirmax'][i], stir); F['odd'][i] += len(set((gap[-c:] % 2).astype(int))) > 1 and any(gap[t] % 2 for t in range(c))
        F['stir_in'][d] += stir; F['stir_out'][z] += stir
        partners[d].add(z); partners[z].add(d); F['feeds'][d] += 1; F['serves'][z] += 1; F['pulls' if pull else 'pushes'][d] += k; F['gives'][z] += k
        F['pull_more'][d] += pull * (k - 1); F['push_more'][d] += (not pull) * (k - 1); F['both'][d] += 0
        F['strain'][d] += s['strain'][a]; F['strain'][z] += s['strain'][a]
    for i in range(n):
        F['partners'][i] = len(partners[i]); F['rhythms'][i] = len({rhythm[j] for j in partners[i]} | {rhythm[i]}) - 1; gap = at[i] - even; F['sway'][i] = (gap.max() - gap.min()) / 2
        F['free'][i] = c - 2 * m - 4; F['one'][i] = 1; F['gaps'][i] = sum(words[i][t] and not words[i][(t + 2) % c] for t in range(c))
        others = [at[j] - at[i] for j in partners[i]]; F['among'][i] = sum(float(np.ptp(x - y)) / 2 for k, x in enumerate(others) for y in others[:k])
        part = s['parts'][i]; F['redstone'][i] = part['redstone']; F['power'][i] = part['power']; F['pistons'][i] = part['pistons']; F['glue'][i] = part['glue']; F['extra'][i] = s['extra'][i]
    F['torn'] = np.sqrt(F['strain']); F['two'] = (F['pulls'] > 1) * 1.0; F['push2'] = F['pushes'] ** 2 / 4; F['in_phase'] = 0 * F['one']
    return dict(F)
def load(exe, logs):
    rows = list(judge.read(logs)); known = judge.said(exe, rows); out = []
    for r, y in rows:
        s = known[r['text']]
        if s and s['burden'] is not None: out.append((r['name'], y, np.array(s['loads'], float), features(r, s), s['burden']))
    return out
def value(p, keys, x):
    B = 1 + np.exp(p[0]); e = x[2] + sum(w * x[3][k] for w, k in zip(p[1:], keys)); top = e.max(); return top + np.log(np.sum(B ** (e - top))) / np.log(B)
def fit(data, keys):
    names = sorted({x[0] for x in data}); own = [names.index(x[0]) for x in data]; y = np.array([x[1] for x in data])
    def miss(p):  # each timing has its own constant, as only the order within one matters; that is put at its best at once
        d = y - np.array([value(p, keys, x) for x in data])
        for k in range(len(names)): at = np.array(own) == k; d[at] -= np.median(d[at])
        return d / 2
    return least_squares(miss, [np.log(.75)] + [0.1] * len(keys), loss='soft_l1', max_nfev=40).x
def score(data, keys, show=False):
    """Every timing judged by weights from the others."""
    rows = collections.defaultdict(list); names = sorted({x[0] for x in data})
    for name in names:
        p = fit([x for x in data if x[0] != name], keys)
        for x in data:
            if x[0] == name: rows[name].append((value(p, keys, x), x[1]))
    if show: return judge.table(rows, 'timing')
    import io, contextlib
    with contextlib.redirect_stdout(io.StringIO()): out = judge.table(rows)
    return out
if __name__ == '__main__':
    cut = sys.argv.index('--'); exe = os.path.abspath(sys.argv[1]); data = load(exe, sys.argv[2:cut]); keys = sys.argv[cut + 1:]; print(len(data), 'builds')
    brief = lambda out: f"order {np.mean([v[0] for v in out.values()]):+.3f}  part {100 * np.mean([v[4] for v in out.values()]):.0f}%  worst {100 * min(v[4] for v in out.values()):.0f}%"
    if keys[-1:] == ['all']:
        keys = keys[:-1]; print('as it is     ', brief(score(data, keys)))
        from multiprocessing import Pool
        names = [k for k in data[0][3] if k not in keys + ['one', 'free', 'both', 'in_phase']]
        with Pool(4) as pool:
            for k, out in zip(names, pool.starmap(score, [(data, keys + [k]) for k in names])): print(f'{k:10}', brief(out), flush=True)
    else:
        score(data, keys, True); print('B', 1 + np.exp(fit(data, keys)[0]), dict(zip(keys, np.round(fit(data, keys)[1:], 2))))
