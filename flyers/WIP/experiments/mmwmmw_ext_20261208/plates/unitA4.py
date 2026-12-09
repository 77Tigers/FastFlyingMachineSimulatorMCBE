"""Unit A4: Unit A (n4_15) with a 4-cell plate.  Plate P (class 0) keeps contacts c_A, c_B, the core cell between them
and the pushers' RB; the stickies' RB and the two core glue cells are gone.  Each sticky is powered at its fire slot
only by a prescribed power body (RB + one glue anchor): PA (word wmwmmm) for TA's sticky, PB (mmmwmw) for TB's.  Relative to the
plate, their RBs sit 3, 3, 2, 3, 3, 3 ahead of the contact from the fire slot on, so they meet the sticky (3, 2, 1, 2,
2, 2) only when it fires.  See ../NOTES.md (12-09 ~19:2x)."""
from geo import *

def build(sides=(1, 1)):
    d = Design()
    P = B(d, 'P', mmwmmw(0), 'S')
    TA = B(d, 'TA', tower(1), 'H')
    TB = B(d, 'TB', tower(4), 'H')
    P.at(1, (1, 0, 0), (1, 1, 0), (1, -1, 0))
    P.at(1, (0, 0, 0), kind='R')
    d.piston('Ap', False, 1, (0, 1, 0), 'P'); d.piston('As', True, 1, (4, 1, 0), 'P')
    TA.at(1, *[(x, 2, 0) for x in range(0, 5)])
    d.piston('Bp', False, 4, (2, -1, 0), 'P'); d.piston('Bs', True, 4, (6, -1, 0), 'P')
    TB.at(4, *[(x, -2, 0) for x in range(2, 7)])
    PA = B(d, 'PA', 'wmwmmm', 'H'); PA.at(1, (4, 1, sides[0]), kind='R'); PA.at(1, (4, 1, 2 * sides[0]))
    PB = B(d, 'PB', 'mmmwmw', 'H'); PB.at(4, (6, -1, sides[1]), kind='R'); PB.at(4, (6, -1, 2 * sides[1]))
    return d

if __name__ == '__main__':
    d = build()
    for x in d.check(): print(x)
    d.report()
