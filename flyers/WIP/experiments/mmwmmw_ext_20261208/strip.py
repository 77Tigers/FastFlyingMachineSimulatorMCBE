import sys
from nb import *
for dx in range(-2, 4):
    for norb in (False, True):
        t = dict(CORE)
        if norb: del t[(-1, 0, 0)]
        d = chain(t, (dx, 2, 0), 5, piston_bodies={2})
        e = d.check()
        nc = sorted((x[2], x[1]) for x in e if x[0] == 'no_carrier')
        other = [x for x in e if x[0] != 'no_carrier']
        print(dx, 'norb' if norb else 'rb', 'missing', len(nc), nc if len(nc) < 16 else '', '\n     other', other[:6])
