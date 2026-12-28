"""Whole flyers of two ladders whose segments near the back get 2 pushes and 2 pulls instead of 3 and 1, so that pulls are passed back from neighbour to neighbour: middle.py EXE OUT STEPS SEEDS JOBS LENGTHS DEPTHS. DEPTHS: so many segments after the back are of that kind, the others get 3 pushes, the last one 4. The 2 pulls: every pair out of the next two segments of the own ladder and the same and the next one of the other. Lines go to OUT/log.jsonl."""
import concurrent.futures, itertools, json, os, sys
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import backs_help
from backs_help import graphs, next_step, turned
exe, out, steps, seeds, jobs = os.path.abspath(sys.argv[1]), sys.argv[2], *map(int, sys.argv[3:6]); os.makedirs(out, exist_ok=True)
NEAR = {'own next': (0, 1), 'own second': (0, 2), 'other same': (1, 0), 'other next': (1, 1)}


def flyer(long, depth, pulls, fourth):
    back, made = ('101010100000', '100000101010'), {}
    for b in (0, 1):
        at = lambda c, i: (b + c) % 2 * long + i
        for c, i in ((0, 1), (0, 2), (1, 1), fourth): made[at(0, 0), 'pull', at(c, i)] = 1
        for i in range(1, long):
            two = i <= depth and all(i + NEAR[p][1] < long for p in pulls)
            some = [NEAR[p] for p in pulls] if two else [(0, 1)] if i + 1 < long else []
            made[at(0, i), 'push', at(0, i - 1)] = 4 - len(some)
            for c, more in some: made[at(0, i), 'pull', at(c, i + more)] = 1
    return [turned(back[b], 4 * i) for b in (0, 1) for i in range(long)], made


space, todo = graphs.Space(exe, 4, 12), []
for long, depth in itertools.product(*(map(int, a.split(',')) for a in sys.argv[6:8])):
    for pulls in itertools.combinations(NEAR, 2):
        for fourth in ((1, 3), (1, 0)):
            g = flyer(long, depth, pulls, fourth)
            if space.inner(g): todo += [((long, depth, pulls, fourth[1]), g, s) for s in [2, 3, 10, 5, 11, 7][:seeds]]
print(len(todo), 'builds,', sorted({t[0][2] for t in todo}), flush=True)


def one(job):
    key, g, seed = job; name = '_'.join(map(str, (key[0], key[1], *(p.replace(' ', '') for p in key[2]), key[3], seed)))
    return dict(name='middle', moves=4, cycle=12, size=len(g[0]), seed=seed, steps=steps, loads=graphs.build(exe, g, steps, seed, f'{out}/{name}', builders=1), key=key, flyer=name + '.flyer', text=graphs.text(g))


best = {}
with concurrent.futures.ThreadPoolExecutor(jobs) as pool, open(f'{out}/log.jsonl', 'a') as f:
    for r in pool.map(one, todo):
        f.write(json.dumps(r) + '\n'); f.flush()
        if r['loads']: best.setdefault(r['key'], []).append((next_step.level(r['loads']), r['loads']))
for key, all in sorted(best.items(), key=lambda b: min(b[1])[0])[:14]:
    y, loads = min(all); print(f'{y:.2f}', key, [round(a, 2) for a, _ in all], loads)
