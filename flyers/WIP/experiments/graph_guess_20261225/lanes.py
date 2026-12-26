"""Can these segments of a flyer be light enough together (core.py: power and clashes too, nothing of others)? In parts: lanes.py FLYER SEGMENTS OUT SECONDS [--first 1p] [--then 0p,1l,0l,2p] [--slide 1p:-2 1l:-2] [--pl 14] [--aim 0:15] [--margin 3] [--ring 2] [--spread 4] [--time 12] [--many 1] [--state STATE --free 2]
First in which lanes the three pistons of --first stand (every way but for turns and mirrors, at most SPREAD steps apart), then, where that stays open, the next piston of --then in every lane, and so on. A part at random is next, the deeper ones first, so that it also finds.
OUT.jsonl keeps the answers (the same command goes on), OUT_N.json the layouts. --state: those of STATE stay as they are, only --free is new."""
import argparse, collections, itertools, json, os, random, sys, time
from concurrent.futures import ProcessPoolExecutor, FIRST_COMPLETED, wait
sys.path.append(os.path.dirname(os.path.abspath(__file__)) + '/../pl14_theory_20261225'); import core as C, view as V
def options():
    p = argparse.ArgumentParser(); add = p.add_argument; add('flyer'); add('segments'); add('out'); add('seconds', type=float); add('--first', default='1p'); add('--then', default=''); add('--slide', nargs='*', default=[]); add('--pl', type=int, default=14); add('--aim', default=''); add('--margin', type=int, default=3); add('--ring', type=int, default=2); add('--spread', type=int, default=4)
    add('--time', type=float, default=12); add('--jobs', type=int, default=5); add('--many', type=int, default=1); add('--off', nargs='*', default=[]); add('--lazy', action='store_true', help='in one piece by cuts, not by flows'); add('--only', help='only these lanes of the first: 0,0/0,1/1,0'); return p.parse_args()
def triples(n, spread):
    """n lanes from the corner 0, 0, one of each kind that turns and mirrors make alike"""
    seen = set(); out = []
    for c in itertools.combinations(list(itertools.product(range(spread + 1), repeat=2)), n):
        a, b = max(y for y, _ in c), max(z for _, z in c)
        if min(y for y, _ in c) or min(z for _, z in c) or a + b > spread: continue
        k = min(tuple(sorted((v, u) if t & 4 else (u, v) for u, v in ((a - y if t & 1 else y, b - z if t & 2 else z) for y, z in c))) for t in range(8))
        if k not in seen: seen.add(k); out.append(k)
    return sorted(out, key=lambda c: sum(map(sum, c)))
K = {}
def load(o):
    if not K:
        w, W = V.world(o.flyer); P = V.pistons(w, W); by = {m.split(':')[0]: int(m.split(':')[1]) for m in o.slide}; core = sorted(map(int, o.segments.split(','))); name = lambda q: f"{q.victim}{'l' if q.sticky else 'p'}"
        every = [(q, x + by.get(name(q), 0), who, l) for q, x, who, l in V.freed(w, W, P)]; index = [i for i, p in enumerate(every) if p[2] & set(core)]; some = [every[i] for i in index]; feeds = [V.feeder(W, w, P[i], True) for i in index]; groups = collections.defaultdict(list)
        for i, p in enumerate(some): groups[name(p[0])].append(i)
        flat = {s: {tuple(c[2:]): C.KIND.get(c[1], 'R') for c in w['cells'] if c[0] == s} for s in core}; order = [i for g in o.then.split(',') if g for i in groups[g]]; K.update(W=W, core=core, some=some, feeds=feeds, groups=groups, flat=flat, order=order, by=by)
    return K
def ask(job):
    o, case, seed = job; k = load(o); first = [tuple(l) for l in case[0]]; a, b = max(y for y, _ in first), max(z for _, z in first); r = o.ring; lanes = [(y, z) for y in range(-r, a + r + 1) for z in range(-r, b + r + 1)]; pinned = list(zip(k['groups'][o.first], first)) + list(zip(k['order'], map(tuple, case[1:])))
    def extra(M, place, glue, solid, mine):
        at = {i: place[n] for n, i in enumerate(mine)}
        for i, l in pinned: M.add(sum(v for c, v in at[i].items() if c[:2] == l) == 1)
        for g in k['groups'].values():  # those that look the same, in order
            for i, j in zip(g, g[1:]):
                if g[0] != k['groups'][o.first][0] and k['some'][i][1] == k['some'][j][1]: M.add(sum(n * v for n, v in enumerate(at[i].values())) < sum(n * v for n, v in enumerate(at[j].values())))
    s = argparse.Namespace(near=0, margin=o.margin, below=2, shift=0, loose=False, verbose=False, off=o.off, lazy=o.lazy, hard=True, plain=True, jobs=1, pl=o.pl, aim={int(x.split(':')[0]): int(x.split(':')[1]) for x in o.aim.split(',') if x}, time=o.time, extra=extra, lanes=lanes); t = time.time()
    st, got, mv = C.step(k['W'], k['core'], k['core'], k['flat'], k['some'], k['feeds'], s, random.Random(seed))
    return case, 'FOUND' if got else st, round(time.time() - t, 1), lanes, got and dict(cells={s: [[c, x] for c, x in v.items()] for s, v in got.items()}, lanes=[p[3] for p in mv], xs=[p[1] for p in mv], core=k['core'], slide=k['by'], loads=C.loads(k['W'], k['core'], got, mv))
def main():
    o = options(); k = load(o); end = time.time() + o.seconds; norm = lambda c: json.dumps(c); known = {}; rng = random.Random()
    if os.path.exists(o.out + '.jsonl'): known = {norm(r['case']): r for r in map(json.loads, open(o.out + '.jsonl'))}
    todo = [[list(map(list, c))] for c in ([[tuple(map(int, l.split(','))) for l in o.only.split('/')]] if o.only else triples(len(k['groups'][o.first]), o.spread))]; total = len(todo); busy = {}; count = collections.Counter(); found = 0
    def parts(case, lanes):
        i = k['order'][len(case) - 1]; return [[*case, list(l)] for l in lanes]
    with ProcessPoolExecutor(o.jobs) as ex:
        while todo or busy:
            while todo and len(busy) < o.jobs and time.time() < end and found < o.many:
                deep = max(map(len, todo)) if rng.random() < .5 else rng.choice(todo).__len__(); case = todo.pop(rng.choice([i for i, c in enumerate(todo) if len(c) == deep]))
                if (r := known.get(norm(case))):
                    count[r['said'], len(case)] += 1
                    if r['said'] == 'UNKNOWN' and len(case) <= len(k['order']): todo += parts(case, r['lanes'])
                    continue
                busy[ex.submit(ask, (o, case, rng.randrange(10 ** 6)))] = case
            if not busy: break
            for f in wait(busy, return_when=FIRST_COMPLETED)[0]:
                busy.pop(f); case, st, t, lanes, state = f.result(); count[st, len(case)] += 1; open(o.out + '.jsonl', 'a').write(json.dumps(dict(case=case, said=st, sec=t, lanes=lanes if st == 'UNKNOWN' else [])) + '\n')
                if st == 'UNKNOWN' and len(case) <= len(k['order']): todo += parts(case, lanes)
                if state: found += 1; n = f'{o.out}_{int(time.time() * 10) % 10 ** 7}.json'; json.dump(state, open(n, 'w')); print('FOUND', state['loads'], case, n, flush=True)
    print(o.slide, f'pl{o.pl}: {total} first ones,', dict(sorted(count.items(), key=str)), f'{len(todo)} left' if todo else 'none left', flush=True)
if __name__ == '__main__': main()
