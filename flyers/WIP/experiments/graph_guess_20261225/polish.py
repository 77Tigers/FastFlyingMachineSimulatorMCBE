"""Longer builds from the best flyers of a climb, the same graph: polish.py DIR SECONDS STEPS TOP [SEED]   Better ones go into the climb. SHOW=1: only shows them."""
import sys, os, json, time, random, hunt, gclimb
out, seconds, steps, top = sys.argv[1], float(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]); end = time.time() + seconds; pool = json.load(open(out + '/state.json')); rng = random.Random(int(sys.argv[5]) if sys.argv[5:] else time.time())
if os.environ.get('SHOW'):
    for c, f, w, a, l in pool[:top]: print(round(c, 2), sum(max(0, x - 14) for x in l), l, os.path.basename(f), hunt.short(w, a))
    sys.exit()
k = 0; tries = 0; tally = []
while time.time() < end:
    c, f, w, a, l = pool[k % min(top, len(pool))]; k += 1; p = f'{out}/{int(time.time() * 100)}.flyer'; got = hunt.build(w, a, steps, rng.randrange(1000), p, f); tries += 1
    with open(out + '/log.jsonl', 'a') as log: log.write(json.dumps(dict(key=hunt.name(w, a), words=w, arrows=a, loads=got, steps=steps, parent=l, old=list(range(len(w))), pw=w, pa=a)) + '\n')
    if got: tally.append(round(gclimb.worth(got), 2))
    if got and gclimb.worth(got) < c - 1e-9: print(f'{c:.2f} -> {gclimb.worth(got):.2f}', 'too many', sum(max(0, x - 14) for x in got), got, os.path.basename(p), flush=True); pool[(k - 1) % min(top, len(pool))] = [gclimb.worth(got), p, w, a, got]
    elif os.path.exists(p): os.remove(p)
pool.sort(key=lambda q: q[0]); json.dump(pool, open(out + '/state.json', 'w')); print(tries, 'builds', tally)
