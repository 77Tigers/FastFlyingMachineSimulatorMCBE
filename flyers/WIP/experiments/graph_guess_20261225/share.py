"""One graph, built from nothing many times, going on only with those that share the reach: share.py OUT SECONDS FLYER   (JOBS=4, LOW=2: S, the one that pushes the arm, reaches back at least so far; HIGH=4: at most; SHOW=1)
The rungs of ladder.py, 5,000 to 540,000 steps; from every rung the best of KEEP go on. The arm is the heaviest of the loop of FLYER."""
import sys, os, json, time, random, threading, collections, hunt, bank, profiles
from concurrent.futures import ThreadPoolExecutor
RUNG = [5000, 15000, 45000, 135000, 400000]; out, seconds, f = sys.argv[1], float(sys.argv[2]), sys.argv[3]; os.makedirs(out, exist_ok=True); end = time.time() + seconds; log = out + '/log.jsonl'; lock = threading.Lock()
R = [json.loads(l) for l in open(log)] if os.path.exists(log) else []; went = {r['parent'] for r in R}; JOBS = int(os.environ.get('JOBS', 4)); LOW, HIGH = float(os.environ.get('LOW', 2)), float(os.environ.get('HIGH', 4.6)); KEEP = float(os.environ.get('KEEP', .25))
W, A, _ = bank.graph(f)
def canon(r):
    """hub, S, arm as the builder numbers them, and how far each reaches: the hub also moves segments outside the loop"""
    d = {(s, v): x for s, v, x in r['reach']}; loop = {x for y in d for x in y}
    if len(d) != 3: return None
    for v, k, s, c in r['a']:
        if s in loop and v not in loop: S = next(y for (z, y) in d if z == s); arm = next(y for (z, y) in d if z == S); return s, S, arm, d[s, S], d[S, arm], d[arm, s]
def shares(r): c = canon(r); return bool(c) and LOW <= c[4] <= HIGH
bad = lambda r: sum(max(0, x - 14) for x in r['loads']) + .3 * max(r['loads']) + .03 * sum(r['loads'])
def job():
    for g in range(len(RUNG) - 2, -1, -1):
        here = sorted((r for r in R if r['rung'] == g and shares(r)), key=bad); top = [r for r in here[:int(len(here) * KEEP)] if r['file'] not in went]
        if top: went.add(top[0]['file']); return g + 1, top[0]
    return 0, None
def work(j):
    while time.time() < end:
        with lock: g, r = job(); s = random.randrange(10 ** 6)
        src = r and r['file']; w, a = (r['w'], [tuple(x) for x in r['a']]) if r else (W, A); p = f'{out}/{int(time.time() * 100)}{j}.flyer'
        if not hunt.build(w, a, RUNG[g], s, p, src): continue
        l, e = profiles.profile(p); w, a, _ = bank.graph(p)
        with lock: q = dict(file=p, parent=src, rung=g, loads=l, reach=[[*x, y] for x, y in sorted(e.items())], w=w, a=a); R.append(q); open(log, 'a').write(json.dumps(q) + '\n')
def show():
    for g in range(len(RUNG)):
        x = [r for r in R if r['rung'] == g]
        if not x: continue
        for name, y in ('shared', [r for r in x if shares(r)]), ('not', [r for r in x if not shares(r)]):
            if y: b = min(y, key=bad); c = canon(b); print(g, name, len(y), 'best', sum(max(0, v - 14) for v in b['loads']), b['loads'], c and ([b['loads'][i] for i in c[:3]], c[3:]), b['file'].split('/')[-1])
    print('reach of S:', dict(sorted(collections.Counter(int(c[4] // 1) if (c := canon(r)) else None for r in R if r['rung'] == 0).items(), key=str)))
if __name__ == '__main__':
    if not os.environ.get('SHOW'):
        with ThreadPoolExecutor(JOBS) as ex: list(ex.map(work, range(JOBS)))
    show()
