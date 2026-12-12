import sys, time, itertools
from nb import *
from kits import *
from join import errs
from amap import allowed, steiner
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
