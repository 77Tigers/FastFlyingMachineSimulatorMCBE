"""Puts states of lighten.py right whose segments are in pieces (until 20:30 the cuts of core.py let glue behind a rod or an observer count as held): repair.py OUT SECONDS STATE ..   The torn segments free, with as little more as it takes; the good ones go to OUT."""
import sys, os, time, random, argparse, glob, shutil
from concurrent.futures import ProcessPoolExecutor
import lighten as L, core as C
def one(a):
    out, n, sec = a; d, W, some, feeds, cells = L.load(n); core = d['core']; bad = [s for s in core if L.torn({s: cells[s]})]; l = dict(zip(core, d['loads']))
    if not bad: shutil.copy(n, out); return n, 'whole', d['loads']
    no = L.dark(W, core, cells, some, feeds); ask = [{-1} if i in no and not some[i][2] & set(bad) else g for i, g in enumerate(feeds)]
    for more in range(5):
        o = argparse.Namespace(near=1, margin=1, below=2, shift=0, loose=False, verbose=False, off=[], hard=True, plain=True, lazy=True, jobs=1, pl=L.PL, aim={s: max(L.PL, l[s]) + more for s in core}, time=sec, extra=None, leave=0)
        st, new, moved = C.step(W, core, bad, cells, some, ask, o, random.Random(1))
        if new: g = C.loads(W, core, new, moved); no = L.dark(W, core, new, moved, feeds); L.save(out, d['file'], core, new, moved, g, n, len(no)); return n, bad, more, list(g.values()), len(no), 'torn', L.torn(new)
    return n, bad, st
if __name__ == '__main__':
    os.makedirs(sys.argv[1], exist_ok=True)
    with ProcessPoolExecutor(5) as ex:
        for r in ex.map(one, [(sys.argv[1], n, float(sys.argv[2])) for n in sys.argv[3:]]): print(*r, flush=True)
