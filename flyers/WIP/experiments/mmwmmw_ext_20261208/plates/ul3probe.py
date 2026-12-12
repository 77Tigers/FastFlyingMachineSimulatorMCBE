"""Probe which part of Unit L3 makes the route infeasible: python ul3probe.py CONN (json list of bodies or 'none')."""
import sys, json, os, time
import unitL3 as U
from unitL2 import tie, IMG
from spacetime_route import route
t0 = time.time()
d = U.base(U.SPEC)
D4 = {'X': 2, 'Y': 2, 'T4': 4, 'T1': 2}
boxes = {}
for b, bx in U.BOX.items():
    (x0, x1), (y0, y1), (z0, z1) = bx
    boxes[b] = ((x0 - D4[b], x1 - D4[b]), (y0, y1), (z0, z1))
    c0 = tie(b, (x0 - D4[b], y0, z0)); c1 = tie(b, (x1 - D4[b], y1, z1))
    boxes[IMG[b]] = tuple((min(c0[1][i], c1[1][i]), max(c0[1][i], c1[1][i])) for i in range(3))
conn = json.loads(sys.argv[1]) if sys.argv[1] != 'none' else []
sol = route(d, boxes, budget=3.5, tie=tie, verbose=True, conn=conn)
print('route', None if sol is None else {b: len(v) for b, v in sol.items()}, '%.1fs' % (time.time() - t0))
if sol:
    for b, cs in sol.items():
        for c in cs: d.bodies[b].cells[c] = ('G',)
    print(len(d.check()), 'errors'); d.report()
    json.dump({b: [list(c) for c in cs] for b, cs in sol.items()}, open('ul3probe.json', 'w'))
