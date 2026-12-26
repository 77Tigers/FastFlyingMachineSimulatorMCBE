"""Adds a segment to the states of lighten.py: front.py FROM TO SEGMENT SECONDS [LIMIT 18]   (JOBS=5 TIME=25 MOST=1: from states with at most so many too many)
The blocks that are there stay, or (every second time) one that touches the new one is free too. The new one may weigh LIMIT; lighten.py TO then goes on."""
import sys, os, json, time, random, glob, argparse
from concurrent.futures import ProcessPoolExecutor
import lighten as L, core as C, view as V
def one(a):
    n, out, new, limit, j = a; d = json.load(open(n)); rng = random.Random(j + time.time()); old = d['core']; core = old + [new]; W, some, feeds, flat = L.world(d['file'], core); done = iter(zip(d['xs'], d['lanes'])); cells = {int(s): {tuple(c): k for c, k in v} for s, v in d['cells'].items()} | {new: flat[new]}
    some = [(p[0], *(lambda x, l: (x, p[2], tuple(l)))(*next(done))) if p[2] & set(old) else p for p in some]; free = [new]; near = [s for s in old if any({s, new} <= p[2] for p in some)]
    if j % 2: free.append(rng.choice(near))
    l = dict(zip(old, d['loads'])); o = argparse.Namespace(near=2 if len(free) == 1 else 1, margin=2, below=2, shift=0, loose=False, verbose=False, off=[], hard=True, plain=True, lazy=True, jobs=1, pl=14, aim={s: max(14, v) for s, v in l.items()} | {new: limit}, time=float(os.environ.get('TIME', 25)), extra=None)
    no = L.dark(W, core, {**cells, new: {}}, some, feeds); ask = [{-1} if i in no and not some[i][2] & set(free) else g for i, g in enumerate(feeds)]  # those without power that nothing free touches stay so
    t = time.time(); st, got, moved = C.step(W, core, sorted(free), cells, some, ask, o, rng)
    if got is None: return f'{free} {st} {time.time() - t:.0f} s'
    g = C.loads(W, core, got, moved); L.save(out, d['file'], core, got, moved, g, n, len(L.dark(W, core, got, moved, feeds))); return f'{free} FOUND {list(g.values())} {time.time() - t:.0f} s'
if __name__ == '__main__':
    src, out, new, sec = sys.argv[1], sys.argv[2], int(sys.argv[3]), float(sys.argv[4]); limit = int((sys.argv[5:] or [18])[0]); os.makedirs(out, exist_ok=True); end = time.time() + sec; n = int(os.environ.get('JOBS', 5)); file = os.environ.get('FILE', '')
    names = sorted((f for f in glob.glob(src + '/*.json') if int(os.path.basename(f).split('_')[0]) <= int(os.environ.get('MOST', 1)) and file in json.load(open(f))['file']), key=lambda f: tuple(map(int, os.path.basename(f).split('_')[:2]))); print(len(names), 'states', flush=True)
    from collections import Counter; c = Counter(); j = 0
    with ProcessPoolExecutor(n) as ex:
        while time.time() < end and names:
            for r in ex.map(one, [(names[(j + i) % len(names)], out, new, limit, (j + i) // len(names) + (j + i)) for i in range(n)]): c[' '.join(r.split()[:-2])] += 1
            j += n
    print(*c.items(), sep='\n')
