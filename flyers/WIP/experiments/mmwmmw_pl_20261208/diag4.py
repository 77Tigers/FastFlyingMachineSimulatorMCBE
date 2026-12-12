import sys, layouts
from route2 import Router2
name = sys.argv[1]
for off in [['power'], ['connect'], ['carry'], ['dest'], ['seq'], ['unfired'], ['drag'], ['seq','unfired']]:
    spec = getattr(layouts, name)(); spec['off'] = off
    r = Router2(spec); L = r.solve(time=60, workers=15)
    print(off, r.status, L, flush=True)
