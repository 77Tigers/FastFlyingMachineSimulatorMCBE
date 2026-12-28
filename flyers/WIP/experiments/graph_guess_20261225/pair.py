"""One segment in a small box (all that fits in its few blocks) and others beside it, together: pair.py FLYER ARM OTHERS SECONDS OUT [PL 14] [--margin 1] [--ring 2] [--box 1x4,2x3 ..] [--slide 3p:-1 ..] [--off power ..]
As armbox.py, but with core.py, so with power and clashes. x and time as in the flyer but for the slides. OUT.txt keeps the answers; a layout goes to OUT_BOX.json (a state for assemble.py)."""
import sys, os, json, time, random, argparse
from concurrent.futures import ProcessPoolExecutor
sys.path.append(os.path.dirname(os.path.abspath(__file__)) + '/../pl14_theory_20261225'); import core as C, view as V
def options():
    p = argparse.ArgumentParser(); add = p.add_argument; add('flyer'); add('arm', type=int); add('others'); add('seconds', type=float); add('out'); add('pl', type=int, nargs='?', default=14); add('--margin', type=int, default=1); add('--ring', type=int, default=2); add('--box', default='1x4,1x5,2x3,2x4,3x3'); add('--slide', nargs='*', default=[]); add('--off', nargs='*', default=[]); add('--jobs', type=int, default=5); add('--each', type=int, default=1); return p.parse_args()
def one(job):
    o, box, seed = job; b = tuple(map(int, box.split('x'))); w, W = V.world(o.flyer); P = V.pistons(w, W); every = V.freed(w, W, P); feeds = [V.feeder(W, w, q, True) for q in P]; by = {m.split(':')[0]: int(m.split(':')[1]) for m in o.slide}
    every = [(q, x + by.get(f"{q.victim}{'l' if q.sticky else 'p'}", 0), who, l) for q, x, who, l in every]; new = [o.arm] + list(map(int, o.others.split(','))) if o.others != '-' else [o.arm]
    flat = {s: {tuple(c[2:]): C.KIND.get(c[1], 'R') for c in w['cells'] if c[0] == s} for s in new}; core = sorted(new); index = [i for i, p in enumerate(every) if p[2] & set(core)]; r = o.ring
    a = argparse.Namespace(near=0, margin=o.margin, below=2, shift=0, loose=False, verbose=False, off=o.off, hard=True, plain=True, jobs=o.each, pl=o.pl, aim={}, time=o.seconds, extra=None, only={o.arm: {(y, z) for y in range(b[0]) for z in range(b[1])}})
    a.lanes = [(y, z) for y in range(-r, b[0] + r) for z in range(-r, b[1] + r)]; t = time.time(); st, got, mv = C.step(W, core, new, flat, [every[i] for i in index], [feeds[i] for i in index], a, random.Random(seed))
    if got: json.dump(dict(cells={s: [[c, x] for c, x in v.items()] for s, v in got.items()}, lanes=[p[3] for p in mv], xs=[p[1] for p in mv], core=core, slide=by, loads=C.loads(W, core, got, mv)), open(f'{o.out}_{box}.json', 'w'))
    said = f"{os.path.basename(o.flyer)[:40]} {new} pl{o.pl} {' '.join(o.slide)} {' '.join('without ' + x for x in o.off)} ring {r} margin {o.margin} box {box}: {st} {got and C.loads(W, core, got, mv)} {time.time() - t:.0f} s"; open(o.out + '.txt', 'a').write(said + '\n'); return said
if __name__ == '__main__':
    o = options()
    with ProcessPoolExecutor(o.jobs) as ex:
        for r in ex.map(one, [(o, b, i) for i, b in enumerate(o.box.split(','))]): print(r, flush=True)
