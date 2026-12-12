import sys, time
sys.path.insert(0,'../../../../../tools')
from aq2_route import make
from spacetime_route import route
cp, cq = int(sys.argv[1]), int(sys.argv[2])
A = make(); d = A.d
BOX = {'P': ((-1, 4), (-2, 2), (0, 2)), 'Q': ((-4, 4), (-2, 2), (1, 3)), 'T1': ((-3, 5), (1, 4), (-1, 3)), 'T4': ((-3, 5), (-4, -1), (-1, 3))}
sol = route(d, BOX, budget=4.3, caps={'P': cp, 'Q': cq}, first='first' in sys.argv)
print(sol)
if sol: d.report()
