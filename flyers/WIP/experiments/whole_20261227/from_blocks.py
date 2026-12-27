"""Many timings, each built from the blocks of the same flyer with heat: from_blocks.py FLYER STEPS HEAT JOBS OUT FILE.t..   Log OUT/log.jsonl (for knockout.py), prints the best."""
import json, os, sys, threading; from concurrent.futures import ThreadPoolExecutor
import evolve as E; from evolve import then
flyer, steps, hot, jobs, out = sys.argv[1], int(sys.argv[2]), sys.argv[3], int(sys.argv[4]), sys.argv[5]; os.makedirs(out, exist_ok=True); lock = threading.Lock(); done = []; base = sum(1 for _ in open(out + '/log.jsonl')) if os.path.exists(out + '/log.jsonl') else 0
def go(j):
    n, t = j; n += base; o = f'{out}/{n}.flyer'; got = E.heat(t, flyer, steps, hot, n, o)
    with lock:
        open(out + '/log.jsonl', 'a').write(json.dumps(dict(n=n, text=open(t).read(), loads=got, steps=steps, heat=hot, start=flyer, file=t)) + '\n')
        if got: done.append((then(got), t, sorted(got, reverse=True)))
with ThreadPoolExecutor(jobs) as p: list(p.map(go, enumerate(sys.argv[6:])))
done.sort(key=lambda x: x[0]); print(len(done), 'of', len(sys.argv) - 6, 'built; levels', [round(d[0][0], 1) for d in done[::max(1, len(done) // 16)]])
for d in done[:8]: print(round(d[0][0], 2), d[1], d[2], flush=True)
