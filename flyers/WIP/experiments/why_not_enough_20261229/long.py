"""One long build from nothing per graph: long.py EXE FACTOR SEED SPEED:COUNT.. : of the database of builds (flyers/data/builds.py) the COUNT graphs of that speed with the lowest level, one per shape, or `GRAPH.t` files; FACTOR times the usual steps, 8 builders, two at a time. Flyers go to out/long/, lines to out/long.jsonl (readable for builds.py)."""
import concurrent.futures, json, os, subprocess, sys, time
import compare, graphs, next_step
sys.path.append(os.path.join(compare.ROOT, 'flyers', 'data')); import builds
exe, factor, seed = os.path.abspath(sys.argv[1]), float(sys.argv[2]), int(sys.argv[3]); here = f'{compare.HERE}/out/long'; os.makedirs(here, exist_ok=True)
jobs = []
for what in sys.argv[4:]:
    if what.endswith('.t'): jobs.append((os.path.basename(what)[:-2], what, None)); continue
    speed, count = what.split(':'); best = {}
    for gid, shape, w, a, l in builds.Builds().db.execute("select graphs.id, shape, words, arrows, loads from builds join graphs on graphs.id = graph where words != '' and abs(speed - ?) < .006", (float(speed),)):
        y = next_step.level(json.loads(l))
        if shape not in best or y < best[shape][0]: best[shape] = (y, gid, w, a)
    for y, gid, w, a in sorted(best.values())[:int(count)]:
        path = f'{here}/{speed}_{gid}.t'; open(path, 'w', newline='\n').write(graphs.text((w.split(), {(v, k, s): m for v, k, s, m in json.loads(a)}))); jobs.append((f'{speed}_{gid}', path, y))
def one(job):
    name, path, before = job; text = open(path).read(); words = [l.split()[1] for l in text.splitlines() if l.startswith('word')]; steps = int(factor * 4_000_000 / (40 + sum(w.count('1') for w in words))); out = f'{here}/{name}_{factor:g}_{seed}.flyer'; began = time.time()
    said = subprocess.run([exe, 'build', '--timing', path, '--steps', str(steps), '--seed', str(seed), '-o', out], capture_output=True, text=True, env=dict(os.environ, SPOT='1000', HEAT=os.environ.get('HEAT', '0.05'))).stdout
    loads = graphs.loads_in(said) if '(0 problems)' in said else None
    return dict(name=name, text=text, how=f'long {factor:g}', steps=steps, seed=seed, before=before, loads=loads, level=next_step.level(loads) if loads else None, seconds=round(time.time() - began, 1))
print(len(jobs), 'graphs', flush=True)
with concurrent.futures.ThreadPoolExecutor(2) as pool, open(f'{compare.HERE}/out/long.jsonl', 'a') as log:
    for r in pool.map(one, jobs): log.write(json.dumps(r) + '\n'); log.flush(); print(r['name'], len(r['loads'] or []), 'segments, before', r['before'] and round(r['before'], 2), 'now', r['level'] and round(r['level'], 2), 'PL', max(r['loads'] or [0]), r['seconds'], 's', flush=True)
