"""Should flyers with fewer than 10 segments begin as points too? small_start.py EXE BUILDERS STEPS SEEDS PER_SIZE [NAME=VALUE]    (EXE knows that setting, POINTS=1 if none is given)
Graphs of estimate_20261225, the same steps and seeds with and without."""
import os, random, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
import numpy as np
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from shapes import *
setting = (sys.argv[6:] or ['POINTS=1'])[0]; exe, (builders, steps, seeds, per) = os.path.abspath(sys.argv[1]), map(int, sys.argv[2:6]); E = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'estimate_20261225'); tmp = tempfile.mkdtemp()
found = [r['graph'] for n in ('random', 'tonight', 'bank') for r in map(json.loads, open(f'{E}/{n}.jsonl')) if r['pl'] and len(r['loads']) < 10]; found = list(dict.fromkeys(found)); random.Random(5).shuffle(found); by = collections.defaultdict(list)
for g in found: by[int(g.split()[1])].append(g)
pick = [(n, g) for n in sorted(by) if n > 2 for g in by[n][:per]]
def timing(g): return json.loads(subprocess.run([exe, 'estimate'], input=g, capture_output=True, text=True).stdout)['timing'].get('text')
with ThreadPoolExecutor(8) as pool: texts = list(pool.map(timing, [g for _, g in pick]))
pick = [(n, x) for (n, _), x in zip(pick, texts) if x]
for i, (_, x) in enumerate(pick):
    with open(f'{tmp}/{i}.t', 'w') as f: f.write(x)
def one(job):
    i, seed, way = job; said = subprocess.run([exe, 'build', '--timing', f'{tmp}/{i}.t', '--steps', str(steps), '--builders', str(builders), '--seed', str(seed)], capture_output=True, text=True, env={**os.environ, 'LEAN': '2.3', **(dict([setting.split('=')]) if way else {})}).stdout
    loads = t.graphs.loads_in(said); return loads if loads and '(0 problems)' in said else None
jobs = [(i, s, w) for i in range(len(pick)) for s in range(1, seeds + 1) for w in (0, 1)]
with ThreadPoolExecutor(max(1, 14 // builders)) as pool: got = dict(zip(jobs, pool.map(one, jobs)))
sizes = collections.defaultdict(list)
for i, (n, _) in enumerate(pick):
    a, b = ([got[i, s, w] for s in range(1, seeds + 1)] for w in (0, 1)); ok = lambda v: [x for x in v if x]
    if not ok(a) or not ok(b): print(n, 'segments, built', len(ok(a)), 'and', len(ok(b)), 'of', seeds); continue
    f = lambda v, g: g([end(x) for x in ok(v)]); m = min(max(x) for x in ok(a) + ok(b)); sizes[n].append((f(b, np.median) - f(a, np.median), f(b, max) - f(a, max), f(b, min) - f(a, min), np.mean([bool(x) and max(x) == m for x in b]) - np.mean([bool(x) and max(x) == m for x in a]), len(ok(b)) - len(ok(a))))
print(setting, 'against how it is (weight, lower is lighter)')
for n, v in [*sorted(sizes.items()), ('all', [x for v in sizes.values() for x in v])]:
    v = np.array(v, float); e = v.std(0, ddof=1) / len(v) ** .5 if len(v) > 1 else v[0] * np.nan; print(f'  {n} segments, {len(v):3d} graphs: middle {v[:, 0].mean():+.2f} +- {e[0]:.2f}, heaviest {v[:, 1].mean():+.2f} +- {e[1]:.2f}, lightest {v[:, 2].mean():+.2f} +- {e[2]:.2f}, chance of the lowest PL {v[:, 3].mean():+.0%} +- {e[3]:.0%}, builds that work {v[:, 4].sum():+.0f}')
