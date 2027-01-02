"""Goes on from the blocks of flyers with the old and the new builder, same steps and seeds: does a new trick save the blocks that are missing?

    python onward.py OLD NEW STEPS SEEDS JOBS FLYER..

out/onward.jsonl has a line per build, out/onward/ the flyers."""
import ctypes, json, os, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x4000)
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, *4 * ['..']); sys.path.append(os.path.join(ROOT, 'tools'))
import graphs, next_step

two, steps, seeds, jobs, flyers = sys.argv[1:3], int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5]), sys.argv[6:]
out = os.path.join(HERE, 'out', 'onward'); os.makedirs(out, exist_ok=True); lock = threading.Lock()
exe = lambda name: os.path.join(ROOT, 'target/release', name + '.exe')
starts = [(f, *graphs.look(exe(two[1]), f)) for f in flyers]


def go(job):
    seed, (flyer, graph, before), name = job
    file, began = f'{os.path.basename(flyer)[:-6]}_{name}_{steps}_{seed}', time.time()
    loads = graphs.build(exe(name), graph, steps, seed, os.path.join(out, file), 1, old=flyer)
    row = dict(name='on', parent=os.path.basename(flyer), exe=name, steps=steps, seed=seed, before=next_step.level(before), level=loads and next_step.level(loads), loads=loads, seconds=round(time.time() - began), flyer=file + '.flyer', text=graphs.text(graph))
    with lock, open(out + '.jsonl', 'a') as f:
        f.write(json.dumps(row) + '\n')
    return row


with ThreadPoolExecutor(jobs) as pool:
    rows = list(pool.map(go, [(seed + 1, start, name) for seed in range(seeds) for start in starts for name in two]))
for flyer, graph, before in starts:
    print(f'{os.path.basename(flyer):50} {len(graph[0])} segments, {next_step.level(before):.2f}', *(f"| {name} " + ' '.join('none' if r['level'] is None else f"{r['level']:.2f}" for r in rows if r['parent'] == os.path.basename(flyer) and r['exe'] == name) for name in two))
