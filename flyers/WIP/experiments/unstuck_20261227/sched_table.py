"""2: the schedules of sched.py together. Every value is against the mean of all schedules from the same scrambled flyer; and one long cooling against the lightest of four short ones with the same placements in all."""
import sched; from sched import *
def against(budget):
    v = {}
    for x in rows('sched'):
        if x['key'][3] == budget and 'best' in x: v.setdefault(tuple(x['key'][:2]), {})[x['key'][2]] = (level(x['best']), weight(x['best']))
    v = {k: d for k, d in v.items() if len(d) == len(NAMES)}; out = {n: [[], []] for n in NAMES}
    for d in v.values():
        m = np.mean(list(d.values()), axis=0)
        for n in NAMES: [out[n][i].append(d[n][i] - m[i]) for i in (0, 1)]
    return out, len(v)
def four():
    rng = np.random.default_rng(1); out = {}
    for n in NAMES:
        res = []
        for g in GRAPHS:
            short = [x['best'] for x in rows('sched') if x['key'][0] == g and x['key'][2:] == [n, 16000] and 'best' in x]; long = [x['best'] for x in rows('sched') if x['key'][0] == g and x['key'][2:] == [n, 64000] and 'best' in x]
            rank = lambda l: sorted(l, reverse=True); best = [min((short[i] for i in rng.choice(len(short), 4, replace=False)), key=rank) for _ in range(2000)]
            res.append([np.mean([level(l) for l in long]) - np.mean([level(l) for l in best]), np.mean([weight(l) for l in long]) - np.mean([weight(l) for l in best])])
        out[n] = np.array(res)
    return out
if __name__ == '__main__':
    (a, n), (b, m), f = against(16000), against(64000), four(); print(f'{n} and {m} flyers of {len(GRAPHS)} graphs\n{"":14} 16,000: level, weight            64,000: level, weight            one long - best of four short (7 graphs): level, weight')
    s = lambda v: f'{np.mean(v):+.3f} +- {np.std(v, ddof=1) / len(v) ** .5:.3f}'
    for k in NAMES: print(f'{k:14}', s(a[k][0]), s(a[k][1]), ' ', s(b[k][0]), s(b[k][1]), ' ', s(f[k][:, 0]), s(f[k][:, 1]))
