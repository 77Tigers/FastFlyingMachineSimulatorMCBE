"""Shares the reach of a light loop from a flyer: slide.py OUT SECONDS FLYER:hub,S,arm ..   (JOBS=5 THREADS=1 PLANES=1,2,3 ARM=0 S=0 LAZY=1)
All pushers of the arm stand 1, 2 or 3 planes nearer to where the arm pushes the hub, S and the arm (or all three) are free. S may weigh PL (and S more), the arm as much as before (less ARM), the hub PL or what it has. What is found goes to OUT for lighten.py."""
import sys, os, time, random, argparse
from concurrent.futures import ProcessPoolExecutor
import lighten as L, core as C
def one(a):
    out, f, core, by, free, near, sec = a; hub, S, arm = core; W, some, feeds, cells = L.world(f, core); l = C.loads(W, core, cells, some); t = time.time(); mine = lambda v, s: [i for i, p in enumerate(some) if p[0].victim == v and not p[0].sticky and s in p[2]]
    push, on = mine(arm, S), mine(hub, arm); way = 1 if sum(some[i][1] for i in on) / len(on) > sum(some[i][1] for i in push) / len(push) else -1
    pull = [i for i, p in enumerate(some) if p[0].victim == arm and p[0].sticky]
    start = [(p[0], p[1] + way * by if i in push else p[1], *p[2:]) for i, p in enumerate(some)]  # there already, the solver looks for lanes
    o = argparse.Namespace(near=near, margin=by + 1, below=2, shift=0, slides={i: range(-1, 2) for i in pull}, loose=False, verbose=False, off=[], hard=True, plain=True, lazy=os.environ.get('LAZY', '1') == '1', jobs=int(os.environ.get('THREADS', 1)), pl=L.PL, aim={hub: max(L.PL, l[hub]), S: L.PL + int(os.environ.get('S', 0)), arm: l[arm] - int(os.environ.get('ARM', 0))}, time=sec, extra=None, leave=0)
    st, new, moved = C.step(W, core, sorted(free), cells, start, feeds, o, random.Random(t)); head = f'{os.path.basename(f)[:40]} {list(l.values())} planes {way * by} free {len(free)} near {near}: {st} {time.time() - t:.0f} s'
    if new is None: return head
    g = C.loads(W, core, new, moved); no = L.dark(W, core, new, moved, feeds); L.save(out, f, core, new, moved, g, f, len(no)); return head + f' FOUND {list(g.values())} dark {len(no)} torn {L.torn(new)}'
if __name__ == '__main__':
    out, sec = sys.argv[1], float(sys.argv[2]); os.makedirs(out, exist_ok=True); jobs = []
    for by in map(int, os.environ.get('PLANES', '1,2,3').split(',')):
        for near in (1, 2):
            for a in sys.argv[3:]:
                f, c = a.rsplit(':', 1); core = list(map(int, c.split(','))); jobs += [(out, f, core, by, free, near, sec) for free in (core[1:], core)]
    jobs.sort(key=lambda j: (j[5], len(j[4])))
    with ProcessPoolExecutor(int(os.environ.get('JOBS', 5))) as ex:
        for r in ex.map(one, jobs): print(r, flush=True)
