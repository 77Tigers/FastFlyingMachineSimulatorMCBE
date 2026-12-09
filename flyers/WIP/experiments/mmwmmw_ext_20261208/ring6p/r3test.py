"""Pipeline sanity: the record's 3-ring at template level + shared RBs + spacetime_route (cells / minload)."""
import sys, os, time, itertools
from build6 import *
from spacetime_route import route, candidates
T0 = time.time()
places, waits, mats, oopt = record_places()
rg = Ring(places, 0, 0, waits, mats, oopt, n=3); d = rg.setup()
print('rbs', add_rbs(rg))
e = d.check(); print('errors', sorted({x[0] for x in e}), [x for x in e if x[0] != 'no_carrier'][:5])
m = int(os.environ.get('M', '2'))
cand = {}
for b in d.bodies:
    cs = list(d.bodies[b].cells)
    bx = tuple((min(c[i] for c in cs) - m, max(c[i] for c in cs) + m) for i in range(3))
    cand.update(candidates(d, b, bx))
print('cand', len(cand), '%.1fs' % (time.time() - T0))
sol = route(d, {}, budget=4.7 - (time.time() - T0), conn=os.environ.get('CONN') or list(d.bodies), cand=cand, carry=True, verbose=False, minload=bool(os.environ.get('MINLOAD')))
print('route', sol and {k: len(v) for k, v in sol.items()}, '%.1fs' % (time.time() - T0))
if sol:
    for b, cs in sol.items():
        for c in cs: d.bodies[b].cells[c] = ('G',)
    print(d.check()[:3]); d.report()
