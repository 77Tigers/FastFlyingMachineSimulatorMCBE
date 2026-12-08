import sys, time
sys.path.insert(0, '../../../../../tools')
from geo import *
from spacetime_route import route
d = Design()
P = B(d, 'P', mmwmmw(0), 'S'); TA = B(d, 'TA', tower(1), 'H'); TB = B(d, 'TB', tower(4), 'H')
P.at(1, (1, 0, 0), (2, 0, 0), (3, 0, 0), (1, 1, 0), (1, -1, 0)); P.at(1, (0, 0, 0), (4, 0, 0), kind='R')
d.piston('Ap', False, 1, (0, 1, 0), 'P'); d.piston('As', True, 1, (4, 1, 0), 'P')
d.piston('Bp', False, 4, (2, -1, 0), 'P'); d.piston('Bs', True, 4, (6, -1, 0), 'P')
TA.at(1, (0, 2, 0)); TB.at(4, (2, -2, 0))
T = time.time()
sol = route(d, {'TA': ((-3, 5), (0, 3), (-2, 2)), 'TB': ((-3, 5), (-3, 0), (-2, 2))}, budget=3)
print(sol, round(time.time() - T, 1))
d.report()
