import sys, time, itertools
from nb import *
from kits import *
from join import errs
from amap import allowed, steiner
T = time.time()
def build_kit(delta, var, oc):
    o1 = victim_rel(delta, 1); om = victim_rel(delta, -1)
    Ef, Cf, tgt = VARIANTS[var]
    at = lambda o, dx, col: (o[0] + dx, o[1] + COL[col][0], o[2] + COL[col][1])
    t = dict(CORE)
    for col, dx in Ef(OFF[1]): t[at(o1, dx, col)] = G
    for col, dx in Cf(OFF[2]): t[at(om, dx, col)] = G
    (cy, cz), dr = OBSCOL[tgt][oc]
    ox = obs_x(1, OFF[1]['cS'])
    t[(o1[0] + ox, o1[1] + cy, o1[2] + cz)] = OBS(dr)
    return t
cands = []
lat = [(2,1),(2,-1),(1,2),(-1,2),(2,2),(2,-2),(3,0),(0,3),(3,1),(1,3),(3,-1),(-1,3),(2,0),(0,2)]
budget = float(sys.argv[1]) if len(sys.argv) > 1 else 4.5
for (dy, dz), dx, var, oc in itertools.product(lat, (0, 1), VARIANTS, (0, 1)):
    if time.time() - T > budget * 0.5: break
    delta = (dx, dy, dz)
    t = build_kit(delta, var, oc)
    if len(t) != 10: continue
    e, d = errs(t, delta, 5)
    if e: continue
    span = sum(max(p[i] for p in t) - min(p[i] for p in t) for i in range(3))
    cands.append((span, delta, var, oc, t))
cands.sort(key=lambda c: c[0])
print(len(cands), 'clean kit placements', round(time.time() - T, 2), 's')
best = None
for span, delta, var, oc, t in cands:
    if time.time() - T > budget: break
    ok, _ = allowed(t, delta)
    out = steiner(t, ok)
    if out is None: print(' ', delta, var, oc, 'span', span, 'no join'); continue
    e, d = errs(out, delta, 7)
    print(' ', delta, var, oc, 'span', span, 'cells', len(out), 'errs', len(e), flush=True)
    if not e and (best is None or len(out) < best[0]): best = (len(out), delta, var, oc, out)
print('best', best[:4] if best else None, round(time.time() - T, 2))
import pickle; pickle.dump(best, open('best3.pkl', 'wb'))
