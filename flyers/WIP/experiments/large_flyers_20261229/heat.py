"""Is the builder too hot for large flyers? heat.py EXE STEPS SEEDS JOBS HEATS FLYER..: builds the graphs of flyers from nothing at several starting heats (EXE reads it from the variable HEAT; 0.1 is what the builder has). Lines go to out/heat/log.jsonl."""
import concurrent.futures, json, os, sys, time
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), *4 * ['..']); sys.path.append(os.path.join(ROOT, 'tools'))
import graphs, next_step, subprocess
exe, steps, seeds, jobs = os.path.abspath(sys.argv[1]), *map(int, sys.argv[2:5]); heats = sys.argv[5].split(',')
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out', 'heat'); os.makedirs(out, exist_ok=True)
known = {f: graphs.look(exe, f) for f in sys.argv[6:]}
def one(job):
    f, seed, heat = job; (graph, old), path = known[f], f'{out}/{os.path.basename(f)[:-6]}_{heat}_{steps}_{seed}'; began = time.time()
    with open(path + '.t', 'w') as t: t.write(graphs.text(graph))
    said = subprocess.run([exe, 'build', '--timing', path + '.t', '--steps', str(steps * len(old) // 10), '--seed', str(seed), '--builders', '1', '-o', path + '.flyer'], capture_output=True, text=True, env=dict(os.environ, HEAT=heat)).stdout
    return dict(flyer=os.path.basename(f), size=len(old), old=old, heat=float(heat), steps=steps, seed=seed, loads=graphs.loads_in(said) if '(0 problems)' in said else None, seconds=round(time.time() - began, 1), text=graphs.text(graph))
with concurrent.futures.ThreadPoolExecutor(jobs) as pool, open(f'{out}/log.jsonl', 'a') as log:
    for r in pool.map(one, [(f, s, h) for s in range(seeds) for f in known for h in heats]): log.write(json.dumps(r) + '\n'); log.flush()
rows = [r for r in graphs.rows_of(f'{out}/log.jsonl') if r['steps'] == steps]
for f in known:
    name = os.path.basename(f); print(name, len(known[f][1]), 'segments, exists:', round(next_step.level(known[f][1]), 2))
    for h in heats:
        y = sorted(round(next_step.level(r['loads']), 2) for r in rows if r['flyer'] == name and r['heat'] == float(h) and r['loads'])
        if y: print(f'   heat {h}: middle {y[len(y) // 2]}, lightest {y[0]}, {len(y)} builds', y)
