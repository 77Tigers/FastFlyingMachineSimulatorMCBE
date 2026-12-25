"""Shares the reach of the loop of a flyer in small steps: creep.py OUT SECONDS FLYER:hub,S,arm ..   (JOBS=5 TIME=15 FAR=2 MORE=0)
One pusher of the arm after another goes one plane nearer to where the arm pushes the hub, until each went FAR planes; S and the arm (now and then the hub) are free. Nothing may weigh more than PL, or than it does in the flyer (and MORE).
In between steps in which only blocks move. OUT/*.json are states for lighten.py; the names begin with the planes that are still to go, so that is what they are ranked by, then by how much is too many."""
import sys, os, json, time, random, argparse, glob
from concurrent.futures import ProcessPoolExecutor
import lighten as L, core as C
FAR, TIME, MORE = int(os.environ.get('FAR', 2)), float(os.environ.get('TIME', 15)), int(os.environ.get('MORE', 0)); over = lambda l: sum(max(0, x - L.PL) for x in l)
def plan(f, core):
    """The pushers of the arm that S brings, and the way they have to go"""
    hub, S, arm = core[:3]; W, some, _, cells = L.world(f, core); mine = lambda v, s: [i for i, p in enumerate(some) if p[0].victim == v and not p[0].sticky and s in p[2]]; mid = lambda k: sum(some[i][1] for i in k) / len(k)
    push, on = mine(arm, S), mine(hub, arm); return push, 1 if mid(on) > mid(push) else -1, [p[1] for p in some], C.loads(W, core, cells, some)
def left(d): push, way, xs, _ = plan(d['file'], d['core']); return sum(max(0, FAR - way * (d['xs'][i] - xs[i])) for i in push)
def keep(out, f, core, new, moved, g, up, no):
    n = L.save(out, f, core, new, moved, g, up, no); to = f"{out}/{left(json.load(open(n))):02d}_{os.path.basename(n)}"; os.replace(n, to); return to
def worker(a):
    out, sec, j = a; rng = random.Random(j + time.time()); end = time.time() + sec; count = {}
    while time.time() < end:
        fam = {}
        for n in glob.glob(out + '/*.json'): fam.setdefault(L.FAM.get(n) or L.FAM.setdefault(n, open(n).read(120).split('"')[3]), []).append(n)
        names = rng.choice(list(fam.values())); names.sort(key=lambda n: (*map(int, os.path.basename(n).split('_')[:3]), rng.random())); n = names[min(len(names) - 1, int(rng.expovariate(1 / 3)))]
        d, W, some, feeds, cells = L.load(n); core = d['core']; hub, S, arm = core[:3]; push, way, xs, first = plan(d['file'], core); l = dict(zip(core, d['loads'])); togo = [i for i in push if way * (some[i][1] - xs[i]) < FAR]
        go = bool(togo) and rng.random() < .7; free = {S, arm} if go else set(rng.sample(core, rng.choice([1, 1, 2]))); free |= {hub} if go and rng.random() < .3 else set(); one = rng.choice(togo) if go else None
        pull = [i for i, p in enumerate(some) if p[0].sticky and p[2] & free]; slides = {i: range(-1, 2) for i in pull if go and rng.random() < .5} | {i: [0] for i in push} | ({one: [way]} if go else {})
        if go: some = [(p[0], p[1] + way, *p[2:]) if i == one else p for i, p in enumerate(some)]; slides[one] = [0]
        top = {s: max(L.PL, first[s]) + MORE for s in core}; no = L.dark(W, core, cells, some, feeds) if not go else []
        o = argparse.Namespace(near=1, margin=2 if go else 1, below=2, shift=0, slides=slides, loose=False, verbose=False, off=[], hard=True, plain=True, whole=rng.choice(L.HOW), jobs=1, pl=L.PL, aim=top if go else {s: max(L.PL, l[s]) for s in core}, time=TIME, extra=None, leave=0 if go else rng.choice([1, 2, 3]))
        st, new, moved = C.step(W, core, sorted(free), cells, some, feeds, o, rng); k = ('go' if go else 'same') + str(len(free)) + ' ' + st; count[k] = count.get(k, 0) + 1
        if new is None: continue
        g = C.loads(W, core, new, moved); to = keep(out, d['file'], core, new, moved, g, n, len(L.dark(W, core, new, moved, feeds)))
        if go: print(os.path.basename(d['file'])[:30], list(l.values()), '>', list(g.values()), os.path.basename(to), flush=True)
    return count
if __name__ == '__main__':
    out, sec = sys.argv[1], float(sys.argv[2]); os.makedirs(out, exist_ok=True)
    for a in sys.argv[3:]:
        f, c = a.rsplit(':', 1); core = list(map(int, c.split(','))); W, some, feeds, cells = L.world(f, core); print(keep(out, f, core, cells, some, C.loads(W, core, cells, some), f, 0))
    n = int(os.environ.get('JOBS', 5)); tot = {}
    with ProcessPoolExecutor(n) as ex:
        for c in ex.map(worker, [(out, sec, j) for j in range(n)]):
            for k, v in c.items(): tot[k] = tot.get(k, 0) + v
    print(dict(sorted(tot.items())))
