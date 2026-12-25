"""Longer builds from the best flyers of a climb, the same graph: polish.py DIR SECONDS STEPS TOP [SEED]   Better ones go into the climb. SHOW=1: only shows them."""
import sys, os, json, time, random, threading, hunt, gclimb
out, seconds, steps, top = sys.argv[1], float(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]); end = time.time() + seconds; pool = json.load(open(out + '/state.json')); rng = random.Random(int(sys.argv[5]) if sys.argv[5:] else time.time())
if os.environ.get('SHOW'):
    for c, f, w, a, l in pool[:top]: print(round(c, 2), sum(max(0, x - 14) for x in l), l, os.path.basename(f), hunt.short(w, a))
    sys.exit()
k = 0; tries = 0; tally = []
lock = threading.Lock()
def work(j):
    global k, tries
    while time.time() < end:
        with lock: i = k % min(top, len(pool)); k += 1; c, f, w, a, l = pool[i]; s = rng.randrange(1000)
        p = f'{out}/{int(time.time() * 100)}{j}.flyer'; got = hunt.build(w, a, steps, s, p, f)
        with lock:
            tries += 1
            with open(out + '/log.jsonl', 'a') as log: log.write(json.dumps(dict(key=hunt.name(w, a), words=w, arrows=a, loads=got, steps=steps, parent=l, old=list(range(len(w))), pw=w, pa=a)) + '\n')
            v = gclimb.value(w, a, got) if got else 99; tally.append(round(v, 2))
            if v < pool[i][0] - 1e-9: print(f'{pool[i][0]:.2f} -> {v:.2f}', 'too many', sum(max(0, x - 14) for x in got), got, os.path.basename(p), flush=True); pool[i] = [v, p, w, a, got]
            elif os.path.exists(p): os.remove(p)
from concurrent.futures import ThreadPoolExecutor
with ThreadPoolExecutor(2) as ex: list(ex.map(work, (0, 1)))
pool.sort(key=lambda q: q[0]); json.dump(pool, open(out + '/state.json', 'w')); print(tries, 'builds', tally)
