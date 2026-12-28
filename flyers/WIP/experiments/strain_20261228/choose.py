"""One step of breed.py, old choice against new one, paired: choose.py OUT.jsonl MOVES/CYCLE PARENTS STEPS JOBS
old: the least level of the estimate among 4 new graphs. new: the least burden of all that can be asked in a quarter of the time of the build. For children of light graphs from the database, and for designs."""
import json, os, random, sys, time; from concurrent.futures import ThreadPoolExecutor; import numpy as np
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), *4 * ['..']); sys.path += [os.path.join(ROOT, 'tools'), os.path.join(ROOT, 'flyers/data')]; sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out')); import breed, breed_old as old, builds, graphs, next_step  # breed_old.py: git show 12c8fe0e:tools/breed.py
EXE = os.path.join(ROOT, 'target/release/gc-burden.exe'); out, speed, many, steps, jobs = sys.argv[1], sys.argv[2], *map(int, sys.argv[3:6]); m, c = map(int, speed.split('/')); S = graphs.Space(EXE, m, c); B = builds.Builds(); best = {}
for (w, a), l, _ in B.rows(round(10 * m / c, 2)): k = json.dumps([w, sorted(map(list, ((v, kind, s, n) for (v, kind, s), n in a.items())))]); best[k] = min(best.get(k, (99,)), (next_step.level(l), l, w, a), key=lambda x: x[0])
rng = random.Random(int(os.environ.get('SEED', 11))); light = sorted(best.values(), key=lambda x: x[0])[:max(150, len(best) // 20)]; parents = [(i, l) for y, l, w, a in rng.sample(light, len(light)) if (i := S.inner((w, a))) and len(l) == len(w)][:many]; os.makedirs(out + '.d', exist_ok=True)
A, Z = old.Search(S, out + '.d', 1), breed.Search(S, out + '.d', 1)
def go(j):
    n, kind = j; r = dict(n=n, kind=kind, level=[], seconds=[], burden=[])
    what = breed.Known(parents[n][0], None) if kind == 'child' else random.Random(n).choice([10, 14, 18, 22, 26])
    if kind == 'child': what.loads = parents[n][1]
    for which, s in (('old', A), ('new', Z)):
        b = time.time(); g = s.make(kind, what, random.Random(n)) if which == 'old' else s.make(kind, what, steps, random.Random(n)); r['seconds'].append(time.time() - b)
        if not g: return None
        r['burden'].append(graphs.estimate(EXE, g)['burden']); l = graphs.build(EXE, g, steps, n, f'{out}.d/{kind}{n}{which}', 1); r['level'].append(next_step.level(l) if l else None)
    return r
with ThreadPoolExecutor(jobs) as p, open(out, 'w') as f: R = [r for r in p.map(go, [(n, k) for n in range(len(parents)) for k in ('child', 'design')]) if r and f.write(json.dumps(r) + '\n')]
for k in ('child', 'design'):
    x = [r for r in R if r['kind'] == k]; ok = np.array([r['level'] for r in x if None not in r['level']]); d = ok[:, 1] - ok[:, 0]
    print(speed, k, len(x), 'pairs, failed old/new', [sum(r['level'][i] is None for r in x) for i in (0, 1)], f'new - old {d.mean():+.2f} +- {d.std() / len(d) ** .5:.2f}, middle {np.median(d):+.2f}; lightest tenth old {np.quantile(ok[:, 0], .1):.2f} new {np.quantile(ok[:, 1], .1):.2f}; seconds to choose', np.mean([r['seconds'] for r in x], 0).round(2), flush=True)
