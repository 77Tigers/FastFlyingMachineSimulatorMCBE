"""Makes a few segments of flyers lighter together, blocks of all others gone: lighten.py OUT SECONDS [FLYER:hub,S,arm ..]   (JOBS=5 PL=14 TIME=10 SLIDES=.15 GOAL=.3)
core.py in small steps from what is there already: one or two (three) segments free; the limits are hard, one of the too heavy ones has to lose a block (a quick yes or no) or, for a change, all stay as heavy as they are but look different. OUT/*.json: every state that is at least as good as its parent; the best go on most often. GOAL: so often it asks for the end at once (all at PL, all power, three times as long) when only one is too many"""
import sys, os, json, time, random, glob, argparse
from concurrent.futures import ProcessPoolExecutor
sys.path.append(os.path.dirname(os.path.abspath(__file__)) + '/../pl14_theory_20261225'); import core as C, view as V
PL = int(os.environ.get('PL', 14)); TIME = float(os.environ.get('TIME', 10)); FAM = {}; SLIDES = float(os.environ.get('SLIDES', .15)); GOAL = float(os.environ.get('GOAL', .3)); HOW = os.environ.get('HOW', 'cuts,tree').split(','); K = {}
def world(f, core):
    if (f, tuple(core)) not in K:
        w, W = V.world(f); P = V.pistons(w, W); every = V.freed(w, W, P); index = [i for i, p in enumerate(every) if p[2] & set(core)]; F = [V.feeder(W, w, p, True) for p in P]; kind = lambda p: (p[0].victim, p[0].sticky)
        for i, p in enumerate(P):  # it does not know what powers it: then the same as those beside it
            if F[i] == {-1}: F[i] = next((F[j] for j, o in enumerate(P) if kind(o) == kind(p) and F[j] != {-1}), F[i])
        cells = {s: {tuple(c[2:]): C.KIND.get(c[1], 'R') for c in w['cells'] if c[0] == s} for s in core}; K[f, tuple(core)] = W, [every[i] for i in index], [F[i] for i in index], cells
    return K[f, tuple(core)]
def value(l): return sum(max(0, x - PL) for x in l) + .05 * sum(l)
def dark(W, core, cells, some, feeds):
    """Pistons without power for some shot, though the segment is there that should give it"""
    src = V.sources(W, {s: cells[s] for s in core})
    return [i for i, (q, x, _, l) in enumerate(some) if feeds[i] <= set(core) and not all(V.lights(W, src, q, x, l, r, shot) for r in q.roles for shot in r.shots)]
def torn(cells):
    """How many pieces of glue each segment has too many: only glue takes along what is behind it"""
    return sum(C.E.in_pieces([('Glue', *c) for c, k in v.items() if k == 'G']) - 1 for v in cells.values())
def load(n):
    d = json.load(open(n)); W, some, feeds, _ = world(d['file'], d['core']); return d, W, [(p[0], x, p[2], tuple(l)) for p, x, l in zip(some, d['xs'], d['lanes'])], feeds, {int(s): {tuple(c): k for c, k in v} for s, v in d['cells'].items()}
def save(out, f, core, cells, some, l, up, no=0): 
    n = f'{out}/{no + sum(max(0, x - PL) for x in l.values())}_{sum(l.values())}_{int(time.time() * 100) % 10 ** 9}{random.randrange(100)}.json'; json.dump(dict(file=f, core=core, cells={s: [[c, k] for c, k in v.items()] for s, v in cells.items()}, lanes=[p[3] for p in some], xs=[p[1] for p in some], loads=[l[s] for s in core], up=up), open(n, 'w')); return n
def worker(a):
    out, sec, j = a; rng = random.Random(j + time.time()); end = time.time() + sec; count = {}
    while time.time() < end:
        fam = {}
        for n in glob.glob(out + '/*.json'): fam.setdefault(FAM.get(n) or FAM.setdefault(n, open(n).read(120).split('"')[3]), []).append(n)
        names = rng.choice(list(fam.values())); names.sort(key=lambda n: (*map(int, os.path.basename(n).split('_')[:2]), rng.random())); n = names[min(len(names) - 1, int(rng.expovariate(1 / 5)))]
        try: d, W, some, feeds, cells = load(n)
        except ValueError: continue
        core = d['core']; no = dark(W, core, cells, some, feeds); l = dict(zip(core, d['loads'])); hot = [s for s in core if l[s] > PL] + [z for i in no for z in some[i][2] if z in core]; aim = {s: max(PL, l[s]) for s in core}; down = bool(hot) and rng.random() < .6
        s = rng.choice(hot or core); goal = down and len(no) + sum(max(0, x - PL) for x in l.values()) <= 1 and rng.random() < GOAL; aim = {z: PL for z in core} if goal else {z: max(aim[z], l[z] + 1) for z in core} if no and l.get(s, 0) <= PL else aim; free = {s} | set(rng.sample(core, rng.choice([0] * 6 + [1] * 3 + [2] if down else [0, 0, 0, 0, 1])))
        if goal: free |= {z for z in core if l[z] > PL} | {z for i in no for z in list(some[i][2] & set(core))[:1] if not some[i][2] & free}  # all that is wrong at once
        elif down and l[s] > PL: aim[s] -= 1
        ask = [{-1} if i in no and not some[i][2] & free else g for i, g in enumerate(feeds)]
        slide = rng.random() < SLIDES; o = argparse.Namespace(near=2 if len(free) == 1 or rng.random() < .2 else 1, margin=rng.choice([1, 1, 2]), below=2, shift=int(slide), loose=False, verbose=False, off=[], hard=True, plain=True, whole=rng.choice(HOW), jobs=1, pl=PL, aim=aim, time=TIME * (3 if goal else 1), extra=None, leave=0 if down else rng.choice([1, 2, 3, 4]))
        st, new, moved = C.step(W, core, sorted(free), cells, some, ask, o, rng); k = ('goal' if goal else 'down' if down else 'same') + str(len(free)) + ('s' if slide else ''), st; count[k] = count.get(k, 0) + 1
        if new is None: continue
        g = C.loads(W, core, new, moved)
        now = len(dark(W, core, new, moved, feeds)); better = now + sum(max(0, x - PL) for x in g.values()) < len(no) + sum(max(0, x - PL) for x in l.values())
        if better or now <= len(no) and value(g.values()) <= value(l.values()) + (0 if down else .06) and (new != cells or moved != some):
            save(out, d['file'], core, new, moved, g, n, now)
            if better: print(list(l.values()), len(no), 'dark >', list(g.values()), now, sorted(free), 'slide' if slide else '', flush=True)
    return count
if __name__ == '__main__':
    out, sec = sys.argv[1], float(sys.argv[2]); os.makedirs(out, exist_ok=True)
    for a in sys.argv[3:]:
        f, c = a.rsplit(':', 1); core = list(map(int, c.split(','))); W, some, feeds, cells = world(f, core); save(out, f, core, cells, some, C.loads(W, core, cells, some), f, len(dark(W, core, cells, some, feeds)))
    n = int(os.environ.get('JOBS', 5)); tot = {}
    with ProcessPoolExecutor(n) as ex:
        for c in ex.map(worker, [(out, sec, j) for j in range(n)]):
            for k, v in c.items(): tot[k] = tot.get(k, 0) + v
    print({' '.join(k): v for k, v in sorted(tot.items())}); print(*sorted(map(os.path.basename, glob.glob(out + '/*.json')), key=lambda n: tuple(map(int, n.split('_')[:2])))[:4])
