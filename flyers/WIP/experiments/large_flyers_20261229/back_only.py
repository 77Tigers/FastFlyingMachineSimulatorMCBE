"""Should the back get more of the work? back_only.py EXE FLYER BUILDS_JSON STEPS SEEDS JOBS DEPTH: goes on from finished builds (of where.py) with the same steps, either everywhere, or only in segments up to DEPTH pushes from the back while the others stay as they are (`fixed`). Lines go to out/back_only/log.jsonl."""
import concurrent.futures, json, os, subprocess, sys
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), *4 * ['..']); sys.path.append(os.path.join(ROOT, 'tools'))
import graphs, next_step
exe, flyer, builds, (steps, seeds, jobs, depth) = os.path.abspath(sys.argv[1]), sys.argv[2], json.load(open(sys.argv[3])), map(int, sys.argv[4:8])
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out', 'back_only'); os.makedirs(out, exist_ok=True)
base = sys.argv[3][:-5]; own = {s: graphs.look(exe, f'{base}_{s}.flyer') for s, _ in builds['rows']}  # a file numbers its segments in its own way
def front(graph):
    par = {v: s for v, k, s in graph[1] if k == 'push'}
    def deep(v, seen=()): return 0 if v not in par or v in seen else 1 + deep(par[v], (*seen, v))
    return [v for v in range(len(graph[0])) if deep(v) > depth]
def one(job):
    start, seed, how = job; path = f'{out}/{os.path.basename(base)}_{start}_{seed}_{how}'
    with open(path + '.t', 'w') as f: f.write(graphs.text(own[start][0]) + ('' if how == 'all' else ''.join(f'fixed {v}\n' for v in front(own[start][0]))))
    said = subprocess.run([exe, 'build', '--timing', path + '.t', '--from', f'{base}_{start}.flyer', '--steps', str(steps), '--seed', str(seed), '--builders', '1', '-o', path + '.flyer'], capture_output=True, text=True).stdout
    return dict(start=start, seed=seed, how=how, steps=steps, depth=depth, loads=graphs.loads_in(said) if '(0 problems)' in said else None)
level = lambda l: round(next_step.level(l), 2)
print('frozen:', {s: len(front(g)) for s, (g, _) in own.items()})
with concurrent.futures.ThreadPoolExecutor(jobs) as pool, open(f'{out}/log.jsonl', 'a') as f:
    rows = list(pool.map(one, [(s, k, h) for s, _ in builds['rows'] for k in range(seeds) for h in ('all', 'back')]))
    for r in rows: f.write(json.dumps(r) + '\n')
for s, l in builds['rows']: print(f'start {level(l)}:', *(f"{h} {sorted(level(r['loads']) for r in rows if r['start'] == s and r['how'] == h and r['loads'])}" for h in ('all', 'back')))
for h in ('all', 'back'):
    gain = [level(r['loads']) - level(dict(map(tuple, ((s, l) for s, l in builds['rows'])))[r['start']]) for r in rows if r['how'] == h and r['loads']]
    print(h, len(gain), 'builds; change: middle', round(sorted(gain)[len(gain) // 2], 2) if gain else None, 'best', min(gain, default=None))
