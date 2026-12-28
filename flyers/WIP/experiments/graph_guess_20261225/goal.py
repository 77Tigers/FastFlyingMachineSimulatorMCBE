"""Asks for the end at once: goal.py STATE SECONDS [JOBS]   All segments of the state at PL, all power, for every way to choose the free ones and some boxes (lanes and planes around, pistons one plane further): quick ones first. What is found is saved beside the state."""
import sys, os, json, time, random, argparse, itertools
from concurrent.futures import ProcessPoolExecutor
import lighten as L, core as C
def one(a):
    n, free, near, margin, shift, sec = a; d, W, some, feeds, cells = L.load(n); core = d['core']; t = time.time()
    o = argparse.Namespace(near=near, margin=margin, below=2, shift=shift, loose=False, verbose=False, off=[], hard=True, plain=True, lazy=True, jobs=1, pl=L.PL, aim={z: L.PL for z in core}, time=sec, extra=None, leave=0)
    st, new, moved = C.step(W, core, sorted(free), cells, some, feeds, o, random.Random(t)); out = f'{free} near {near} margin {margin} shift {shift}: {st} {time.time() - t:.0f} s'
    if new is None: return out
    g = C.loads(W, core, new, moved); no = L.dark(W, core, new, moved, feeds); return out + f' {list(g.values())} dark {len(no)} ' + L.save(os.path.dirname(n), d['file'], core, new, moved, g, n, len(no))
if __name__ == '__main__':
    n, sec = sys.argv[1], float(sys.argv[2]); d, W, some, feeds, cells = L.load(n); core = d['core']; no = L.dark(W, core, cells, some, feeds); hot = [s for s, l in zip(core, d['loads']) if l > L.PL]
    sets = [f for k in range(1, len(core) + 1) for f in itertools.combinations(core, k) if set(hot) <= set(f) and all(some[i][2] & set(f) for i in no)]; print(d['loads'], 'dark', [(some[i][0].victim, some[i][0].sticky) for i in no], len(sets), 'sets', flush=True)
    jobs = sorted(((n, f, near, margin, shift, sec) for f in sets for near, margin, shift in [(1, 1, 0), (2, 2, 0), (1, 1, 1), (2, 2, 1)]), key=lambda j: len(j[1]) * j[2] * (1 + j[4]))
    with ProcessPoolExecutor(int((sys.argv[3:] or [5])[0])) as ex:
        for r in ex.map(one, jobs): print(r, flush=True)
