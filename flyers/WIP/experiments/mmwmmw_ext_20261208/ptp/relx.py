"""Relative x of a predecessor's pistons seen from its successor (push-then-pull ring), per contact-offset set XS:
forced carries (f+5: only the successor) vs optional (f+2: successor or the predecessor's predecessor).
A successor cell in the pred's free column at relative x touches both pred lanes there.  K glue spans x0..x0+2
(RBs at x0-1, x0+3).  python relx.py"""
import itertools, collections, sys
from gen2 import build
def word(r): return tuple(0 if t % 3 == r else 1 for t in range(6))
out = []
for xs in itertools.product(range(-2, 3), repeat=3):
    if xs[0] != 0: continue
    geom = [(f'X{j}', j, 'S' if j % 2 == 0 else 'H', (3 * j, 0), (3 * j, 1), xs[j], (3 * j + 1, 0)) for j in range(3)]
    d = build(geom); P = d.instantiate()
    res = {}
    for j in range(3):
        pred = f'X{(j - 1) % 3}'; B = d.bodies[f'X{j}']
        forced, opt = set(), set()
        for p in P:
            if not p.name.startswith(pred): continue
            for t in range(6):
                if not B.word[t] or p.frozen(t): continue
                k = (t - p.f) % 6
                rel = p.P[t][0] - B.D[t] - xs[j]
                if k == 5: forced.add((p.name[-2:], t, rel))
                if k == 2: opt.add((p.name[-2:], t, rel))
        res[j] = (sorted(forced), sorted(opt))
    fx = {j: sorted({r for _, _, r in res[j][0]}) for j in range(3)}
    ox = {j: sorted({r for _, _, r in res[j][1]}) for j in range(3)}
    clash = {j: sorted(set(fx[j]) & set(ox[j])) for j in range(3)}
    out.append((xs, fx, ox, clash))
for o in out: print(o)
