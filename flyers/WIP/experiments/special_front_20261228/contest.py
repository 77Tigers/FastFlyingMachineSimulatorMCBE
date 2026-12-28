"""Builds the lightest graphs of logs of fronts.py, and any .t files, with many steps and equal chances: contest.py EXE OUT STEPS SEEDS JOBS PER_LOG LOG|FILE.t.. ; appends to OUT/log.jsonl."""
import json, os, subprocess, sys, threading; from concurrent.futures import ThreadPoolExecutor
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), *4 * ['..']); sys.path.append(os.path.join(ROOT, 'tools')); sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import breed, fronts, graphs, next_step
exe, out, steps, seeds, jobs, per = os.path.abspath(sys.argv[1]), sys.argv[2], *map(int, sys.argv[3:7]); os.makedirs(out, exist_ok=True)
texts = []
for path in sys.argv[7:]:
    if path.endswith('.t'): texts.append(graphs.text(graphs.parse(open(path).read()))); continue
    best = {}
    for r in graphs.rows_of(path):
        if r['loads']: best[r['text']] = min(best.get(r['text'], 99), next_step.level(r['loads']))
    texts += sorted(best, key=best.get)[:per]
lock = threading.Lock()
def one(job):
    text, seed = job; graph = graphs.parse(text); name = breed.name_of(graph)
    loads = fronts.build(exe, graph, steps, seed, f'{out}/{name}_{seed}')
    with lock, open(f'{out}/log.jsonl', 'a') as log: log.write(json.dumps(dict(name='contest', graph=name, text=text, steps=steps, seed=seed, loads=loads, size=len(graph[0]), moves=4, cycle=12)) + '\n')
with ThreadPoolExecutor(jobs) as pool: list(pool.map(one, [(t, s) for s in range(1, seeds + 1) for t in dict.fromkeys(texts)]))
