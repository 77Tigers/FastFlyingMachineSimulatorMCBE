"""Makes a few segments of flyers lighter together, blocks of all others gone: lighten.py OUT SECONDS [FLYER:hub,S,arm ..]   (JOBS=5 PL=14 TIME=10 SLIDES=.15)
core.py in small steps from what is there already: one or two (three) segments free; the limits are hard, one of the too heavy ones has to lose a block (a quick yes or no) or, for a change, all stay as heavy as they are but look different. OUT/*.json: every state that is at least as good as its parent; the best go on most often. Which moves were impossible: OUT/no.txt"""
import sys, os, json, time, random, glob, argparse
from concurrent.futures import ProcessPoolExecutor
sys.path.append(os.path.dirname(os.path.abspath(__file__)) + '/../pl14_theory_20261225'); import core as C, view as V
PL = int(os.environ.get('PL', 14)); TIME = float(os.environ.get('TIME', 10)); FAM = {}; SLIDES = float(os.environ.get('SLIDES', .15)); K = {}
def world(f, core):
    if (f, tuple(core)) not in K:
        w, W = V.world(f); P = V.pistons(w, W); every = V.freed(w, W, P); index = [i for i, p in enumerate(every) if p[2] & set(core)]; cells = {s: {tuple(c[2:]): C.KIND.get(c[1], 'R') for c in w['cells'] if c[0] == s} for s in core}; K[f, tuple(core)] = W, [every[i] for i in index], [V.feeder(W, w, P[i]) for i in index], cells
    return K[f, tuple(core)]
def value(l): return sum(max(0, x - PL) for x in l) + .05 * sum(l)
def load(n):
    d = json.load(open(n)); W, some, feeds, _ = world(d['file'], d['core']); return d, W, [(p[0], x, p[2], tuple(l)) for p, x, l in zip(some, d['xs'], d['lanes'])], feeds, {int(s): {tuple(c): k for c, k in v} for s, v in d['cells'].items()}
def save(out, f, core, cells, some, l, up): 
    n = f'{out}/{sum(max(0, x - PL) for x in l.values())}_{sum(l.values())}_{int(time.time() * 100) % 10 ** 9}{random.randrange(100)}.json'; json.dump(dict(file=f, core=core, cells={s: [[c, k] for c, k in v.items()] for s, v in cells.items()}, lanes=[p[3] for p in some], xs=[p[1] for p in some], loads=[l[s] for s in core], up=up), open(n, 'w')); return n
def worker(a):
    out, sec, j = a; rng = random.Random(j + time.time()); end = time.time() + sec; count = {}
    while time.time() < end:
        fam = {}
        for n in glob.glob(out + '/*.json'): fam.setdefault(FAM.get(n) or FAM.setdefault(n, open(n).read(120).split('"')[3]), []).append(n)
        names = rng.choice(list(fam.values())); names.sort(key=lambda n: (*map(int, os.path.basename(n).split('_')[:2]), rng.random())); n = names[min(len(names) - 1, int(rng.expovariate(1 / 5)))]
        try: d, W, some, feeds, cells = load(n)
        except ValueError: continue
        core = d['core']; l = dict(zip(core, d['loads'])); hot = [s for s in core if l[s] > PL]; aim = {s: max(PL, l[s]) for s in core}; down = bool(hot) and rng.random() < .6
        s = rng.choice(hot or core); free = {s} | set(rng.sample(core, rng.choice([0, 0, 0, 1, 1, 1, 2] if down else [0, 0, 1])))
        if down: aim[s] -= 1
        slide = rng.random() < SLIDES; o = argparse.Namespace(near=2 if len(free) == 1 or rng.random() < .2 else 1, margin=rng.choice([1, 1, 2]), below=2, shift=int(slide), loose=False, verbose=False, off=[], hard=True, plain=True, lazy=os.environ.get('LAZY', '1') == '1', jobs=1, pl=PL, aim=aim, time=TIME, extra=None)
        st, new, moved = C.step(W, core, sorted(free), cells, some, feeds, o, rng); k = ('down' if down else 'same') + str(len(free)) + ('s' if slide else ''), st; count[k] = count.get(k, 0) + 1
        if new is None: continue
        g = C.loads(W, core, new, moved)
        if value(g.values()) <= value(l.values()) + (0 if down else .11) and (new != cells or moved != some):
            save(out, d['file'], core, new, moved, g, n)
            if sum(max(0, x - PL) for x in g.values()) < sum(max(0, x - PL) for x in l.values()): print(list(l.values()), '>', list(g.values()), sorted(free), 'slide' if slide else '', flush=True)
    return count
if __name__ == '__main__':
    out, sec = sys.argv[1], float(sys.argv[2]); os.makedirs(out, exist_ok=True)
    for a in sys.argv[3:]:
        f, c = a.rsplit(':', 1); core = list(map(int, c.split(','))); W, some, feeds, cells = world(f, core); save(out, f, core, cells, some, C.loads(W, core, cells, some), f)
    n = int(os.environ.get('JOBS', 5)); tot = {}
    with ProcessPoolExecutor(n) as ex:
        for c in ex.map(worker, [(out, sec, j) for j in range(n)]):
            for k, v in c.items(): tot[k] = tot.get(k, 0) + v
    print({' '.join(k): v for k, v in sorted(tot.items())}); print(*sorted(map(os.path.basename, glob.glob(out + '/*.json')), key=lambda n: tuple(map(int, n.split('_')[:2])))[:4])
