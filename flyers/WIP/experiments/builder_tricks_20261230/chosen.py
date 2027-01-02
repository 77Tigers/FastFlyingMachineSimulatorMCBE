"""What choose.py found: how well do the estimate and short builds tell which graphs of a case get light in a long build? And which of them is best in the same time?

    python chosen.py [SECONDS ..]

Everything is within a case, as a search compares graphs of one case. A search looks at far more than 20 graphs, so the last table draws them from normal distributions with the spreads and links of the real ones."""
import collections, json, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.append(os.path.join(HERE, *4 * ['..'], 'tools'))
import next_step

LONG, FAILED = 24000, 3  # a build that came to nothing counts as so much heavier than the heaviest of its case
rows = [json.loads(l) for l in open(os.path.join(HERE, 'out', 'choose.jsonl'))]
got = collections.defaultdict(dict)
for r in rows:
    got[r['case'], r['number']][r['steps']] = r
steps = sorted({r['steps'] for r in rows}); short = [s for s in steps if s != LONG]
cases = collections.defaultdict(list)
for (case, _), one in got.items():
    if len(one) == len(steps):
        cases[case].append(one)
kinds = {'designs': lambda c: 'bump' not in c and int(c.split('_')[1]) % 2 == 0, 'changes': lambda c: 'bump' not in c and int(c.split('_')[1]) % 2, 'bumps': lambda c: 'bump' in c}


def table(case):
    """Per graph: burden, the level of each short build, that of the long one; less the middle of the case."""
    levels = np.array([[next_step.level(one[s]['loads']) if one[s]['loads'] else np.nan for s in steps] for one in cases[case]])
    levels = np.where(np.isnan(levels), np.nanmax(levels, axis=0) + FAILED, levels)
    t = np.c_[[one[LONG]['burden'] for one in cases[case]], levels]
    return t - t.mean(axis=0)


for kind, is_one in kinds.items():
    names = [c for c in cases if is_one(c) and len(cases[c]) > 3]
    if not names:
        continue
    t = np.concatenate([table(c) for c in names])
    free = len(t) - len(names)
    cov = t.T @ t / free
    sd = np.sqrt(np.diag(cov)); link = cov[-1] / sd / sd[-1]
    seconds = [np.median([one[s]['seconds'] for c in names for one in cases[c]]) for s in steps]
    print(f'\n{kind}: {len(names)} cases, {len(t)} graphs; the long builds spread {sd[-1]:.2f} PL')
    print('  link with the long build: burden %.2f' % link[0], *(f'| {s} steps {l:.2f} ({sec:.0f} s)' for s, l, sec in zip(steps, link[1:-1], seconds)))
    rng, draws = np.random.default_rng(1), 400
    for budget in map(float, sys.argv[1:] or (30, 100, 300, 1000)):
        said = []
        for i, s in [(None, None), *enumerate(short)]:
            for looks in (1, 100, 1000) if i is not None else (max(1, int(budget / .012)),):  # so many graphs are estimated for each one that is built shortly
                n = looks if i is None else int(budget / (seconds[i] + .012 * looks))
                if n < 1:
                    continue
                use = [0] if i is None else [0, i + 1]
                best = []
                if i is None:
                    z = rng.standard_normal((draws, min(n, 5000)))
                    best = z.max(axis=1) * link[0] * sd[-1]
                else:
                    weights = np.linalg.solve(cov[np.ix_(use, use)] + 1e-9 * np.eye(2), cov[-1, use])
                    a = np.sqrt(cov[0, 0]) * rng.standard_normal((draws, min(n, 300), looks)).min(axis=2)  # the least burden of so many
                    rest = cov[i + 1, i + 1] - cov[0, i + 1] ** 2 / cov[0, 0]
                    b = a * cov[0, i + 1] / cov[0, 0] + np.sqrt(rest) * rng.standard_normal(a.shape)
                    best = -(weights[0] * a + weights[1] * b).min(axis=1)
                said.append((float(np.mean(best)), 'estimate only' if i is None else f'{n} x {s} steps, best of {looks} each'))
        said.sort(reverse=True)
        print(f'  {budget:5.0f} s:', '; '.join(f'-{g:.2f} {what}' for g, what in said[:3]), '| estimate only', *(f'-{g:.2f}' for g, what in said if what == 'estimate only'))
