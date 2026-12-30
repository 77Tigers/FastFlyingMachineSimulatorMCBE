"""Do large graphs do better with the repaired start? large.py OLD NEW SPEED GRAPHS STEPS SEEDS JOBS MIN_SEGMENTS

The lightest graphs of the database with at least so many segments, one per shape, built from nothing by both. out/large.jsonl, out/large/."""
import ctypes, json, os, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x4000)
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, *4 * ['..'])); sys.path += [os.path.join(ROOT, 'tools'), os.path.join(ROOT, 'flyers/data')]
import builds, graphs, next_step
exes, speed = sys.argv[1:3], sys.argv[3]; many, steps, seeds, jobs, least = map(int, sys.argv[4:9])
out, lock, best = os.path.join(HERE, 'out', 'large'), threading.Lock(), {}; os.makedirs(out, exist_ok=True)
for (words, arrows), loads, _ in builds.Builds().rows(float(speed)):
    if least <= len(loads) == len(words):
        key = builds.shape(words, arrows, len(words)); best[key] = min(best.get(key, (99,)), (next_step.level(loads), len(loads), (words, arrows)), key=lambda x: x[0])
found = sorted(best.values(), key=lambda x: x[0])[:many]; print(len(best), 'graphs', flush=True)


def go(job):
    i, seed, e = job; graph, file, began = found[i][2], f'{speed}_{least}_{i}_{e}_{steps}_{seed}', time.time()
    loads = graphs.build(os.path.join(ROOT, 'target/release', e + '.exe'), graph, steps, seed, os.path.join(out, file), 1)
    with lock, open(out + '.jsonl', 'a') as f:
        f.write(json.dumps(dict(name='again', exe=e, moves=graph[0][0].count('1'), cycle=len(graph[0][0]), size=len(graph[0]), steps=steps, seed=seed, loads=loads, seconds=round(time.time() - began), flyer=file + '.flyer', text=graphs.text(graph))) + '\n')
    return next_step.level(loads) if loads else 99


with ThreadPoolExecutor(jobs) as pool:
    got = list(pool.map(go, [(i, s + 1, e) for i in range(len(found)) for s in range(seeds) for e in exes]))
for i, (before, size, _) in enumerate(found):
    mine = got[i * seeds * len(exes):(i + 1) * seeds * len(exes)]
    print(f'{size} segments, database {before:.2f};', '; '.join(f'{e} ' + ' '.join(f'{y:.2f}' for y in sorted(mine[k::len(exes)])) for k, e in enumerate(exes)), flush=True)
