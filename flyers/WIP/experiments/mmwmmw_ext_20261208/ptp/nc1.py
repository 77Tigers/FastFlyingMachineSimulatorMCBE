"""No-connectivity routing of the push-then-pull skeleton (rt1 setup): which pads each body needs, components.
python nc1.py CHOICE MARGIN"""
import sys, os, time, collections
from ptp1 import *
from spacetime_route import route, candidates
T0 = time.time()
ch = sys.argv[1]; m = int(sys.argv[2])
RBS = {'B': [((1, 3, 7), (1, 4, 6)), ((5, 3, 7), (5, 4, 6))], 'A': [((3, 4, 5), (3, 5, 4)), ((7, 4, 5), (7, 5, 4))],
       'C': [((3, 1, 3), (3, 2, 4)), ((7, 1, 3), (7, 2, 4))]}
d, con = skeleton()
i = 0
for b in 'BAC':
    for j in range(2): d.bodies[b].cells[RBS[b][j][int(ch[i])]] = ('R',); i += 1
cs = [c for BB in d.bodies.values() for c in BB.cells]
bx = tuple((min(c[i] for c in cs) - m - (3 if i == 0 else 0), max(c[i] for c in cs) + m + (2 if i == 0 else 0)) for i in range(3))
cand = {}
for b in d.bodies: cand.update(candidates(d, b, bx))
sol = route(d, {}, budget=4.0, conn=False, cand=cand, verbose=False)
for b, B in d.bodies.items():
    print(b, 'fixed', sorted(B.cells.items()), '\n   pads', sorted(sol[b]))
    for c in sol[b]: print('     ', c, sorted(cand[(b, c)]))
