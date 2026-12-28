"""From flyers in which the solver made one segment light and others heavy: repair.py T STEPS SEEDS JOBS OUT FLYER..   heated builds of the same timing from each; the best of each start, and the log OUT/log.jsonl for knockout.py"""
import collections, json, os, sys, threading; from concurrent.futures import ThreadPoolExecutor
import evolve as E; from evolve import then
t, steps, seeds, jobs, out = sys.argv[1], *map(int, sys.argv[2:5]), sys.argv[5]; os.makedirs(out, exist_ok=True); lock = threading.Lock(); T = open(t).read(); best = collections.defaultdict(list); base = len(os.listdir(out)) * 100
def go(j):
    n, (f, s) = j; n += base; hot = (.06, .12, .2, .3)[s % 4]; o = f'{out}/{n}.flyer'; got = E.heat(t, f, steps, hot, n, o)
    with lock:
        open(out + '/log.jsonl', 'a').write(json.dumps(dict(n=n, text=T, loads=got, steps=steps, heat=hot, start=f)) + '\n')
        if got: best[f].append((then(got), hot, sorted(got, reverse=True), o))
with ThreadPoolExecutor(jobs) as p: list(p.map(go, enumerate((f, s) for f in sys.argv[6:] for s in range(seeds))))
for f in sys.argv[6:]: b = sorted(best[f]); print(os.path.basename(f), [round(x[0][0], 2) for x in b], b[0][1:] if b else None, flush=True)
