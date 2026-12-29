"""One step of breed.py with the old `burden` and with the new one, from the same parent, with the same steps and seed: paired.py OUT.jsonl MOVES/CYCLE PARENTS STEPS JOBS. For changes of light graphs of the database and for designs; SEED for others, LIGHT=3: parents from the lightest third in place of the lightest twentieth.
Where both choose the same graph nothing is built and the difference is 0. OLD and NEW: the two programs; the flyers are all built by NEW."""
import json, os, random, sys, threading; from concurrent.futures import ThreadPoolExecutor; import numpy as np
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), *4 * ['..']); sys.path += [os.path.join(ROOT, 'tools'), os.path.join(ROOT, 'flyers/data')]; import breed, builds, graphs, next_step
EXES = [os.path.abspath(os.path.join(ROOT, 'target/release', os.environ.get(k, d))) for k, d in (('OLD', 'gc-segments.exe'), ('NEW', 'gc-links.exe'))]; out, speed, many, steps, jobs = sys.argv[1], sys.argv[2], *map(int, sys.argv[3:6]); m, c = map(int, speed.split('/')); spaces = [graphs.Space(e, m, c) for e in EXES]; B = builds.Builds(); best = {}
for (w, a), l, _ in B.rows(round(10 * m / c, 2)): k = json.dumps([w, sorted(map(list, ((v, kind, s, n) for (v, kind, s), n in a.items())))]); best[k] = min(best.get(k, (99,)), (next_step.level(l), l, w, a), key=lambda x: x[0])
rng = random.Random(int(os.environ.get('SEED', 101))); light = sorted(best.values(), key=lambda x: x[0])[:max(150, len(best) // int(os.environ.get('LIGHT', 20)))]; parents = [(i, l) for y, l, w, a in rng.sample(light, len(light)) if (i := spaces[0].inner((w, a))) and len(l) == len(w)][:many]; os.makedirs(out + '.d', exist_ok=True)
# graphs.estimate keeps one open program per thread, here it has to be one for each of the two.
opened, usual = threading.local(), graphs.estimate
def estimate(exe, graph):
    if not hasattr(opened, 'of'): opened.of = {}
    if hasattr(graphs.open_ones, 'p'): del graphs.open_ones.p
    if exe in opened.of: graphs.open_ones.p = opened.of[exe]
    said = usual(exe, graph); opened.of[exe] = graphs.open_ones.p; return said
graphs.estimate = estimate
searches = [breed.Search(S, out + '.d', 1) for S in spaces]
def go(j):
    n, kind = j; chosen = []
    what = breed.Known('', parents[n][0], None) if kind == 'child' else random.Random(n).choice([10, 14, 18, 22, 26])
    if kind == 'child': what.loads = parents[n][1]
    for s in searches: chosen.append(s.make(kind, what, steps, random.Random(n)))
    if not all(chosen): return None
    same = graphs.text(chosen[0]) == graphs.text(chosen[1]); level = []
    for i, g in enumerate(chosen[:1 if same else 2]):
        l = graphs.build(EXES[1], g, steps, n, f'{out}.d/{kind}{n}{i}', 1); level.append(next_step.level(l) if l else None)
        if l: f.write(json.dumps(dict(words=g[0], a=[[*k[:2], k[2], v] for k, v in sorted(g[1].items())], loads=l, steps=steps * len(g[0]) // 10, how='paired burden')) + '\n'); f.flush()
    return dict(n=n, kind=kind, same=same, level=level * (2 if same else 1))
with ThreadPoolExecutor(jobs) as p, open(out + '.builds.jsonl', 'a') as f: R = [r for r in p.map(go, [(n, k) for n in range(len(parents)) for k in ('child', 'design')]) if r]
with open(out, 'w') as o: o.writelines(json.dumps(r) + '\n' for r in R)
for k in ('child', 'design'):
    x = [r for r in R if r['kind'] == k]; ok = np.array([r['level'] for r in x if None not in r['level']]); d = ok[:, 1] - ok[:, 0]
    print(speed, k, len(x), 'pairs, the same graph', sum(r['same'] for r in x), 'failed old/new', [sum(r['level'][i] is None for r in x) for i in (0, 1)], f'new - old {d.mean():+.2f} +- {d.std() / len(d) ** .5:.2f}; lighter {(d < -1e-9).sum()} heavier {(d > 1e-9).sum()}; lightest tenth old {np.quantile(ok[:, 0], .1):.2f} new {np.quantile(ok[:, 1], .1):.2f}', flush=True)
