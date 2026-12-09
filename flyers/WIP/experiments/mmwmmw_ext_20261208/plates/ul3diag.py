import sys, time
from unitL2 import *
import unitL3 as U3; base = U3.base; SPEC = U3.SPEC; BOX = U3.BOX
from spacetime_route import candidates
d = base(SPEC); e = d.check()
need = sorted({(x[2], x[1]) for x in e if x[0] == 'no_carrier'})
print('need', need)
D4 = {'X': 2, 'Y': 2, 'T4': 4, 'T1': 2}
cov = {}
for b, bx in BOX.items():
    (x0, x1), (y0, y1), (z0, z1) = bx
    bb = ((x0 - D4[b], x1 - D4[b]), (y0, y1), (z0, z1))
    c = candidates(d, b, bb)
    for k, v in c.items():
        for n in v: cov.setdefault(n, []).append(k)
    print(b, len(c))
for n in need: print(n, len(cov.get(n, [])), cov.get(n, [])[:4])
