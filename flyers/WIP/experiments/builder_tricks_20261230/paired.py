"""Which number chooses the better graphs? From the same 300 new graphs every number takes its best one, and that is built, with the same steps and seed.

    python paired.py EXE SPEED:MOVES/CYCLE CASES STEPS JOBS

Half of the cases are changed copies of one light graph of the database, half designs. out/paired.jsonl has all builds. No difference where two numbers take the same graph."""
import ctypes, json, os, random, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
import numpy as np
ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x4000)
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, *4 * ['..']))
sys.path += [os.path.join(ROOT, 'tools'), os.path.join(ROOT, 'flyers/data')]
import builds, graphs, next_step

LOOKS = 300
NUMBERS = {  # what is added to the load: strain, second pull, redstone
    'burden': (0.72, 1.25, 0), 'strain': (0.63, 0, 0), 'three': (0.63, -1.34, -1.07)}
exe, (speed, t), cases, steps, jobs = os.path.join(ROOT, 'target/release', sys.argv[1] + '.exe'), sys.argv[2].split(':'), *map(int, sys.argv[3:6])
space, out, lock = graphs.Space(exe, *map(int, t.split('/'))), os.path.join(HERE, 'out', 'paired'), threading.Lock()
os.makedirs(out, exist_ok=True)
light = {}
for graph, loads, _ in builds.Builds().rows(float(speed)):
    if len(loads) == len(graph[0]) > 4:
        key = graphs.text(graph)
        light[key] = min(light.get(key, (99,)), (next_step.level(loads), graph, loads), key=lambda one: one[0])
light = sorted(light.values(), key=lambda one: one[0])[:max(150, len(light) // 20)]


def numbers(graph):
    said = graphs.estimate(exe, graph)
    if not said or 'text' not in said['timing']:
        return None
    n = len(graph[0]); torn, pulls = np.zeros(n), np.zeros(n)
    for ((v, kind, s), m), strain in zip(sorted(graph[1].items()), said['strain']):
        torn[v] += strain; torn[s] += strain; pulls[v] += m * (kind == 'pull')
    red = np.array([p['redstone'] for p in said['parts']])
    return {name: float(np.log(np.sum(1.75 ** (said['loads'] + a * np.sqrt(torn) + b * (pulls > 1) + c * red))) / np.log(1.75)) for name, (a, b, c) in NUMBERS.items()}


def go(case):
    rng = random.Random(f'{speed}{case}'); looks, tries, inner = {}, 0, None
    while case % 2 and not inner:
        _, graph, loads = rng.choice(light); inner = space.inner(graph)
    size = rng.randrange(8, 26)
    while len(looks) < LOOKS and tries < 6 * LOOKS:
        tries += 1
        one = space.child(inner, rng, loads) if case % 2 else (space.design(size, rng) or [None])[0]
        new = one and space.graph(one)
        if new and graphs.whole(new) and graphs.text(new) not in looks and (said := numbers(new)):
            looks[graphs.text(new)] = said
    if not looks:
        return None
    levels, took = {}, {name: min(looks, key=lambda g: looks[g][name]) for name in NUMBERS}
    for g in set(took.values()):
        loads = graphs.build(exe, graphs.parse(g), steps, 1, os.path.join(out, f'{speed}_{case}_{abs(hash(g))}'), 1)
        levels[g] = next_step.level(loads) if loads else None
        with lock, open(out + '.jsonl', 'a') as f:
            f.write(json.dumps(dict(speed=speed, case=case, kind='changes' if case % 2 else 'designs', steps=steps, loads=loads, took=[n for n in took if took[n] == g], numbers=looks[g], text=g)) + '\n')
    return case, {name: levels[g] for name, g in took.items()}


with ThreadPoolExecutor(jobs) as pool:
    rows = [r for r in pool.map(go, range(cases)) if r and None not in r[1].values()]
for kind in (1, 0):
    some = [r[1] for r in rows if r[0] % 2 == kind]
    for name in list(NUMBERS)[1:]:
        d = np.array([r[name] - r['burden'] for r in some])
        print(f"{speed} {'changes' if kind else 'designs'}: {name} - burden {d.mean():+.3f} +- {d.std() / len(d) ** .5:.3f} ({len(d)} cases, {(d != 0).sum()} with another graph)", flush=True)
