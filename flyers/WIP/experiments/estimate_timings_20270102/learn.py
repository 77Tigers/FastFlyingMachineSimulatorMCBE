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
        partners[d].add(z); partners[z].add(d); F['feeds'][d] += 1; F['serves'][z] += 1; F['pulls' if pull else 'pushes'][d] += k; F['gives'][z] += k; F['pull_from'][d] += pull; F['push_from'][d] += not pull; F['pull_to'][z] += pull; F['push_to'][z] += not pull; F['gives_push'][z] += k * (not pull); F['gives_pull'][z] += k * pull
        F['pull_more'][d] += pull * (k - 1); F['push_more'][d] += (not pull) * (k - 1); F['both'][d] += 0
        F['strain'][d] += s['strain'][a]; F['strain'][z] += s['strain'][a]
    for i in range(n):
        F['partners'][i] = len(partners[i]); F['rhythms'][i] = len({rhythm[j] for j in partners[i]} | {rhythm[i]}) - 1; gap = at[i] - even; F['sway'][i] = (gap.max() - gap.min()) / 2
        F['free'][i] = c - 2 * m - 4; F['one'][i] = 1; F['gaps'][i] = sum(words[i][t] and not words[i][(t + 2) % c] for t in range(c))
        others = [at[j] - at[i] for j in partners[i]]; F['among'][i] = sum(float(np.ptp(x - y)) / 2 for k, x in enumerate(others) for y in others[:k])
        part = s['parts'][i]; F['redstone'][i] = part['redstone']; F['power'][i] = part['power']; F['pistons'][i] = part['pistons']; F['glue'][i] = part['glue']; F['extra'][i] = s['extra'][i]
    if 'detail' in s['parts'][0]:
        for k, what in enumerate(('blocks', 'hold', 'bridge', 'apart', 'pow', 'far', 'tentacle', 'ride', 'red')): F['d_' + what] = np.array([p['detail'][k] for p in s['parts']], float)
    if 'picks' in s:
        groups, places = collections.defaultdict(set), collections.defaultdict(set); size = collections.Counter(p[11] for p in s['picks'])
        for d, z, pull, t, hold, contact, g0, g1, others, courses, again, turn, direct, clean, all_, by_d, by_z, by_both, *_ in s['picks']:
            kind = 'pull' if pull else 'push'; F[f'r_{kind}_d'][d] += by_d; F[f'r_{kind}_z'][d] += by_z; F[f'r_{kind}_both'][d] += by_both; F[f'r_{kind}_dz'][z] += by_d; F[f'r_{kind}_zz'][z] += by_z; F[f'r_{kind}_bothz'][z] += by_both
            F['p_few'][d] += 1 / max(1, clean); F['p_only'][d] += clean <= 1; F['p_none'][d] += clean == 0; F['p_relay'][d] += direct == 0; F['p_hold'][d] += hold > 0; F['p_others'][d] += others > 0; F['p_courses'][d] += courses > 1
            F['p_again'][d] += again > 0; F['p_solo'][d] += (not pull) and size[turn] == 1; F['p_glue'][d] += g0; F['p_glue_src'][z] += g1 - 1; F['p_few_src'][z] += 1 / max(1, clean); groups[d, pull].add(turn); places[d, pull].add(contact); F['p_far'][d] += abs(contact) - (2 if pull else 1)
        for (d, pull), v in groups.items(): F['p_rows' if not pull else 'p_pullrows'][d] += len(v) - 1
        for (d, pull), v in places.items(): F['p_places'][d] += len(v) - 1
        for k in ('r_pull_d r_pull_z r_pull_both r_pull_dz r_pull_zz r_pull_bothz r_push_d r_push_z r_push_both r_push_dz r_push_zz r_push_bothz p_few p_only p_none p_relay p_hold p_others p_courses p_again p_solo p_glue p_glue_src p_few_src p_rows p_pullrows p_places p_far').split(): F[k]
    F['torn'] = np.sqrt(F['strain']); F['two'] = (F['pulls'] > 1) * 1.0; F['three'] = (F['pulls'] > 2) * 1.0; F['push_any'] = (F['pushes'] > 0) * 1.0; F['push_2'] = (F['pushes'] > 1) * 1.0; F['mix'] = (F['pushes'] > 0) * (F['pulls'] > 0) * 1.0; F['pullonly'] = (F['pushes'] == 0) * 1.0; F['push2'] = F['pushes'] ** 2 / 4; F['in_phase'] = 0 * F['one']
    return dict(F)
def load(exe, logs, held=False):
    """The builds as arrays: timing, level, loads (-inf where there is no segment), {feature: array}"""
    rows = list(judge.read(logs, held)); known = judge.said(exe, rows); rows = [(r, y, known[r['text']]) for r, y in rows]; rows = [x for x in rows if judge.burden(x[2]) is not None]
    most = max(r['size'] for r, _, _ in rows); F = [features(r, s) for r, _, s in rows]; pad = lambda v, fill: np.concatenate([v, np.full(most - len(v), fill)])
    return dict(name=np.array([r['name'] for r, _, _ in rows]), y=np.array([y for _, y, _ in rows]), load=np.array([pad(np.array(s['loads'], float), -99.) for _, _, s in rows]), **{'f_' + k: np.array([pad(f[k], 0.) for f in F]) for k in F[0]})
def one_(yes):
    global ONE; ONE = yes
def value(p, keys, D):
    B = 1 + np.exp(p[0]); e = D['load'] + sum(w * D['f_' + k] for w, k in zip(p[1:], keys)); top = e.max(1); return top + np.log((B ** (e - top[:, None])).sum(1)) / np.log(B)
ONE = '--one' in sys.argv  # one constant for all timings: is the level itself right too?
def some(D, at): return {k: v[at] for k, v in D.items()}
def fit(D, keys, start=None):
    names = sorted(set(D['name'])); own = [D['name'] == n for n in names]
    def miss(p):  # each timing has its own constant, as only the order within one matters; that is put at its best at once
        d = D['y'] - value(p, keys, D)
        if ONE: d -= np.median([np.median(d[at]) for at in own])
        for at in own: d[at] = (d[at] - (0 if ONE else np.median(d[at]))) / max(1., np.sqrt(at.sum() / 50))
        return np.concatenate([d / 1.5, .05 * np.asarray(p[1:]) * len(d) ** .5 * .3])
    return least_squares(miss, [np.log(.75)] + [0.05] * len(keys) if start is None else start, loss='soft_l1', max_nfev=60).x
def score(D, keys, show=False):
    """Every timing judged by weights from the others."""
    rows = {}; start = fit(D, keys)
    for name in sorted(set(D['name'])):
        p = fit(some(D, D['name'] != name), keys, start); own = some(D, D['name'] == name); rows[name] = list(zip(value(p, keys, own), own['y']))
    import io, contextlib
    with contextlib.redirect_stdout(sys.stdout if show else io.StringIO()): return judge.table(rows, 'timing')
if __name__ == '__main__':
    sys.argv = [a for a in sys.argv if a != '--one']; cut = sys.argv.index('--'); exe = os.path.abspath(sys.argv[1]); data = load(exe, sys.argv[2:cut]); keys = sys.argv[cut + 1:]; print(len(data['y']), 'builds')
    brief = lambda out: f"order {np.mean([v[0] for v in out.values()]):+.3f}  part {100 * np.mean([v[4] for v in out.values()]):.0f}%  worst {100 * min(v[4] for v in out.values()):.0f}%  shifts differ by {np.std([v[1] for v in out.values()]):.2f}"
    if keys[-1:] == ['all']:
        keys = keys[:-1]; print('as it is     ', brief(score(data, keys)))
        from multiprocessing import Pool
        names = [k[2:] for k in data if k[:2] == 'f_' and k[2:] not in keys + ['one', 'free', 'both', 'in_phase']]
        with Pool(5, initializer=one_, initargs=(ONE,)) as pool:
            for k, out in zip(names, pool.starmap(score, [(data, keys + [k]) for k in names])): print(f'{k:10}', brief(out), flush=True)
    else:
        score(data, keys, True); p = fit(data, keys); print(f'B {1 + np.exp(p[0]):.2f}', {k: round(float(w), 2) for k, w in zip(keys, p[1:])})
