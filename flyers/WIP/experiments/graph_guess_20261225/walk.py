"""Many quick steps with a loop alone, one segment at a time: walk.py OUT SECONDS STATE|FLYER:hub,S,arm ..   (JOBS=5 TIME=6 PL=14 PUSH=.15)
Each process walks by itself: a segment gets another layout that is as heavy (now and then with a piston a plane further, which also frees who touches it), then every segment that is too heavy is asked for one block less; most of those questions are proven impossible within a second or two.
PUSH: so often a segment that is light enough may get a block more and one that is too heavy has to give one in the same step (two free). OUT/*.json: the best of each walk."""
import sys, os, json, time, random, argparse, glob, collections
from concurrent.futures import ProcessPoolExecutor
import lighten as L, core as C
TIME = float(os.environ.get('TIME', 6)); PUSH = float(os.environ.get('PUSH', .15))
def ask(W, core, free, cells, some, feeds, aim, rng, leave, near=1, shift=0, sec=TIME):
    o = argparse.Namespace(near=near, margin=1, below=2, shift=shift, loose=False, verbose=False, off=[], hard=True, plain=True, whole='cuts' if rng.random() < .6 else 'tree', jobs=1, pl=L.PL, aim=aim, time=sec, extra=None, leave=leave)
    return C.step(W, core, sorted(free), cells, some, feeds, o, rng)
def worker(a):
    out, sec, starts, j = a; rng = random.Random(j * 77 + time.time()); end = time.time() + sec; count = collections.Counter(); n = starts[j % len(starts)]; over = lambda l: sum(max(0, x - L.PL) for x in l.values())
    d, W, some, feeds, cells = L.load(n); core = d['core']; l = dict(zip(core, d['loads'])); best = over(l), sum(l.values())
    while time.time() < end and over(l):
        s = rng.choice(core); shift = int(rng.random() < .15); free = {s} if rng.random() > PUSH else set(rng.sample(core, 2)); top = {z: max(L.PL, l[z]) for z in core}
        st, new, moved = ask(W, core, free, cells, some, feeds, top, rng, rng.choice([1, 2, 3, 5, 7]), rng.choice([1, 1, 2]), shift); count[f'same{len(free)} {st}'] += 1
        if new is None: continue
        cells, some, l = new, moved, C.loads(W, core, new, moved); hot = [z for z in core if l[z] > L.PL]
        while hot:
            z = hot.pop(); st, new, moved = ask(W, core, {z}, cells, some, feeds, {**{y: max(L.PL, l[y]) for y in core}, z: l[z] - 1}, rng, 0); count['down ' + st] += 1
            if new: cells, some, l = new, moved, C.loads(W, core, new, moved); hot = [z for z in core if l[z] > L.PL]
        now = over(l), sum(l.values())
        if now < best: best = now; print(os.path.basename(d['file'])[:20], d['loads'], '>', list(l.values()), L.save(out, d['file'], core, cells, some, l, n, len(L.dark(W, core, cells, some, feeds))), flush=True)
    return count
if __name__ == '__main__':
    out, sec = sys.argv[1], float(sys.argv[2]); os.makedirs(out, exist_ok=True); starts = []
    for a in sys.argv[3:]:
        if a.endswith('.json'): starts.append(a); continue
        f, c = a.rsplit(':', 1); core = list(map(int, c.split(','))); W, some, feeds, cells = L.world(f, core); starts.append(L.save(out, f, core, cells, some, C.loads(W, core, cells, some), f))
    n = int(os.environ.get('JOBS', 5)); tot = collections.Counter()
    with ProcessPoolExecutor(n) as ex:
        for c in ex.map(worker, [(out, sec, starts, j) for j in range(n)]): tot += c
    print(dict(sorted(tot.items())))
