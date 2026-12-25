"""Goes on for longer from the builds of profiles.py whose reach is shared best: choose.py OUT SECONDS STEPS TOP MOST   Only those in which no segment reaches more than MOST; TOP of them, in turn, by how little is above 14."""
import sys, json, time, random, os, threading, hunt, bank, profiles
from concurrent.futures import ThreadPoolExecutor
out, seconds, steps, top, most = sys.argv[1], float(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), float(sys.argv[5]); end = time.time() + seconds; bad = lambda l: sum(max(0, x - 14) for x in l) + .01 * sum(l)
P = [json.loads(x) for x in open(out + '/profiles.jsonl')]; P = sorted((r for r in P if os.path.exists(r['file']) and max(x for *_, x in r['reach']) <= most), key=lambda r: bad(r['loads']))[:top]; lock = threading.Lock(); k = [0]; print(len(P), 'to go on from')
def work(j):
    while time.time() < end:
        with lock: i = k[0] % len(P); k[0] += 1; r = P[i]; s = random.randrange(10 ** 6)
        w, a, l = bank.graph(r['file']); p = f"{out}/{os.path.basename(r['file']).split('.')[0].split('_')[0]}_{int(time.time() * 10)}{j}.flyer"; got = hunt.build(w, a, steps, s, p, r['file'])
        if not got: continue
        l, e = profiles.profile(p); q = dict(file=p, loads=l, reach=[[*x, y] for x, y in sorted(e.items())])
        with lock:
            if bad(l) < bad(P[i]['loads']) - 1e-9:
                if bad(l) < bad(r['loads']) and (int(bad(l)) < int(bad(r['loads']))): print(f"{sum(max(0, x - 14) for x in r['loads'])} -> {sum(max(0, x - 14) for x in l)}", l, sum(l), ' '.join(f'{s}>{v}:{x:g}' for s, v, x in q['reach']), os.path.basename(p), flush=True)
                P[i] = q; open(out + '/profiles.jsonl', 'a').write(json.dumps(q) + '\n')
            else: os.remove(p)
with ThreadPoolExecutor(2) as ex: list(ex.map(work, (0, 1)))
print(k[0], 'builds')
