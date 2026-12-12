"""Unit S: one mmwmmw plate (rests 0,3) held by two SQUARE clamps.  A square clamp needs ONE tower glue cell h:
pusher h-p and sticky h-s sit beside it at the same x, both fired in the tower's first rest slot (push, then pull
the next slot); the plate's RB r = h-p-s touches both only at that slot.  TB (window 4,5) and TA (window 1,2) are
rot180 images about the core line (+3 slots), so the two clamps share the plate RB.
Plate frame = slot 4: RB (0,0,0); pushed contacts (1,+-1,0); pulled contacts (-3,0,+-1); glue joins them around
the piston column (PATH)."""
import sys, json, os
from geo import *
PATH = json.loads(os.environ.get('USPATH', '[[1,1,-1],[0,1,-1],[-1,1,-1],[-2,1,-1],[-3,1,-1]]'))
def build():
    d = Design()
    P = B(d, 'P', mmwmmw(0), 'S')
    TA = B(d, 'TA', tower(1), 'H')
    TB = B(d, 'TB', tower(4), 'H')
    P.at(4, (1, 0, 0), (1, 1, 0), (1, -1, 0), (-3, 0, 1), (-3, 0, -1), (-3, 0, 0), *[tuple(c) for c in PATH])
    P.at(4, (0, 0, 0), kind='R')
    TB.at(4, (0, 1, 1))
    d.piston('Bp', False, 4, (0, 1, 0), 'P'); d.piston('Bs', True, 4, (0, 0, 1), 'P')
    TA.at(1, (-2, -1, -1))
    d.piston('Ap', False, 1, (-2, -1, 0), 'P'); d.piston('As', True, 1, (-2, 0, -1), 'P')
    return d
if __name__ == '__main__':
    d = build()
    for x in d.check(): print(x)
    d.report()
