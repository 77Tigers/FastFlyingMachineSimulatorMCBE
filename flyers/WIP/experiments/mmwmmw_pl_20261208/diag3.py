import sys
from route import Router
import ring2
for off in [['seq'], ['unfired'], ['seq', 'unfired'], ['carry'], ['power'], ['connect']]:
    sk = ring2.skeleton(); sk['off'] = off
    try:
        r = Router(sk); L = r.solve(time=60, workers=14)
        print(off, r.status, L, flush=True)
    except ValueError as e:
        print(off, 'ValueError', e, flush=True)
