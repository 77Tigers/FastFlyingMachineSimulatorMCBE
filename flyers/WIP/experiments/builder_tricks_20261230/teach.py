"""Can the estimate learn from what choose.py built? Fits weights for the parts of a segment and tests them on cases that they were not fitted on. python teach.py EXE"""
import collections, json, os, sys
import numpy as np
from scipy.optimize import minimize
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, *4 * ['..'])); sys.path.append(os.path.join(ROOT, 'tools'))
import graphs, next_step

exe = os.path.join(ROOT, 'target/release', sys.argv[1] + '.exe')
got = collections.defaultdict(dict)
for r in graphs.rows_of(os.path.join(HERE, 'out', 'choose.jsonl')):
    got[r['case'], r['number']][r['steps']] = r
cases = collections.defaultdict(list)
for (case, _), one in sorted(got.items()):
    if one.get(24000, {}).get('loads'):
        cases[case].append(one[24000])
cases = {c: rows for c, rows in cases.items() if len(rows) > 2}


def features(row):
    """Per segment: load, root of the strain, second pull, partners past the third, pushes past what one row holds, takes others along."""
    graph = graphs.parse(row['text']); said = graphs.estimate(exe, graph); n = len(graph[0])
    lines = [k for k in graph[1]]
    torn, pulls, partners, by = np.zeros(n), np.zeros(n), [set() for _ in range(n)], [set() for _ in range(n)]
    order = [l.split() for l in graphs.text(graph).splitlines() if l.startswith('arrow')]
    for (_, v, kind, s, m), strain in zip(order, said['strain']):
        v, s = int(v), int(s)
        torn[v] += strain; torn[s] += strain
        partners[v].add(s); partners[s].add(v)
        if kind == 'pull':
            pulls[v] += int(m); by[v].add(s)
    parts = said['parts']
    return np.c_[said['loads'], np.sqrt(torn), pulls > 1, [max(0, len(p) - 3) for p in partners], [len(b) > 1 for b in by], [p['power'] for p in parts], [p['redstone'] for p in parts], [p['pistons'] for p in parts]]


names = ['strain', 'second pull', 'partners', 'two pullers', 'power', 'redstone', 'pistons']
data = {c: [(features(r), next_step.level(r['loads'])) for r in rows] for c, rows in cases.items()}
usual = np.array([0.72, 1.25, 0, 0, 0, 0, 0])


def off(weights, some, base=1.75):
    """What the numbers say and what was built, each less the middle of its case."""
    x, y = [], []
    for c in some:
        said = [np.log(np.sum(base ** (f[:, 0] + f[:, 1:] @ weights))) / np.log(base) for f, _ in data[c]]
        real = [level for _, level in data[c]]
        x += list(np.array(said) - np.mean(said)); y += list(np.array(real) - np.mean(real))
    return np.array(x), np.array(y)


def error(weights, some):
    x, y = off(weights, some)
    slope = x @ y / (x @ x)
    return np.mean((y - slope * x) ** 2)


link = lambda w, some: np.corrcoef(*off(w, some))[0, 1]
print(len(data), 'cases,', sum(map(len, data.values())), 'graphs; link with burden', round(link(usual, data), 3), '| load alone', round(link(np.zeros(7), data), 3))
for speed in ('3.33', '3.0', '2.5'):
    some = [c for c in data if c.startswith(speed + '_')]
    print(' ', speed, 'burden', round(link(usual, some), 3), 'error', round(error(usual, some) ** .5, 3))
keys = sorted(data)
SETS = [(' + '.join(names[i] for i in s), s) for s in ([0], [0, 1], [0, 4], [0, 5], [0, 4, 5], [0, 5, 6], [0, 4, 5, 6], [0, 1, 4, 5, 6], [0, 1, 2, 3, 4, 5, 6])]
for name, free in SETS:
    free, tests = list(free), []
    def fit(some):
        full = lambda w: np.array([w[free.index(i)] if i in free else 0. for i in range(7)])
        r = minimize(lambda w: error(full(w), some) + 0.003 * np.sum((w - usual[free]) ** 2), usual[free], method='Nelder-Mead', options=dict(maxiter=400))
        return full(r.x)
    x, y = [], []
    for part in range(5):
        w = fit([c for i, c in enumerate(keys) if i % 5 != part])
        a, b = off(w, keys[part::5]); x += list(a); y += list(b)
    print(f'{name:60} on cases left out: link {np.corrcoef(x, y)[0, 1]:.3f}; fitted on all:', fit(keys).round(2))
