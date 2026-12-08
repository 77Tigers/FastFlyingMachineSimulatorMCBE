"""Unit A: one mmwmmw plate (class 0: moves 1,2,4,5) clamped by two prescribed towers (2-fold symmetric).
Plate = core column K (y=z=0): RB, 3 glue, RB (x = P..P+4) + contacts c_A (lane +y) and c_B (lane -y) at P+1.
TA (window 1,2): pusher behind c_A, sticky 4 ahead (same lane); TB (window 4,5) the same in lane -y.
The two RBs in K power both towers' pushers / stickies at their fire slots only (relative offsets unique)."""
from geo import *

def build(tower_rod=True):
    d = Design()
    P = B(d, 'P', mmwmmw(0), 'S')
    TA = B(d, 'TA', tower(1), 'H')
    TB = B(d, 'TB', tower(4), 'H')
    # plate in slot-1 frame
    P.at(1, (1, 0, 0), (2, 0, 0), (3, 0, 0), (1, 1, 0), (1, -1, 0))
    P.at(1, (0, 0, 0), (4, 0, 0), kind='R')
    # clamp A at slot 1, lane +y
    d.piston('Ap', False, 1, (0, 1, 0), 'P'); d.piston('As', True, 1, (4, 1, 0), 'P')
    TA.at(1, *[(x, 2, 0) for x in range(0, 5)])
    # clamp B at slot 4: plate moved +2 since slot 1 -> c_B at (3,-1,0)
    d.piston('Bp', False, 4, (2, -1, 0), 'P'); d.piston('Bs', True, 4, (6, -1, 0), 'P')
    TB.at(4, *[(x, -2, 0) for x in range(2, 7)])
    return d

if __name__ == '__main__':
    d = build()
    for x in d.check(): print(x)
    d.report()
