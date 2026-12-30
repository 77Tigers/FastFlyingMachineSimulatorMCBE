"""How warm should the builder start from a flyer that is there already? heat.py EXE GRAPHS STEPS JOBS FIRST FROM-TO,.. HEAT..

HEAT is A,B: A / segments^B, at most 0.5 (2,1 is what the builder did; EXE has to read the variable HEAT). For every range of sizes GRAPHS light graphs of the database (2 to 3.33 bps) are built with 12,000 steps, and from there all heats go on with STEPS steps and the same seed. FIRST: the first seed, so that a second run has new flyers. out/heat.jsonl."""
import ctypes, json, os, random, subprocess, sys, threading
from concurrent.futures import ThreadPoolExecutor
ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x4000)
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, *4 * ['..']))
sys.path += [os.path.join(ROOT, 'tools'), os.path.join(ROOT, 'flyers/data')]
import builds, graphs, next_step

exe = os.path.join(ROOT, 'target/release', sys.argv[1] + '.exe'); many, steps, jobs, first = map(int, sys.argv[2:6])
ranges, heats = [tuple(map(int, r.split('-'))) for r in sys.argv[6].split(',')], sys.argv[7:]
out, lock = os.path.join(HERE, 'out', 'heat'), threading.Lock(); os.makedirs(out, exist_ok=True)
light = {}
for speed in 2.0, 2.5, 2.73, 3.0, 3.33:
    best = {}
    for (w, a), l, _ in builds.Builds().rows(speed):
        if len(l) == len(w):
            k = graphs.text((w, a)); best[k] = min(best.get(k, (99,)), (next_step.level(l), k, (w, a)), key=lambda x: x[0])
    for low, high in ranges:
        some = sorted((x for x in best.values() if low <= len(x[2][0]) <= high), key=lambda x: x[0])
        light.setdefault((low, high), []).append(some[:max(1, len(some) // 5)])


def go(job):
    size, number, heat, graph, start = job
    file = f'{start}_{heat}_{steps}'
    path = os.path.join(out, file)
    loads = build(graph, steps, number, path, os.path.join(out, start + '.flyer'), heat)
    return loads and next_step.level(loads)



def build(graph, steps, seed, path, old, heat):
    with open(path + '.t', 'w') as f:
        f.write(graphs.text(graph))
    said = subprocess.run([exe, 'build', '--timing', path + '.t', '--steps', str(steps * len(graph[0]) // 10), '--seed', str(seed), '--builders', '1', '-o', path + '.flyer', *(['--from', old] if old else [])], capture_output=True, text=True, env=dict(os.environ, HEAT=heat)).stdout
    os.remove(path + '.t')
    loads = graphs.loads_in(said) if '(0 problems)' in said else None
    with lock, open(out + '.jsonl', 'a') as f:
        f.write(json.dumps(dict(name='on' if old else 'again', heat=heat, moves=graph[0][0].count('1'), cycle=len(graph[0][0]), size=len(graph[0]), steps=steps, seed=seed, loads=loads, text=graphs.text(graph))) + '\n')
    return loads


rng = random.Random(first); cases = []
for size, speeds in light.items():
    pools = [s for s in speeds if s]
    cases += [(size, first + i, rng.choice(pools[i % len(pools)])[2]) for i in range(many)]
with ThreadPoolExecutor(jobs) as pool:
    name = lambda c: f'{c[0][0]}_{c[1]}'
    begun = list(pool.map(lambda c: build(c[2], 12000, c[1], os.path.join(out, name(c)), None, heats[0]), cases))
    cases = [(c, next_step.level(b)) for c, b in zip(cases, begun) if b]
    got = list(pool.map(go, [(*c[:2], h, c[2], name(c)) for c, _ in cases for h in heats]))
for size in light:
    rows = [(b, got[i * len(heats):(i + 1) * len(heats)]) for i, (c, b) in enumerate(cases) if c[0] == size]
    rows = [r for r in rows if None not in r[1]]
    for j, h in enumerate(heats[1:], 1):
        d = [r[1][j] - r[1][0] for r in rows]; m = sum(d) / len(d); e = (sum((x - m) ** 2 for x in d) / (len(d) - 1) / len(d)) ** .5
        print(f'{size[0]} to {size[1]} segments, {len(d)} flyers, {h} against {heats[0]}: {m:+.3f} +- {e:.3f}, lighter {sum(x < 0 for x in d)}, heavier {sum(x > 0 for x in d)}', flush=True)
