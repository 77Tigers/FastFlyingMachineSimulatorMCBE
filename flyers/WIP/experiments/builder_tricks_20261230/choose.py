"""Who chooses the better graphs: the estimate or very short builds? Builds many different graphs, good and bad ones, each shortly and then for long, so that every way to choose can be tested on them afterwards (chosen.py), and the estimate can learn from them.

    python choose.py EXE JOBS MINUTES [bumps] [SPEED:MOVES/CYCLE ..]

A case is one situation of a search: new designs of one size, or changed copies of one light graph; 20 graphs each, taken at random and not by `burden`. out/choose.jsonl has a line per build; the same command goes on with it. With `bumps`: cases of changed copies in which a segment is pushed without a piston, half of them the ones with the least `burden` of 200. The cases take turns, so what is there is always spread over all of them."""
import ctypes, hashlib, json, os, random, subprocess, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x4000)
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, *4 * ['..'])
sys.path += [os.path.join(ROOT, 'tools'), os.path.join(ROOT, 'flyers/data')]
import builds, graphs, next_step

EACH, CASES, STEPS = 20, 12, (400, 1300, 4000, 24000)
bumps = 'bumps' in sys.argv; sys.argv = [a for a in sys.argv if a != 'bumps']
exe, jobs, end = os.path.join(ROOT, 'target/release', sys.argv[1] + '.exe'), int(sys.argv[2]), time.time() + 60 * float(sys.argv[3])
out = os.path.join(HERE, 'out', 'choose'); log = out + '.jsonl'; os.makedirs(out, exist_ok=True)
done = {(r['case'], r['number'], r['steps']) for r in graphs.rows_of(log)}
lock, B = threading.Lock(), builds.Builds()


def cases(speed, moves, cycle):
    """[(name of the case, parent or None, [graph])]"""
    file = os.path.join(out, f'cases_{speed}{"_bumps" * bumps}.json')
    if os.path.exists(file):
        return [(name, parent, [graphs.parse(t) for t in texts]) for name, parent, texts in json.load(open(file))]
    space, rng, light, found = graphs.Space(exe, moves, cycle), random.Random(5), {}, []
    for graph, loads, _ in B.rows(float(speed)):
        if len(loads) == len(graph[0]) and len(graph[0]) > 3:
            key = graphs.text(graph)
            light[key] = min(light.get(key, (99,)), (next_step.level(loads), graph, loads), key=lambda one: one[0])
    light = sorted(light.values(), key=lambda one: one[0])[:len(light) // 10]
    for k in range(CASES if not bumps else 0):
        got, parent, tries = {}, None, 0
        while len(got) < EACH:
            if tries % 2000 == 0:
                size, inner = rng.randrange(6, 27), None
                while k % 2 and not inner:
                    level, graph, loads = rng.choice(light)
                    inner = space.inner(graph)
                    parent = graphs.text(graph)
                got = {}
            tries += 1
            one = space.child(inner, rng, loads) if k % 2 else (space.design(size, rng) or [None])[0]
            graph = one and space.graph(one)
            if graph and graphs.whole(graph) and graphs.text(graph) != parent:
                got[graphs.text(graph)] = graph
        found.append((f'{speed}_{k}', parent, list(got)))
    for k in range(4 if bumps else 0):
        inner = None
        while not inner:
            level, graph, loads = rng.choice(light)
            inner = space.inner(graph)
        got = {}
        while len(got) < 200:
            one = space.child(inner, rng, loads)
            if one and any(kind == 'push' and t not in space.by['push'][one[0][s], one[0][v]] for (v, t), (kind, s) in one[1].items()) and graphs.whole(new := space.graph(one)):
                said = graphs.estimate(exe, new)
                if said and 'text' in said['timing']:
                    got[graphs.text(new)] = said['burden']
        best = sorted(got, key=got.get)
        found.append((f'{speed}_bump{k}', graphs.text(graph), best[:EACH // 2] + rng.sample(best[EACH // 2:], EACH - EACH // 2)))
    json.dump(found, open(file, 'w'))
    return cases(speed, moves, cycle)


def go(job):
    name, parent, number, graph = job
    said = graphs.estimate(exe, graph)
    for steps in STEPS:
        if (name, number, steps) in done or time.time() > end:
            continue
        began = time.time()
        try:
            loads = graphs.build(exe, graph, steps, 1, os.path.join(out, f'{name}_{number}_{steps}'), 1, seconds=1500)
        except subprocess.TimeoutExpired:
            loads = None
        row = dict(case=name, number=number, steps=steps, loads=loads, seconds=round(time.time() - began, 2), burden=said and said['burden'], pl=said and said['pl'], parent=parent and hashlib.md5(parent.encode()).hexdigest()[:12], text=graphs.text(graph))
        with lock, open(log, 'a') as f:
            f.write(json.dumps(row) + '\n')


found = [cases(s.split(':')[0], *map(int, s.split(':')[1].split('/'))) for s in sys.argv[4:] or ['3.33:4/12', '3.0:3/10', '2.5:2/8']]
print('cases', [(name, len(gs), len(gs[0][0])) for f in found for name, _, gs in f], flush=True)
todo = [(name, parent, n, gs[n]) for n in range(EACH) for k in range(len(found[0])) for f in found for name, parent, gs in [f[k]]]
with ThreadPoolExecutor(jobs) as pool:
    list(pool.map(go, todo))
print(len(graphs.rows_of(log)), 'builds')
