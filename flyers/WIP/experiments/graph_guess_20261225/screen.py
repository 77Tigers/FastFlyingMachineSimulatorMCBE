"""Which places along x allow a segment of the loop to weigh LOAD at all? screen.py OUT/log.jsonl SECONDS   (LOAD=14 JOBS=4 WHO=arm,S,hub; TOP=1: only those with the fewest too many first; REACH=2,4.6: only flyers in which S reaches so far)
Each segment alone, any lanes, nothing of others: boxes as in armbox.py. Answers per arrangement (its pistons and their x) are kept in out/screen.jsonl. "no" is a proof for that arrangement (blocks at most one plane beyond the outermost contacts)."""
import sys, os, json, time, collections, hashlib
from concurrent.futures import ProcessPoolExecutor
LOAD = int(os.environ.get('LOAD', 14)); CACHE = 'out/screen.jsonl'
sys.path.append(os.path.dirname(os.path.abspath(__file__)) + '/../pl14_theory_20261225'); import view as V
def key(some, s, W):
    m = [p for p in some if p[2] & {s}]; x0 = min(p[1] for p in m)
    return hashlib.md5(json.dumps(sorted([q.sticky, q.victim == s, x - x0, [[sorted(r.track.on), r.x, r.shots, [s in b for b in r.by], [sorted(b) == [s] for b in r.by]] for r in q.roles]] for q, x, *_ in m), default=list).encode()).hexdigest()[:12]
def boxes(steps): return [(a + 1, steps - a + 1) for a in range(steps + 1) if a <= steps - a]
def ask(f, s, load):
    w, W = V.world(f); some = V.pistons(w, W); mine = [p for p in some if p[2] & {s}]
    bring = max(sum(any(r.by[t] == {s} for r in q.roles if t in r.track.on) for q, *_ in mine if q.victim != s) for t in W.segments[s].on); most = load - bring
    x = [x + W.contact(q, q.roles[0]) for q, x, *_ in mine if q.victim == s]; far = [max(r.at(t) + x - W.segments[s].made(t) for r in q.roles for t in r.track.on if s in r.by[t]) + 2 for q, x, *_ in mine if q.victim != s]; span = max(max(x) - min(x), max(x) - min(far, default=99), 0); un = False
    for b in boxes(max(0, most - 1 - span)):
        st, got, _, _ = V.solve(W, [s], some, seconds=25, workers=1, box=b, weigh=True, limit={s: load})
        if got: return 'yes'
        un |= st != 'INFEASIBLE'
    return 'open' if un else 'no'
def work(j):
    k, f, s = j; t = time.time(); return k, ask(f, s, LOAD), round(time.time() - t, 1)
def read(f): w, W = V.world(f); return W, V.pistons(w, W)
def known(): return {(r['key'], r['load']): r['is'] for r in map(json.loads, open(CACHE))} if os.path.exists(CACHE) else {}
if __name__ == '__main__':
    log, sec = sys.argv[1], float(sys.argv[2]); sys.argv[1:] = ['out/lp', '0', 'best/ten_segments_only_the_arm_at_17.flyer']; import share
    end = time.time() + sec; lo, hi = map(float, os.environ.get('REACH', '-9,9').split(',')); who = os.environ.get('WHO', 'arm').split(','); K = known(); R = sorted(map(json.loads, open(log)), key=share.bad); J = {}; info = {}; kf = 'out/keys.json'; keys = json.load(open(kf)) if os.path.exists(kf) else {}; n = 0
    for r in R:
        c = share.canon(r)
        if not c or not lo <= c[4] <= hi or not os.path.exists(r['file']): continue
        if r['file'] not in keys:
            if time.time() > end - sec / 2: continue
            W, some = read(r['file']); keys[r['file']] = [key(some, s, W) for s in c[:3]]
        for i, name in enumerate(('hub', 'S', 'arm')):
            if name in who:
                k = keys[r['file']][i]; d = info.setdefault(k, dict(who=name, n=0, reach=c[3 + i], best=99)); d['n'] += 1; d['best'] = min(d['best'], r['loads'][c[i]])
                if (k, LOAD) not in K and k not in J and K.get((k, LOAD + 1)) in (None, 'yes') and not (os.environ.get('YES') and (k, LOAD + 1) not in K): J[k] = (k, r['file'], c[i])
    json.dump(keys, open(kf, 'w')); print(len(info), 'arrangements,', len(J), 'not asked yet', flush=True)
    with ProcessPoolExecutor(int(os.environ.get('JOBS', 4))) as ex:
        todo = list(J.values()); busy = set()
        from concurrent.futures import wait, FIRST_COMPLETED
        while todo and time.time() < end or busy:
            while todo and len(busy) < ex._max_workers * 2 and time.time() < end: busy.add(ex.submit(work, todo.pop(0)))
            done, busy = wait(busy, return_when=FIRST_COMPLETED)
            for d in done: k, a, t = d.result(); K[k, LOAD] = a; open(CACHE, 'a').write(json.dumps(dict(key=k, load=LOAD, **{'is': a}, sec=t, **info[k])) + '\n')
    T = collections.defaultdict(collections.Counter)
    for k, d in info.items(): T[d['who'], round(d['reach'])][K.get((k, LOAD), '?')] += 1
    for k, v in sorted(T.items()): print(*k, dict(v), 'lightest built', min(d['best'] for d in info.values() if (d['who'], round(d['reach'])) == k))
