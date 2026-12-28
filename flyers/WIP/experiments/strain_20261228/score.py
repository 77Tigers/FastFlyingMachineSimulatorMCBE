"""Would the score know a child better if it began with what the burden says? score.py LOG..: goes through logs of breed.py in order. Before: child = parent + the usual amount. After: + slope * (how much its burden differs from its parent's, less what is usual).
The slope comes from the other logs. Asked is how far off the first build is, and the second build after the first was seen."""
import json, os, sys; from concurrent.futures import ThreadPoolExecutor; import numpy as np
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), *4 * ['..']); sys.path.append(os.path.join(ROOT, 'tools')); import graphs, next_step
EXE = os.path.join(ROOT, 'target/release/gc-burden.exe'); cache = {}
def burden(t):
    if t not in cache: o = graphs.estimate(EXE, graphs.parse(t)); cache[t] = o and o['burden']
    return cache[t]
kids = []  # (log, parent's middle, first level, its steps, size, more builds, texts)
for f in sys.argv[1:]:
    rows = [r for r in graphs.rows_of(f) if r.get('loads') and r.get('text') and r.get('steps') and r.get('name') != 'start']
    if len(rows) < 50: continue
    for r in rows: r['graph'] = r['graph'] if isinstance(r.get('graph'), str) else r['text']
    learned = next_step.Learned(); G, text, mine, sets = {}, {}, {}, {}
    learned = learned.from_builds([[(r['steps'], next_step.level(r['loads']), len(r['loads'])) for r in v] for v in (lambda d: [d.setdefault(r['graph'], []).append(r) for r in rows] and d.values())({})])
    for r in rows:
        n, y, s = r['graph'], next_step.level(r['loads']), len(r['loads'])
        if n not in G:
            p, lines = r.get('parent'), set(r['text'].splitlines())
            if isinstance(p, float): near = min(text, key=lambda k: len(sets[k] ^ lines), default=None); p = near if near and len(sets[near] ^ lines) <= 12 else None
            sets[n] = lines
            if p in G: mine[n] = dict(log=f, learned=learned, start=G[p].middle, var=G[p].variance, size=s, builds=[], t=r['text'], pt=text[p]); kids.append(mine[n])
            G[n], text[n] = next_step.Graph(learned, G[p].middle + .75 if p in G else y, (G[p].variance if p in G else 1) + .2, s), r['text']
        if n in mine: mine[n]['builds'].append((r['steps'], y))
        G[n].saw(y, r['steps'])
twice = [k for k in kids if len(k['builds']) > 1]; once = [k for k in kids if len(k['builds']) == 1]; np.random.default_rng(1).shuffle(once); kids = twice[:1500] + once[:1500]
with ThreadPoolExecutor(12) as p: list(p.map(burden, {t for k in kids for t in (k['t'], k['pt'])}))
kids = [k for k in kids if burden(k['t']) is not None and burden(k['pt']) is not None]
for k in kids: k['b'] = burden(k['t']) - burden(k['pt']); k['d'] = k['builds'][0][1] - float(k['learned'].lighter(k['builds'][0][0], k['size'])) - k['start']
logs = sorted({k['log'] for k in kids}); E = {n: [] for n in ('first before', 'first after', 'second before', 'second after')}; slopes = []; each = []
for l in logs:
    o = [k for k in kids if k['log'] != l]; d, b = np.array([k['d'] for k in o]), np.array([k['b'] for k in o]); ok = d < np.median(d) + 3; slope, _ = np.polyfit(b[ok], d[ok], 1); slopes.append(slope)
    here = [k for k in kids if k['log'] == l]; usual, ub = np.median([k['d'] for k in here]), np.median([k['b'] for k in here]); left = lambda x: float(np.var(np.clip(x, np.median(x) - 2, np.median(x) + 1)))
    va, vb = left(d), left(d - slope * b); one = []
    for k in here:
        for name, more, v in (('before', 0, va), ('after', slope * (k['b'] - ub), vb)):
            g = next_step.Graph(k['learned'], k['start'] + usual + more, max(.04, v - k['learned'].luck ** 2), k['size']); s, y = k['builds'][0]
            E['first ' + name].append(min(2, abs(y - float(k['learned'].lighter(s, k['size'])) - g.middle))); g.saw(y, s)
            if len(k['builds']) > 1: s, y = k['builds'][1]; e = min(2, abs(y - float(k['learned'].lighter(s, k['size'])) - g.middle)); E['second ' + name].append(e); one.append(e)
    if one: one = np.array(one).reshape(-1, 2); each.append(one.mean(0)); print(l.split('/')[-2], len(one), one.mean(0).round(3), flush=True)
print(len(kids), 'children,', len(twice), 'with a second build; slope', np.round(np.median(slopes), 2)); 
for a in ('first', 'second'): x, z = np.array(E[a + ' before']), np.array(E[a + ' after']); print(a, f'build off by {x.mean():.3f} before, {z.mean():.3f} after; difference {(z - x).mean():+.3f} +- {(z - x).std() / len(x) ** .5:.3f}')
