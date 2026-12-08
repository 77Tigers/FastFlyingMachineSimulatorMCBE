import sys
from nb import *
for dx in range(-3, 5):
    for core_rb in (True, False):
        t = dict(CORE)
        if not core_rb: del t[(-1, 0, 0)]
        d = chain(t, (dx, 1, 1), 5, piston_bodies={2})
        e = d.check()
        nc = sorted((x[2], x[1]) for x in e if x[0] == 'no_carrier')
        other = [x for x in e if x[0] != 'no_carrier' and not (x[0] == 'power' and x[3] == 'off')]
        print(dx, 'rb' if core_rb else 'norb', 'carried-missing', len(nc), nc if len(nc) < 16 else '', 'other', other[:4])
