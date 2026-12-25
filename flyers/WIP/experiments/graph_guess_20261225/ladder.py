"""Many short builds, and only the best third of every rung goes on for longer: ladder.py OUT SECONDS FLYER..   The FLYERs only give the graphs; every build begins from nothing. Rungs: 20,000 steps, then going on for 60,000, 180,000 and 540,000 (new at every rung).
Flyers are compared with those of the same class only: how far the segment of the loop of pushes that reaches furthest does so (up to 3.9, 5.5, more), so that ways to share the reach that are worse in short builds stay in the race. Goes on where it stopped (OUT/log.jsonl). SHOW=1: only the best."""
import sys, os, json, time, random, threading, collections, hunt, bank, profiles
from concurrent.futures import ThreadPoolExecutor
RUNG = [20000, 60000, 180000, 540000]; bad = lambda r: sum(max(0, x - 14) for x in r['loads']) + .02 * max(r['loads']) + .004 * sum(r['loads'])
CUT = list(map(float, os.environ.get('CUT', '4,5.6').split(','))); KINDS = list(map(int, os.environ.get('KINDS', '0,1,2').split(','))); JOBS = int(os.environ.get('JOBS', 2))  # CUT=3.9,4.7 KINDS=0,1: other borders between the classes, and only these go on
def kind(r): m = max(abs(x) for *_, x in r['reach']) if r['reach'] else 0; return sum(m >= x for x in CUT)
out, seconds = sys.argv[1], float(sys.argv[2]); os.makedirs(out, exist_ok=True); end = time.time() + seconds; log = out + '/log.jsonl'; R = [json.loads(l) for l in open(log)] if os.path.exists(log) else []; went = {r['parent'] for r in R}; lock = threading.Lock(); busy = set()
def show(n=12):
    c = collections.Counter((r['rung'], kind(r)) for r in R); print('builds per rung and class', dict(sorted(c.items())))
    for r in sorted(R, key=bad)[:n]: print(sum(max(0, x - 14) for x in r['loads']), r['loads'], sum(r['loads']), 'rung', r['rung'], 'class', kind(r), ' '.join(f'{s}>{v}:{x:g}' for s, v, x in r['reach']), r['file'].split('/')[-1], r['graph'])
def job():
    """The highest rung in which the best third has one that has not gone on yet; else a new one."""
    for g in range(len(RUNG) - 2, -1, -1):
        for k in random.sample(KINDS, len(KINDS)):
            here = sorted((r for r in R if r['rung'] == g and kind(r) == k), key=bad); top = [r for r in here[:len(here) // 3] if r['file'] not in went]
            if top: went.add(top[0]['file']); return g + 1, top[0]
    return 0, None
def work(j):
    while time.time() < end:
        with lock: g, r = job(); s = random.randrange(10 ** 6); f = random.choice(sys.argv[3:]) if r is None else None
        if r is None: w, a, _ = bank.graph(f); src = None; graph = os.path.basename(f)[:-6]
        else: src = r['file']; w, a, _ = bank.graph(src); graph = r['graph']
        p = f'{out}/{int(time.time() * 100)}{j}.flyer'
        if not hunt.build(w, a, RUNG[g], s, p, src): continue
        l, e = profiles.profile(p)
        with lock: q = dict(file=p, parent=src, rung=g, loads=l, reach=[[*x, y] for x, y in sorted(e.items())], graph=graph); R.append(q); open(log, 'a').write(json.dumps(q) + '\n')
if not os.environ.get('SHOW'):
    n = len(R)
    with ThreadPoolExecutor(JOBS) as ex: list(ex.map(work, range(JOBS)))
    print(len(R) - n, 'builds')
show()
