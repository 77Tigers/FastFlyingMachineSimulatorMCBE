"""Builds the graphs with the lightest flyers of the database again with the new builder, from nothing: other graphs than before may be the best ones for it.

    python anew.py EXE SPEED TOP STEPS SEEDS JOBS MINUTES

One graph per shape, the lightest first. out/anew.jsonl has a line per build and is a log for `breed.py` and `builds.py add`; the same command goes on with it."""
import ctypes, hashlib, json, os, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x4000)
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, *4 * ['..']))
sys.path += [os.path.join(ROOT, 'tools'), os.path.join(ROOT, 'flyers/data')]
import builds, graphs, next_step

exe, speed = os.path.join(ROOT, 'target/release', sys.argv[1] + '.exe'), sys.argv[2]
top, steps, seeds, jobs = map(int, sys.argv[3:7])
end, lock = time.time() + 60 * float(sys.argv[7]), threading.Lock()
out = os.path.join(HERE, 'out', f'anew_{speed}'); log = os.path.join(out, 'log.jsonl'); os.makedirs(os.path.join(out, 'flyers'), exist_ok=True)
done = {(r['graph'], r['steps'], r['seed']) for r in graphs.rows_of(log)}
light = {}
for (words, arrows), loads, _ in builds.Builds().rows(float(speed)):
    if len(loads) == len(words):
        key = json.dumps([words, sorted([*k, n] for k, n in arrows.items())])
        light[key] = min(light.get(key, (99,)), (next_step.level(loads), words, arrows), key=lambda one: one[0])
found, shapes = [], set()
for level, words, arrows in sorted(light.values(), key=lambda one: one[0]):
    shape = builds.shape(words, arrows, len(words))
    if shape not in shapes:
        shapes.add(shape)
        found.append((level, (words, arrows)))
    if len(found) == top:
        break
print(f'{len(light)} graphs, the best {len(found)} have {found[0][0]:.2f} to {found[-1][0]:.2f}', flush=True)
best = [99]


def go(job):
    seed, (before, graph) = job
    name = hashlib.md5(graphs.text(graph).encode()).hexdigest()[:12]
    if (name, steps, seed) in done or time.time() > end:
        return
    began, file = time.time(), f'{name}_{steps}_{seed}'
    loads = graphs.build(exe, graph, steps, seed, os.path.join(out, 'flyers', file), 1)
    level = next_step.level(loads) if loads else 99
    row = dict(name='again', moves=graph[0][0].count('1'), cycle=len(graph[0][0]), size=len(graph[0]), seed=seed, steps=steps, loads=loads, seconds=round(time.time() - began, 2), graph=name, before=before, flyer=file + '.flyer' if loads else None, text=graphs.text(graph))
    with lock:
        with open(log, 'a') as f:
            f.write(json.dumps(row) + '\n')
        if level < best[0]:
            best[0] = level
            print(f'{(end - time.time()) / 60:.0f} min left: {level:.2f} (database {before:.2f})', *sorted(loads, reverse=True), file, flush=True)


with ThreadPoolExecutor(jobs) as pool:
    list(pool.map(go, [(s + 1, one) for s in range(seeds) for one in found]))
rows = graphs.rows_of(log)
print(len(rows), 'builds,', sum(1 for r in rows if r['loads'] and next_step.level(r['loads']) < r['before'] - 1e-9), 'lighter than anything the database has of that graph')
