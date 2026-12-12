"""Closed 3-body attempt (plan MC): plate P (mmwmmw class 0) + towers TA (window 1,2) and TB (window 4,5).
P: clamped by TA at 1-2 and TB at 4-5 (P's two RBs power them).  TA clamps TB at 1-2 (lane z=+2, powered by TB's
observers), TB clamps TA at 4-5 (lane z=-2, TA's observers).  TA/TB single moves at slots 0 and 3: hoppers (later).
2-fold symmetry: rot180 about the x axis + 3 slots + x+2 swaps TA and TB."""
import sys
sys.path.insert(0, '../../../../../tools')
from geo import *

def sym(p, s):
    """image of a position at slot s under the symmetry -> (position at slot s+3)."""
    return (p[0] + 2, -p[1], -p[2]), s + 3

def build():
    d = Design()
    P = B(d, 'P', mmwmmw(0), 'S'); TA = B(d, 'TA', tower(1), 'H'); TB = B(d, 'TB', tower(4), 'H')
    P.at(1, (1, 0, 0), (2, 0, 0), (3, 0, 0), (1, 1, 0), (1, -1, 0)); P.at(1, (0, 0, 0), (4, 0, 0), kind='R')
    # half A (TA-owned pistons at slot 1, TB cells at slot 1) and its image (TB pistons at 4, TA cells at 4)
    halfA_pist = [('Ap', False, (0, 1, 0)), ('As', True, (4, 1, 0)),      # TA clamps P
                  ('A4', False, (1, 0, 2)), ('A5', True, (5, 0, 2))]      # TA clamps TB
    for n, st, p in halfA_pist:
        d.piston(n, st, 1, p, 'P' if n in ('Ap', 'As') else 'TB')
        q, _ = sym(p, 1)
        d.piston('B' + n[1:], st, 4, q, 'P' if n in ('Ap', 'As') else 'TA')
    # TA cells at slot 1 / TB images at slot 4
    taA = [(x, 2, 0) for x in range(0, 5)] + [(1, 1, 2), (5, 1, 2)]
    # TB cells at slot 1 (contact of TA's clamp) / TA images at slot 4
    tbA = [(2, 0, 2)]
    obsA = [((1, -1, 2), 2), ((5, -1, 2), 2)]     # TB observers facing +y at A4 / A5
    TA.at(1, *taA); TB.at(4, *[sym(p, 1)[0] for p in taA])
    TB.at(1, *tbA); TA.at(4, *[sym(p, 1)[0] for p in tbA])
    for p, dr in obsA:
        TB.at(1, p, kind=('O', dr))
        TA.at(4, sym(p, 1)[0], kind=('O', {2: 3, 3: 2, 4: 5, 5: 4}[dr]))
    return d

if __name__ == '__main__':
    d = build()
    e = d.check()
    for x in e:
        if x[0] != 'no_carrier': print(x)
    print('no_carrier', sorted({(x[2], x[1]) for x in e if x[0] == 'no_carrier'}))
