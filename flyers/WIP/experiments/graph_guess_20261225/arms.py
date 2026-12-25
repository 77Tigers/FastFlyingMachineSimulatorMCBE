"""All the ways in which one segment can weigh LOAD, and for each whether others fit beside it: arms.py FLYER ARM LOAD OUT SECONDS then/then..   (JOBS=5; SLIDE='3p:-2 3l:-2' and MARGIN=3: pistons elsewhere along x; e.g. 3 14 out/arms 100 5/4 : the arm, then S beside it, then the hub)
The first one alone in small boxes (armbox.py), a new layout every time; the others with core.py (power, clashes: all rules), their x as in the flyer. OUT.jsonl: per layout how far it got; OUT.best.json: the furthest, a state for assemble.py."""
import sys, os, json, time, random, argparse
from concurrent.futures import ProcessPoolExecutor
sys.path.append(os.path.dirname(os.path.abspath(__file__)) + '/../pl14_theory_20261225'); import core as C, view as V
f, arm, load, out, sec, order = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4], float(sys.argv[5]), [list(map(int, g.split(','))) for g in sys.argv[6].split('/')]
def shape(blocks, ps):
    """the same for all turns and mirrors"""
    alls = []
    for t in range(8):
        def go(y, z):
            if t & 1: y = -y
            if t & 2: z = -z
            return (z, y) if t & 4 else (y, z)
        b = [(*go(b[2], b[3]), b[4], b[1]) for b in blocks]; p = [(*go(*p[2]), p[0], p[1], p[3]) for p in ps]; y0, z0 = min(x[0] for x in b), min(x[1] for x in b); alls.append((sorted((y - y0, z - z0, *r) for y, z, *r in b), sorted((y - y0, z - z0, *r) for y, z, *r in p)))
    return json.dumps(min(alls))
def worker(j):
    rng = random.Random(j * 1000 + int(time.time())); end = time.time() + sec; w, W = V.world(f); every = V.freed(w, W, V.pistons(w, W)); feeds = [V.feeder(W, w, q, True) for q in V.pistons(w, W)]; by = dict(m.split(':') for m in os.environ.get('SLIDE', '').split()); every = [(q, x + int(by.get(f"{q.victim}{'l' if q.sticky else 'p'}", 0)), who, l) for q, x, who, l in every]; n = 0; seen = set(); deep = {}
    a = argparse.Namespace(near=0, margin=int(os.environ.get('MARGIN', 1)), below=2, shift=0, loose=False, verbose=False, off=os.environ.get('OFF', '').split(), hard=True, plain=True, jobs=1, pl=int(os.environ.get('PL', 14)), aim={}, time=float(os.environ.get('TIME', 12)), extra=None)
    flat = {s: {tuple(c[2:]): C.KIND.get(c[1], 'R') for c in w['cells'] if c[0] == s} for s in range(len(W.segments))}; boxes = [tuple(map(int, b.split('x'))) for b in os.environ.get('BOX', '1x5,2x3,2x4,3x3,1x4').split(',')]; avoid = {b: [] for b in boxes}
    while time.time() < end and boxes:
        b = rng.choice(boxes); st, got, _, lay = V.solve(W, [arm], every, seconds=12, workers=1, weigh=True, limit={arm: load}, box=b, avoid=avoid[b], seed=rng.randrange(10 ** 6))
        if not got:
            if st == 'INFEASIBLE': boxes.remove(b)
            continue
        avoid[b].append(lay); n += 1; k = shape(*lay)
        if k in seen: continue
        seen.add(k); blocks, ps = lay; index = [i for i, p in enumerate(every) if p[2] & {arm}]; now = list(every); cells = {arm: {tuple(x[2:]): 'G' if x[1] == 'G' else 'R' for x in blocks}}
        for i, p in zip(index, ps): now[i] = (every[i][0], every[i][1], every[i][2], p[2])
        said = []; t = time.time()
        for new in order:
            core = sorted({*cells, *new}); index = [i for i, p in enumerate(now) if p[2] & set(core)]; L = {c[:2] for v in cells.values() for c in v} | {now[i][3] for i in index if now[i][2] & set(cells)}
            for _ in range(2 if len(new) == 1 else 1): L |= {(y + p, z + r) for y, z in L for p, r in V.E.SIDES}
            a.lanes = sorted(L); st, got, moved = C.step(W, core, new, {**cells, **{s: flat[s] for s in new}}, [now[i] for i in index], [feeds[i] for i in index], a, rng); said.append(st)
            if got is None: break
            cells = got
            for i, p in zip(index, moved): now[i] = p
        key = tuple(said); deep[key] = deep.get(key, 0) + 1; r = dict(box=b, said=said, sec=round(time.time() - t, 1), shape=k); open(out + '.jsonl', 'a').write(json.dumps(r) + '\n')
        if len([s for s in said if s not in ('INFEASIBLE', 'UNKNOWN')]) >= 1:
            core = sorted(cells); some = [p for p in now if p[2] & set(core)]; state = dict(cells={s: [[c, x] for c, x in v.items()] for s, v in cells.items()}, lanes=[p[3] for p in some], xs=[p[1] for p in some], core=core, slide={}, loads=C.loads(W, core, cells, some)); json.dump(state, open(f'{out}.{len(core)}_{j}_{n}.json', 'w'), default=list)
    return n, len(seen), {' '.join(k): v for k, v in deep.items()}, boxes
if __name__ == '__main__':
    n = int(os.environ.get('JOBS', 5))
    with ProcessPoolExecutor(n) as ex:
        for r in ex.map(worker, range(n)): print(*r, flush=True)
