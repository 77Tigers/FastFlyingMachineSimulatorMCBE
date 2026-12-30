"""Builds one graph (of a flyer or .t) for long with several programs and seeds: python deep.py FILE STEPS SEEDS JOBS EXE.. ; out/deep.jsonl, out/deep/."""
import ctypes, json, os, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x4000)
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, *4 * ['..'])); sys.path.append(os.path.join(ROOT, 'tools'))
import graphs, next_step
file, steps, seeds, jobs, exes = sys.argv[1], *map(int, sys.argv[2:5]), sys.argv[5:]
exe = lambda name: os.path.join(ROOT, 'target/release', name + '.exe')
graph = graphs.parse(open(file).read()) if file.endswith('.t') else graphs.look(exe(exes[-1]), file)[0]
out, lock, name = os.path.join(HERE, 'out', 'deep'), threading.Lock(), os.path.splitext(os.path.basename(file))[0]; os.makedirs(out, exist_ok=True)
def go(job):
    seed, e = job; began = time.time(); flyer = f'{name}_{e}_{steps}_{seed}'
    loads = graphs.build(exe(e), graph, steps, seed, os.path.join(out, flyer), 1)
    level = next_step.level(loads) if loads else 99
    with lock, open(out + '.jsonl', 'a') as f:
        f.write(json.dumps(dict(name='again', exe=e, moves=graph[0][0].count('1'), cycle=len(graph[0][0]), size=len(graph[0]), steps=steps, seed=seed, loads=loads, seconds=round(time.time() - began), flyer=flyer + '.flyer', text=graphs.text(graph))) + '\n')
    return e, round(level, 2)
with ThreadPoolExecutor(jobs) as pool:
    rows = list(pool.map(go, [(s + 1, e) for s in range(seeds) for e in exes]))
for e in exes:
    print(name, steps, e, *sorted(l for n, l in rows if n == e))
