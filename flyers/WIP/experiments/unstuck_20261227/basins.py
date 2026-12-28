"""8: does the end depend on the start? Every scrambled flyer of sched.py was cooled in 8 sensible ways. How much of the differences in the end belongs to the flyer it began with (0 = nothing, 1 = everything)? With what mixing up the starts gives."""
import sched; from sched import *
USE = [n for n in NAMES if n not in ('straight 0.5', 'rule 0.8', 'straight 0.05')]
def share(m):
    """Intraclass correlation: rows are starts, columns ways."""
    m = m - m.mean(0); n, k = m.shape; between = k * m.mean(1).var(ddof=1); inside = ((m - m.mean(1, keepdims=True)) ** 2).sum() / (n * (k - 1)); return (between - inside) / (between + (k - 1) * inside)
if __name__ == '__main__':
    rng = np.random.default_rng(1)
    for budget in (16000, 64000):
        for name, of in (('weight', weight), ('level', level)):
            line = f'{budget} {name:6}'
            for g in GRAPHS:
                d = {}; [d.setdefault(x['key'][1], {}).__setitem__(x['key'][2], of(x['best'])) for x in rows('sched') if x['key'][0] == g and x['key'][3] == budget and 'best' in x]
                m = np.array([[v[n] for n in USE] for v in d.values() if all(n in v for n in USE)]); luck = np.array([share(np.array([rng.permutation(c) for c in m.T]).T) for _ in range(500)])
                line += f' | {g} {share(m):+.2f} (luck up to {np.quantile(luck, .95):+.2f}), spread {m.std(0).mean():.2f}'
            print(line)
        print('   mean over all ways', budget, *(f'{g} {np.mean([weight(x["best"]) for x in rows("sched") if x["key"][0] == g and x["key"][3] == budget and x["key"][2] in USE and "best" in x]):.2f}' for g in GRAPHS))
