"""Changes of breed.py against steps forward or sideways, from the same light parents, chosen by burden in the same time and built with the same steps and seeds: paired_steps.py OUT MOVES/CYCLE PARENTS STEPS JOBS. SEED, KINDS=beside,to,new,gets (which steps)."""
import json, math, os, random, sys, time
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import forward, graphs, law, next_step
sys.path.append(os.path.join(forward.ROOT, 'flyers', 'data')); import builds
out, speed, many, steps, jobs = sys.argv[1], sys.argv[2], *map(int, sys.argv[3:6]); m, c = map(int, speed.split('/')); S = graphs.Space(forward.EXE, m, c); B = builds.Builds(); best = {}; L = law.Law(forward.EXE, m, c); kinds = os.environ.get('KINDS', 'beside,to,new,gets').split(',')
for (w, a), l, _ in B.rows(round(10 * m / c, 2)):
    if len(l) == len(w): k = json.dumps([w, sorted([v, kind, s, n] for (v, kind, s), n in a.items())]); best[k] = min(best.get(k, (99,)), (next_step.level(l), l, w, a), key=lambda x: x[0])
rng = random.Random(int(os.environ.get('SEED', 7))); light = sorted(best.values(), key=lambda x: x[0])[:max(150, len(best) // 20)]; parents = [(i, l, y) for y, l, w, a in rng.sample(light, len(light)) if (i := S.inner((w, a)))][:many]; os.makedirs(out + '.d', exist_ok=True)
OTHER = os.environ.get('OTHER', 'law')
def pick(n, which):
    i, l, y = parents[n]; r = random.Random(n); end = time.time() + .25 * (1.5 + 8 * steps * len(i[0]) / 1e6); pick = (math.inf, None, None); seen = set()
    if which == 'steps': new = [s for s in forward.steps(S, i, l) if s[0].split(' x ')[-1].split(':')[0] in kinds]; r.shuffle(new)
    else: new = ((which, g) for g in ((L if which == 'law' else S).child(i, r, l) for _ in range(300)) if g)
    for how, g in new:
        T = graphs.text(S.graph(g))
        if T in seen or not graphs.whole(S.graph(g)): continue
        seen.add(T); e = graphs.estimate(forward.EXE, S.graph(g))
        if e and e['burden'] < pick[0]: pick = (e['burden'], g, how)
        if time.time() > end: break
    return pick
def go(j):
    n, which = j; b, g, how = pick(n, which)
    if g is None: return dict(n=n, which=which, level=None)
    G = S.graph(g); l = graphs.build(forward.EXE, G, steps, n, f'{out}.d/{n}_{which}', 1); return dict(n=n, which=which, how=how, burden=b, parent=parents[n][2], level=next_step.level(l) if l else None, loads=l, words=G[0], a=[[v, k, s, x] for (v, k, s), x in sorted(G[1].items())], steps=steps * len(G[0]) // 10)
with ThreadPoolExecutor(jobs) as p, open(out + '.jsonl', 'w') as f: R = [r for r in p.map(go, [(n, w) for n in range(len(parents)) for w in ('random', OTHER)]) if f.write(json.dumps(r) + '\n')]
by = {(r['n'], r['which']): r['level'] for r in R}; d = np.array([by[n, OTHER] - by[n, 'random'] for n in range(len(parents)) if by[n, OTHER] and by[n, 'random']]); y = lambda w: np.array([by[n, w] - parents[n][2] for n in range(len(parents)) if by[n, w]])
print(f'{speed} {len(d)} pairs, {OTHER} - random {d.mean():+.2f} +- {d.std() / len(d) ** .5:.2f}, lighter {(d < -1e-9).sum()} heavier {(d > 1e-9).sum()}; heavier than the parent: random {y("random").mean():+.2f}, {OTHER} {y(OTHER).mean():+.2f}; lightest tenth against the parent: {np.quantile(y("random"), .1):+.2f} {np.quantile(y(OTHER), .1):+.2f}; nothing found {sum(by[n, OTHER] is None for n in range(len(parents)))}')
