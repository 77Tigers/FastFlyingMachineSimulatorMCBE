"""is one body connectable?  python conn1.py LAYOUT BODY[+BODY] L T"""
import sys, layouts
from route2 import Router2
spec = getattr(layouts, sys.argv[1])(); spec['connect_only'] = sys.argv[2].split('+')
spec.pop('sym', None)
r = Router2(spec)
L = r.solve(time=float(sys.argv[4]), workers=16, L_fix=int(sys.argv[3]))
print(r.status, L)
if L is not None:
    d = r.design(); d.report()
    for b in spec['connect_only']: print(b, sorted(d.bodies[b].cells.items()))
