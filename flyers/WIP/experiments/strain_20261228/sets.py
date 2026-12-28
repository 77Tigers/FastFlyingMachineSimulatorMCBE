"""Whole sets to choose from, all built, so that any rule can be tested on them: sets.py OUT.jsonl MOVES/CYCLE PARENTS EACH STEPS JOBS [design]
Per light graph of the database EACH changed copies as breed.py makes them (or EACH designs of one size); per graph all that the estimate says, and the level of one build."""
import json, os, random, sys; from concurrent.futures import ThreadPoolExecutor; import numpy as np
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), *4 * ['..']); sys.path += [os.path.join(ROOT, 'tools'), os.path.join(ROOT, 'flyers/data')]; import builds, graphs, next_step
EXE = os.path.join(ROOT, 'target/release/gc-plain.exe'); out, speed, many, each, steps, jobs = sys.argv[1], sys.argv[2], *map(int, sys.argv[3:7]); design = sys.argv[7:] == ['design']; m, c = map(int, speed.split('/')); S = graphs.Space(EXE, m, c); B = builds.Builds(); best = {}
for (w, a), l, _ in B.rows(round(10 * m / c, 2)): k = json.dumps([w, sorted(map(list, ((v, kind, s, n) for (v, kind, s), n in a.items())))]); best[k] = min(best.get(k, (99,)), (next_step.level(l), l, w, a), key=lambda x: x[0])
rng = random.Random(5); light = sorted(best.values(), key=lambda x: x[0])[:max(200, len(best) // 15)]; parents = [(i, l, y) for y, l, w, a in rng.sample(light, len(light)) if (i := S.inner((w, a))) and len(l) == len(w)][:many]; os.makedirs(out + '.d', exist_ok=True); todo = []
for n in range(many if design else len(parents)):
    seen = set(); size = rng.choice([10, 13, 16, 20, 25])
    for _ in range(3000):
        x = (S.design(size, rng) or [None])[0] if design else S.child(parents[n][0], rng, parents[n][1])
        if not x: continue
        g = S.graph(x); T = graphs.text(g)
        if T not in seen and graphs.whole(g): seen.add(T); todo.append((n, None if design else parents[n][2], g))
        if len(seen) == each: break
def go(j):
    i, (n, parent, g) = j; e = graphs.estimate(EXE, g); l = graphs.build(EXE, g, steps, i, f'{out}.d/{i}', 1); os.path.exists(f'{out}.d/{i}.flyer') and os.remove(f'{out}.d/{i}.flyer')
    return e and dict(set=n, parent=parent, text=graphs.text(g), said=e['loads'], strain=e['strain'], burden=e['burden'], loads=l, level=next_step.level(l) if l else None)
with ThreadPoolExecutor(jobs) as p, open(out, 'w') as f: R = [r for r in p.map(go, enumerate(todo)) if r and f.write(json.dumps(r) + '\n') and not f.flush()]
print(out, len(R), 'graphs in', len({r['set'] for r in R}), 'sets, not built', sum(r['level'] is None for r in R), flush=True)
