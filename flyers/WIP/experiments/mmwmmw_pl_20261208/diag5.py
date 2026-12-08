import sys, layouts
from route2 import Router2
name = sys.argv[1]; T = float(sys.argv[2])
for off in [x.split('+') if x else [] for x in sys.argv[3:]]:
    spec = getattr(layouts, name)(); spec['off'] = off
    r = Router2(spec); L = r.solve(time=T, workers=15)
    print(off, r.status, L, flush=True)
