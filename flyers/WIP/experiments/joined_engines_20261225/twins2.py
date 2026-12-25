"""Grows the twins of an engine for longer, then lets the explorer polish the best with the same graph: twins2.py EXE FLYER OUT STEPS SEEDS POLISH_SECONDS TOP
Twins: for every arrow of the engine all its moves come from the twin, or 1 of them (as in twins.py). First 2 seeds of a quarter of the steps for each, the better half goes on. Goes on where it stopped."""
import json, os, re, statistics as st, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
import grow
exe, flyer, out, steps, seeds, polish, top = os.path.abspath(sys.argv[1]), sys.argv[2], sys.argv[3], *map(int, sys.argv[4:8]); os.makedirs(out, exist_ok=True); log = os.path.join(out, 'log.jsonl')
starts, jobs = grow.read(exe, flyer); graphs = {}
for v, j in enumerate(jobs):
    for a, m in j.items():
        for k in sorted({m, 1}):
            new = [dict(x) for x in jobs]; new[v][a] -= k; new[v] = {x: c for x, c in new[v].items() if c}; new[v][a[0], a[1], 1] = k
            if grow.good((starts, new)): graphs[f'{a[1]}{">" if a[0] == "push" else "<"}{v}_{k}of{m}'] = (starts, new)
rows = [json.loads(l) for l in open(log)] if os.path.exists(log) else []; done = {(r['graph'], r['steps'], r['seed']): r for r in rows}; over = lambda l: sum(max(0, x - 14) for x in l)
def build(job):
    name, much, seed = job
    if job in done: return
    path = os.path.join(out, re.sub(r'\W', lambda c: 'p' if c[0] == '>' else 'q', name)); open(f'{path}_{much}_{seed}.t', 'w').write(grow.text(graphs[name])); f = f'{path}_{much}_{seed}.flyer'
    said = subprocess.run([exe, 'build', '--timing', f'{path}_{much}_{seed}.t', '--steps', str(much), '--seed', str(seed), '-o', f], capture_output=True, text=True).stdout; m = re.search(r'loads \[(.*?)\]', said)
    os.remove(f'{path}_{much}_{seed}.t'); done[job] = dict(graph=name, steps=much, seed=seed, file=f, loads=[int(x) for x in m[1].split(',')] if m and '(0 problems)' in said else None); open(log, 'a').write(json.dumps(done[job]) + '\n')
def runs(jobs):
    with ThreadPoolExecutor(2) as pool: list(pool.map(build, jobs))
mean = lambda name: st.mean(grow.price(r['loads']) for r in done.values() if r['graph'] == name and r['loads'])
print(len(graphs), 'graphs', flush=True); runs([(g, steps // 4, s) for g in graphs for s in (1, 2)]); better = sorted((g for g in graphs if any(r['graph'] == g and r['loads'] for r in done.values())), key=mean)
for g in better: print(f'{g:10}', round(mean(g), 1), [over(r['loads']) for r in done.values() if r['graph'] == g and r['loads']], flush=True)
runs([(g, steps, s) for g in better[:max(3, len(better) // 4)] for s in range(1, seeds + 1)])
best = sorted((r for r in done.values() if r['loads']), key=lambda r: grow.price(r['loads'])); print('longer:', [(r['graph'], over(r['loads']), sum(r['loads'])) for r in best[:12]], flush=True)
for r in best[:top]:
    f = r['file'].replace('.flyer', '_polished.flyer')
    if os.path.exists(f): continue
    said = subprocess.run([exe, 'explore', r['file'], str(polish), '1', f, '--same'], capture_output=True, text=True).stdout; m = re.findall(r'loads \[(.*?)\]', said); l = [int(x) for x in m[-1].split(',')] if m else []
    print(f"polished {r['graph']}: {over(r['loads'])} -> {over(l)} of {len(l)} segments, weight {sum(l)} of {14 * len(l)}: {sorted(l, reverse=True)} {os.path.basename(f)}", flush=True)
