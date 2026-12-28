"""ladder.py that also changes the graphs: hood.py OUT SECONDS   (OUT/log.jsonl may begin as that of ladder.py; JOBS, CUT and KINDS as there). A build is one of three: going on with one of the best third of a rung; a good graph again from nothing with another seed;
a changed good graph, from nothing or (FROM=.5: so often) from the flyer that it comes from. Only graphs with one loop of three or four pushes. Good: too many in all, a little the loop."""
import sys, os, json, time, random, threading, hunt, bank, profiles, gclimb, family
from concurrent.futures import ThreadPoolExecutor
RUNG = [20000, 60000, 180000, 540000]; out, seconds = sys.argv[1], float(sys.argv[2]); os.makedirs(out, exist_ok=True); end = time.time() + seconds; log = out + '/log.jsonl'; R = [json.loads(l) for l in open(log)]; went = {r['parent'] for r in R}; lock = threading.Lock(); JOBS = int(os.environ.get('JOBS', 4)); FROM = float(os.environ.get('FROM', .5)); CUT = list(map(float, os.environ.get('CUT', '4.7').split(','))); rng = random.Random(time.time())
LEN = list(map(int, os.environ.get('LEN', '3,4').split(',')))  # how long the loop of a changed graph may be
HUB = int(os.environ.get('HUB', 99)); BEND = int(os.environ.get('BEND', 1))  # HUB=6: no segment of the loop may move others more often than this, so no more pistons ride with it. BEND: so many changes at once
TOTAL = int(os.environ.get('TOTAL', 99))  # TOTAL=12: all segments of the loop together move others at most so often (13 in the PL15 flyers)
def light(w, a): return max(max(v, s) for v, _, s, _ in a) < len(w) and all(sum(c for *_, s, c in a if s in L) <= TOTAL for L in family.loops(w, a)) and all(sum(c for *_, s, c in a if s == x) <= HUB for L in family.loops(w, a) for x in L)
def bad(r):
    loop = {x for q in r['reach'] for x in q[:2]}; return sum(max(0, x - 14) for x in r['loads']) + .1 * sum(r['loads'][i] - 14 for i in loop) + .05 * max(r['loads']) + .01 * (sum(r['loads']) - 14 * len(r['loads'])) - .3 * r['rung'] * (r['rung'] < 0)
SPLIT = float(os.environ.get('SPLIT', 0))  # SPLIT=.6: class 0 is every flyer in which all of the loop reach back at least that far, and most builds go on from those; CUT has to be one number
def kind(r):
    if SPLIT: return int(len(r['reach']) != 3 or min(q[2] for q in r['reach']) < SPLIT)
    m = max((abs(x) for *_, x in r['reach']), default=0); return sum(m >= x for x in CUT)
def words(r):
    if not r.get('own'): r['w'], r['a'], _ = bank.graph(r['file']); r['own'] = True  # the builder numbers the segments anew, and loads and reach are in its order: never the graph that was asked for
    return r['w'], [tuple(x) for x in r['a']]
def job():
    if rng.random() < .45:
        for g in rng.sample(range(3), 3):
            for k in rng.sample(range(len(CUT) + 1), len(CUT) + 1):
                here = sorted((r for r in R if light(*words(r)) and r['rung'] == g and kind(r) == k), key=bad); top = [r for r in here[:max(1, len(here) // 5)] if r['file'] not in went and bad(r) < 9.5 and light(*words(r))]
                if top: went.add(top[0]['file']); return g + 1, top[0], words(top[0]), top[0]['file'], 'on'
    k = rng.randrange(len(CUT) + 1) if not SPLIT else int(rng.random() < .1); some = [r for r in R if light(*words(r)) and len(words(r)[0]) == len(r['loads'])] or [r for r in R if len(words(r)[0]) == len(r['loads'])]; pool = sorted((r for r in some if kind(r) == k), key=bad) or R; r = pool[min(len(pool) - 1, int(rng.expovariate(1 / 6)))]; w, a = words(r)
    if rng.random() < .25 and light(w, a): return 0, r, (w, a), None, 'again'
    for _ in range(3000):
        g = w, a
        for _ in range(rng.randint(1, BEND)):
            l0 = (r['loads'] + [14] * 9)[:len(g[0])]; g = gclimb.child(g[0], [tuple(x) for x in g[1]], l0, rng) or None
            if not g: break
        if g and not light(*g[:2]): continue
        if g and gclimb.F.feats(*g[:2]) is not None and len(L := family.loops(*g[:2])) == 1 and len(L[0]) in LEN: return 0, r, g[:2], r['file'] if rng.random() < FROM and light(w, a) else None, 'changed'
    return 0, r, (w, a), None, 'again'
def work(j):
    while time.time() < end:
        with lock: g, r, (w, a), src, how = job(); s = rng.randrange(10 ** 6)
        p = f'{out}/{int(time.time() * 100)}{j}.flyer'
        try:
            if not hunt.build(w, a, RUNG[g], s, p, src): continue
            l, e = profiles.profile(p); w, a, _ = bank.graph(p)
        except Exception as x: print(repr(x)[:100]); continue
        with lock: q = dict(file=p, parent=r['file'] if how == 'on' else 'x' + r['file'], rung=g, loads=l, reach=[[*x, y] for x, y in sorted(e.items())], graph=r['graph'] + ('*' if how == 'changed' else ''), how=how, w=w, a=a, own=True); R.append(q); open(log, 'a').write(json.dumps(q) + '\n')
def show():
    print(len(R), 'builds'); seen = 0
    for k in range(len(CUT) + 1):
        print('class', k)
        for r in sorted((r for r in R if kind(r) == k and light(*words(r))), key=bad)[:7]: print(' ', sum(max(0, x - 14) for x in r['loads']), r['loads'], sum(r['loads']) - 14 * len(r['loads']), 'rung', r['rung'], ' '.join(f'{s}>{v}:{x:g}' for s, v, x in r['reach']), r['file'].split('/')[-1], r.get('how'), r['graph'][:3] + '*' * r['graph'].count('*'))
if __name__ == '__main__':
    n = len(R)
    if seconds:
        with ThreadPoolExecutor(JOBS) as ex: list(ex.map(work, range(JOBS)))
        print(len(R) - n, 'new')
    show()
