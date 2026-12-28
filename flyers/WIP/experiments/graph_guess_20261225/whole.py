"""Makes whole flyers lighter in small steps, with all rules (tools/exact_layout.py --lazy): whole.py OUT SECONDS [FLYER ..]   (JOBS=5 PL=14 TIME=25 SLIDES=.25)
As lighten.py: one to three segments free; either one that is too heavy has to lose a block, or some blocks have to go elsewhere while nothing gets heavier (at most EXTRA=1 more block each while it is light). OUT/*.json: a pool per flyer that it began with; OUT/*.flyer: every one with fewer too many."""
import sys, os, json, time, random, glob, argparse, contextlib, io, subprocess
from concurrent.futures import ProcessPoolExecutor
sys.path.append(os.path.dirname(os.path.abspath(__file__)) + '/../pl14_theory_20261225'); import core as C, view as V, exact_layout as E
PL = int(os.environ.get('PL', 14)); TIME = float(os.environ.get('TIME', 25)); SLIDES = float(os.environ.get('SLIDES', .25)); EXTRA = int(os.environ.get('EXTRA', 1)); K = {}; FAM = {}
over = lambda l: sum(max(0, x - PL) for x in l)
def world(f):
    if f not in K: w, W = V.world(f); n = len(W.segments); K[f] = w, W, [g for g in E.symmetry(w, W) if g.names == list(range(n))][:1]
    return K[f]
def loads(W, state):
    cells = {}
    for s, k, *c in state['cells']: cells.setdefault(s, {})[tuple(c)] = C.KIND[k]
    l = C.loads(W, sorted(cells), cells, [(W.piston(q, (q['victim'], 'now', q['column'])), at[2], None, tuple(at[:2])) for q, at in state['pistons']]); return [l[s] for s in sorted(cells)]
def options(**more): return argparse.Namespace(**{**dict(exe=V.EXE, near=1, shift=0, pl=PL, time=TIME, jobs=1, seed=0, verbose=False, hard=False, part=False, fewest=False, pieces=False, case=None, slick=False, relays=True, quiet=True, no_hint=False, off=[], set='randomize_search=1', lazy=True, aim={}, leave=0, rounds=0), **more})
def save(out, d, l, state, up):
    n = f'{out}/{over(l)}_{sum(l)}_{int(time.time() * 100) % 10 ** 9}{random.randrange(100)}'; json.dump(dict(file=d, loads=l, up=up, cells=state['cells'], pistons=state['pistons']), open(n + '.json', 'w')); return n
def worker(a):
    out, sec, j = a; rng = random.Random(j + time.time()); end = time.time() + sec; count = {}
    while time.time() < end:
        fam = {}
        for n in glob.glob(out + '/*.json'): fam.setdefault(FAM.get(n) or FAM.setdefault(n, open(n).read(150).split('"')[3]), []).append(n)
        names = rng.choice(list(fam.values())); names.sort(key=lambda n: (*map(int, os.path.basename(n).split('_')[:2]), rng.random())); n = names[min(len(names) - 1, int(rng.expovariate(1 / 6)))]
        try: d = json.load(open(n))
        except ValueError: continue
        w, W, turns = world(d['file']); l = d['loads']; N = len(l); state = dict(cells=[tuple(c) for c in d['cells']], pistons=[(q, tuple(at)) for q, at in d['pistons']]); hot = [s for s in range(N) if l[s] > PL]
        if not hot: return count
        touch = lambda s: [z for z in range(N) if z != s and any({s, z} <= {q['victim']} | {y for r in q['roles'] for c in r['carry'] for y in c[1]} for q, _ in state['pistons'])]
        down = rng.random() < .5; s = rng.choice(hot) if down or rng.random() < .3 else rng.choice([z for h in hot for z in touch(h)]); free = {s}
        for _ in range(rng.choice([0, 0, 1, 1, 1, 2] if down else [0, 0, 1])): free.add(rng.choice(touch(rng.choice(sorted(free)))))
        aim = {z: max(l[z], min(PL, l[z] + EXTRA)) for z in free}
        if down: aim[s] = l[s] - 1
        slide = rng.random() < SLIDES; o = options(near=2 if len(free) == 1 else 1, shift=int(slide), aim=aim, leave=0 if down else rng.choice([1, 2, 3]))
        with contextlib.redirect_stdout(io.StringIO()): new, total, g = E.solve(o, rng, w, W, turns, list(range(N)), {z: turns[0] for z in range(N)}, state, sorted(free))
        k = f"{'down' if down else 'same'}{len(free)}{'s' if slide else ''} {'ok' if total is not None else g}"; count[k] = count.get(k, 0) + 1
        if total is None: continue
        g = loads(W, new); p = save(out, d['file'], g, new, n)
        if over(g) < over(l):
            with contextlib.redirect_stdout(io.StringIO()):
                try: E.write(options(flyer=d['file'], out=p + '.flyer'), new)
                except SystemExit as x: pass
            print(l, '>', g, sorted(free), 'slide' if slide else '', p, os.path.exists(p + '.flyer'), flush=True)
    return count
if __name__ == '__main__':
    out, sec = sys.argv[1], float(sys.argv[2]); os.makedirs(out, exist_ok=True); import bank
    for f in sys.argv[3:]: w, W, _ = world(f); save(out, f, bank.graph(f)[2], dict(cells=w['cells'], pistons=list(zip(w['pistons'], w['at']))), f)
    n = int(os.environ.get('JOBS', 5)); tot = {}
    with ProcessPoolExecutor(n) as ex:
        for c in ex.map(worker, [(out, sec, j) for j in range(n)]):
            for k, v in c.items(): tot[k] = tot.get(k, 0) + v
    print(dict(sorted(tot.items())))
