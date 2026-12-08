import sys, time
sys.path.insert(0, '../../../../../tools')
from closed3 import build, report
from spacetime_route import route
d = build()
t = time.time(); d.check(); print('check', time.time() - t)
boxes = {'P': ((-1, 5), (-2, 2), (-1, 1)), 'TB': ((-5, 5), (-5, 1), (-2, 3)), 'TA': ((-4, 6), (-1, 5), (-3, 2))}
sol = route(d, boxes, budget=float(sys.argv[1]) if len(sys.argv) > 1 else 3.0)
print(sol)
if sol: report(d); print(d.loads() if hasattr(d, 'loads') else '')
