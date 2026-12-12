"""list clean 10-cell kit placements (delta, variant, observer column) with their span (fast, < 1 s)."""
import itertools, time
from nb import *
from kits import *
from join import errs
import scan3_kit as K
T = time.time()
lat = [(2,1),(2,-1),(1,2),(-1,2),(2,2),(2,-2),(3,0),(0,3),(3,1),(1,3),(3,-1),(-1,3),(2,0),(0,2),(1,1),(1,-1)]
out = []
for (dy, dz), dx, var, oc in itertools.product(lat, (-1, 0, 1, 2), VARIANTS, (0, 1)):
    delta = (dx, dy, dz)
    t = K.build_kit(delta, var, oc)
    if len(t) != 10: continue
    e, d = errs(t, delta, 5)
    if e: continue
    span = sum(max(p[i] for p in t) - min(p[i] for p in t) for i in range(3))
    out.append((span, delta, var, oc))
out.sort()
for o in out: print(*o)
print(len(out), round(time.time() - T, 2), 's')
