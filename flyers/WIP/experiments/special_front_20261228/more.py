"""Do large graphs gain more from more steps? more.py EXE OUT JOBS SEEDS LOG..: the lightest graph of every log, built from nothing with 12,000, 36,000 and 108,000 steps per 10 segments."""
import collections, json, os, sys, threading, time; from concurrent.futures import ThreadPoolExecutor
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), *4 * ['..']); sys.path.append(os.path.join(ROOT, 'tools'))
import breed, graphs, next_step
exe, out, jobs, seeds = os.path.abspath(sys.argv[1]), sys.argv[2], int(sys.argv[3]), int(sys.argv[4]); os.makedirs(out, exist_ok=True); lock = threading.Lock()
def one(job):
    steps, seed, log, text = job; graph = graphs.parse(text); began = time.time(); name = f'{breed.name_of(graph)}_{steps}_{seed}'
    loads = graphs.build(exe, graph, steps, seed, f'{out}/{name}', builders=1)
    with lock, open(f'{out}/log.jsonl', 'a') as f: f.write(json.dumps(dict(name='more', of=log, graph=breed.name_of(graph), text=text, steps=steps, seed=seed, loads=loads, size=len(graph[0]), moves=4, cycle=12, seconds=round(time.time() - began, 1), flyer=name + '.flyer')) + '\n')
best = {log: min((r for r in graphs.rows_of(log) if r['loads']), key=lambda r: next_step.level(r['loads']))['text'] for log in sys.argv[5:]}
with ThreadPoolExecutor(jobs) as pool: list(pool.map(one, [(s, seed, log, t) for s in (12000, 36000, 108000) for seed in range(1, seeds + 1) for log, t in best.items()]))
rows = collections.defaultdict(list)
for r in graphs.rows_of(f'{out}/log.jsonl'): rows[r['of'], r['size'], r['steps']].append(next_step.level(r['loads']) if r['loads'] else 99)
for k, ys in sorted(rows.items()): print(*k, *(f'{y:.2f}' for y in sorted(ys)))
