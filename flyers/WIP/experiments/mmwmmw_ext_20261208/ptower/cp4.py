"""Idea #4 of mmwpull/FINDINGS: drop each body's back template cell C' (A (2,5,4), B (0,3,7), C (2,1,3)); the body
X that waits just before V then has to carry V's pushers (A's by B, B's by C, C's by A).  python cp4.py [BODIES] [M]
Removes C' of the given bodies, lists the carrier gaps, routes the fewest extra cells (others fixed), reports loads."""
import sys, os, time
from pt1 import *
from spacetime_route import route, candidates
T0 = time.time()
CP = {'A': (2, 5, 4), 'B': (0, 3, 7), 'C': (2, 1, 3)}
bl = sys.argv[1] if len(sys.argv) > 1 else 'ABC'; m = int(sys.argv[2]) if len(sys.argv) > 2 else 1
d, _ = base([])
for b in bl: del d.bodies[b].cells[CP[b]]
e = d.check(); print('errors', sorted({x[0] for x in e}), [x for x in e if x[0] != 'no_carrier'][:4])
print('gaps', sorted((x[2], x[1]) for x in e if x[0] == 'no_carrier'))
cand = {}
for b in 'ABC':
    cs = list(d.bodies[b].cells)
    bx = tuple((min(c[i] for c in cs) - m, max(c[i] for c in cs) + m) for i in range(3))
    cand.update(candidates(d, b, bx))
for b in bl: cand.pop((b, CP[b]), None)
sol = route(d, {}, budget=4.6 - (time.time() - T0), conn=list('ABC'), cand=cand, carry=True, verbose=False, minload=bool(os.environ.get('MINLOAD')))
print('route', sol and {k: v for k, v in sol.items() if v}, '%.1fs' % (time.time() - T0))
if sol:
    for b, cs in sol.items():
        for c in cs: d.bodies[b].cells[c] = ('G',)
    print('errors', d.check()[:4]); d.report()
