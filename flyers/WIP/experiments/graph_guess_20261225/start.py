"""A flyer file with the segments of a state (lighten.py) and all others as they were in its flyer, as a start for the builder: start.py STATE OUT.flyer   It need not fly: `graph-construct read` says what the builder builds anew."""
import sys, json, argparse, subprocess
import lighten as L, core as C, view as V, exact_layout as E
d = json.load(open(sys.argv[1])); f = d['file']; w, W = V.world(f); P = V.pistons(w, W); core = set(d['core']); every = V.freed(w, W, P); names = {v: k for k, v in C.KIND.items()}; done = iter(zip(d['xs'], d['lanes'])); at = []
for (q, x, who, l), (_, x0, *_) in zip(every, P):
    if who & core: x1, l1 = next(done); at.append((*l1, x0 + x1 - x))
    else: at.append((*l, x0))
cells = [(int(s), names[k], *c) for s, v in d['cells'].items() for c, k in v] + [tuple(c) for c in w['cells'] if c[0] not in core]
E.write(argparse.Namespace(flyer=f, out=sys.argv[2], exe=V.EXE), dict(cells=cells, pistons=list(zip(w['pistons'], at))))
