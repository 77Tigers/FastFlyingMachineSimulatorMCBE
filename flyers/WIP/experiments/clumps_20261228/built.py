"""Builds the clumps that clump.py found from their graphs alone, by our normal builder, and from the blocks of the tiling where there are some: built.py EXE CLUMPS.jsonl OUT STEPS SEEDS JOBS [SKIP]. Every build goes into OUT/log.jsonl, like those of breed.py."""
import json, os, sys, time; from concurrent.futures import ThreadPoolExecutor
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), *4 * ['..']); sys.path.append(os.path.join(ROOT, 'tools')); import graphs, next_step
exe, file, out, steps, seeds, jobs = os.path.abspath(sys.argv[1]), sys.argv[2], sys.argv[3], *map(int, sys.argv[4:7]); os.makedirs(out + '/flyers', exist_ok=True); skip = int(sys.argv[7]) if len(sys.argv) > 7 else 0
rows = [r for r in map(json.loads, open(file)) if 'text' in r][skip:]; log = open(out + '/log.jsonl', 'a')
def one(job):
    i, seed, start = job; r = rows[i]; g = graphs.parse(r['text']); path = f"{out}/flyers/{os.path.basename(file)[:-6]}_{i + skip}_{seed}{'t' if start else ''}"; t = time.time(); loads = graphs.build(exe, g, steps, seed, path, builders=1, seconds=100, old=r['start'] if start else None)
    if loads: log.write(json.dumps(dict(name='clump', moves=r['moves'], cycle=r['cycle'], size=len(loads), seed=seed, steps=steps, loads=loads, seconds=round(time.time() - t, 2), graph=f"{os.path.basename(file)} {i + skip}{' from the tiling' if start else ''}", text=r['text'], flyer=os.path.basename(path) + '.flyer')) + '\n'); log.flush()
    return i, start, loads
with ThreadPoolExecutor(jobs) as pool: got = list(pool.map(one, [(i, s, start) for i in range(len(rows)) for s in range(1, seeds + 1) for start in ((0, 1) if rows[i].get('start') else (0,))]))
for i, r in enumerate(rows):
    e = graphs.estimate(exe, graphs.parse(r['text'])) or {}; print(f"{i + skip}: n {r['n']} over {r['over']} at {r['pl']} glue {r['glue']} pulls {r['pulls']} own {r['own']} | burden {e.get('burden', 0):.2f} estimate {e.get('expected', 0):.1f}")
    for start in (0, 1):
        ls = sorted((l for j, s, l in got if j == i and s == start and l), key=next_step.level)
        if ls: print('    from the tiling' if start else '    from nothing   ', *(f'{next_step.level(l):.2f}' for l in ls), '|', *ls[0])
