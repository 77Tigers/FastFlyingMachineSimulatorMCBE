"""The lightest new backs again with more steps: longer.py EXE OUT JOBS STEPS SEEDS COUNT LOG.. Takes the lightest graph of each back (`way` or `design`)."""
import json, os, sys; from concurrent.futures import ThreadPoolExecutor
sys.path.append('../../../../tools'); import graphs, next_step
exe, out, jobs, steps, seeds, count = os.path.abspath(sys.argv[1]), sys.argv[2], *map(int, sys.argv[3:7]); os.makedirs(out + '/flyers', exist_ok=True); best = {}
for f in sys.argv[7:]:
    for r in map(json.loads, open(f)):
        if r.get('loads'): best[r['text']] = min(best.get(r['text'], (99,)), (float(next_step.level(r['loads'])), str(r.get('way') or r.get('design'))))
seen = {}
for t, (l, way) in sorted(best.items(), key=lambda x: x[1]): seen.setdefault(way, (l, t))
def go(j):
    (way, (l, t)), seed = j; path = f'{out}/flyers/{abs(hash(t)) % 10 ** 6}_{seed}'; loads = graphs.build(exe, graphs.parse(t), steps, seed, path, builders=1, seconds=1500)
    if loads: open(out + '/log.jsonl', 'a').write(json.dumps(dict(name='longer', way=way, moves=4, cycle=13, size=len(loads), seed=seed, steps=steps, loads=loads, text=t, flyer=os.path.basename(path) + '.flyer')) + '\n'); print(f'{float(next_step.level(loads)):.2f} (was {l:.2f}) {way} {loads}', flush=True)
with ThreadPoolExecutor(jobs) as pool: list(pool.map(go, [(x, s) for s in range(1, seeds + 1) for x in list(seen.items())[:count]]))
