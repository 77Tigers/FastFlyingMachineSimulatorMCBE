"""Feed-forward screw chain: X_n's pistons carried by X_{n-1} (E role) and X_{n-2} (C role).
Template X0 carries X1 (E kit) and X2 (C kit).  Same pad offsets as the neighbour ring (C kit victim is class 2
either way), but X2 has X0's material, so C pads may not touch X2's glue."""
import sys, itertools, time
from nb import *
from kits import *
from join import errs

def build_kit_ff(delta, var, oc, cshift=2):
    o1 = victim_rel(delta, 1); o2 = victim_rel(delta, cshift)
    Ef, Cf, tgt = VARIANTS[var]
    at = lambda o, dx, col: (o[0] + dx, o[1] + COL[col][0], o[2] + COL[col][1])
    t = dict(CORE)
    for col, dx in Ef(OFF[1]): t[at(o1, dx, col)] = G
    for col, dx in Cf(OFF[2]): t[at(o2, dx, col)] = G
    (cy, cz), dr = OBSCOL[tgt][oc]
    ox = obs_x(1, OFF[1]['cS'])
    t[(o1[0] + ox, o1[1] + cy, o1[2] + cz)] = OBS(dr)
    return t

if __name__ == '__main__':
    T = time.time()
    lat = [(a, b) for a in range(-3, 4) for b in range(-3, 4) if 2 <= abs(a) + abs(b) <= 4]
    out = []
    for (dy, dz), dx, var, oc in itertools.product(lat, (-1, 0, 1, 2), VARIANTS, (0, 1)):
        delta = (dx, dy, dz)
        t = build_kit_ff(delta, var, oc)
        if len(t) != 10: continue
        e, d = errs(t, delta, 7, pb={2, 3, 4})
        if e: continue
        span = sum(max(p[i] for p in t) - min(p[i] for p in t) for i in range(3))
        out.append((span, delta, var, oc))
    out.sort()
    for o in out[:40]: print(*o)
    print(len(out), round(time.time() - T, 2), 's')
