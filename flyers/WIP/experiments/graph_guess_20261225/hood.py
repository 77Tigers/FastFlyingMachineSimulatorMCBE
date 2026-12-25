"""ladder.py that also changes the graphs: hood.py OUT SECONDS   (OUT/log.jsonl may begin as that of ladder.py; JOBS, CUT and KINDS as there). A build is one of three: going on with one of the best third of a rung; a good graph again from nothing with another seed;
a changed good graph, from nothing or (FROM=.5: so often) from the flyer that it comes from. Only graphs with one loop of three or four pushes. Good: too many in all, a little the loop."""
import sys, os, json, time, random, threading, hunt, bank, profiles, gclimb, family
from concurrent.futures import ThreadPoolExecutor
RUNG = [20000, 60000, 180000, 540000]; out, seconds = sys.argv[1], float(sys.argv[2]); os.makedirs(out, exist_ok=True); end = time.time() + seconds; log = out + '/log.jsonl'; R = [json.loads(l) for l in open(log)]; went = {r['parent'] for r in R}; lock = threading.Lock(); JOBS = int(os.environ.get('JOBS', 4)); FROM = float(os.environ.get('FROM', .5)); CUT = list(map(float, os.environ.get('CUT', '4.7').split(','))); rng = random.Random(time.time())
def bad(r):
    loop = {x for q in r['reach'] for x in q[:2]}; return sum(max(0, x - 14) for x in r['loads']) + .1 * sum(r['loads'][i] - 14 for i in loop) + .05 * max(r['loads']) + .01 * (sum(r['loads']) - 14 * len(r['loads'])) - .3 * r['rung'] * (r['rung'] < 0)
def kind(r): m = max((abs(x) for *_, x in r['reach']), default=0); return sum(m >= x for x in CUT)
def words(r):
    if 'w' not in r: r['w'], r['a'], _ = bank.graph(r['file'])
    return r['w'], [tuple(x) for x in r['a']]
def job():
    if rng.random() < .45:
        for g in rng.sample(range(3), 3):
            for k in rng.sample(range(len(CUT) + 1), len(CUT) + 1):
                here = sorted((r for r in R if r['rung'] == g and kind(r) == k), key=bad); top = [r for r in here[:max(1, len(here) // 5)] if r['file'] not in went and bad(r) < 8]
                if top: went.add(top[0]['file']); return g + 1, top[0], words(top[0]), top[0]['file'], 'on'
    k = rng.randrange(len(CUT) + 1); pool = sorted((r for r in R if kind(r) == k), key=bad) or R; r = pool[min(len(pool) - 1, int(rng.expovariate(1 / 6)))]; w, a = words(r)
    if rng.random() < .25: return 0, r, (w, a), None, 'again'
    for _ in range(400):
        g = gclimb.child(w, a, r['loads'], rng)
        if g and gclimb.F.feats(*g[:2]) is not None and len(L := family.loops(*g[:2])) == 1 and len(L[0]) in (3, 4): return 0, r, g[:2], r['file'] if rng.random() < FROM else None, 'changed'
    return 0, r, (w, a), None, 'again'
def work(j):
    while time.time() < end:
        with lock: g, r, (w, a), src, how = job(); s = rng.randrange(10 ** 6)
        p = f'{out}/{int(time.time() * 100)}{j}.flyer'
        try:
            if not hunt.build(w, a, RUNG[g], s, p, src): continue
            l, e = profiles.profile(p)
        except Exception as x: print(repr(x)[:100]); continue
        with lock: q = dict(file=p, parent=r['file'] if how == 'on' else 'x' + r['file'], rung=g, loads=l, reach=[[*x, y] for x, y in sorted(e.items())], graph=r['graph'] + ('*' if how == 'changed' else ''), how=how, w=w, a=a); R.append(q); open(log, 'a').write(json.dumps(q) + '\n')
def show():
    print(len(R), 'builds'); seen = 0
    for k in range(len(CUT) + 1):
        print('class', k)
        for r in sorted((r for r in R if kind(r) == k), key=bad)[:7]: print(' ', sum(max(0, x - 14) for x in r['loads']), r['loads'], sum(r['loads']) - 14 * len(r['loads']), 'rung', r['rung'], ' '.join(f'{s}>{v}:{x:g}' for s, v, x in r['reach']), r['file'].split('/')[-1], r.get('how'), r['graph'][:3] + '*' * r['graph'].count('*'))
if __name__ == '__main__':
    n = len(R)
    if seconds:
        with ThreadPoolExecutor(JOBS) as ex: list(ex.map(work, range(JOBS)))
        print(len(R) - n, 'new')
    show()
