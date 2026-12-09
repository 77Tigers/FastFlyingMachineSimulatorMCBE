"""Unit H2: Unit H (n4_24) with the pushers powered by observers on the helpers instead of a plate RB.
An observer on H1 pulses at 1, 3, 4, 5 (after H1's moves at 0, 2, 3, 4).  Its offset to the lane-A pusher is 0 only at
slot 1, the pusher's fire slot, so one observer facing the pusher fires it then and only then.  H2 does the same for
lane B (2-fold image).  The plate's K@-1 becomes glue, so K ext joins the core directly and the 3-cell bridge goes:
plate = 2 contacts + 5 core glue + the stickies' RB = 8 cells."""
from geo import *

def build(oz=1):
    d = Design()
    P = B(d, 'P', mmwmmw(0), 'S')
    H1 = B(d, 'H1', 'mwmmmw', 'H')
    H2 = B(d, 'H2', 'mmwmwm', 'H')
    P.at(1, (1, 1, 0), (1, -1, 0), (-1, 0, 0), (0, 0, 0), (1, 0, 0), (2, 0, 0), (3, 0, 0))
    P.at(1, (4, 0, 0), kind='R')
    d.piston('Ap', False, 1, (0, 1, 0), 'P'); d.piston('As', True, 1, (4, 1, 0), 'P')
    d.piston('Bp', False, 4, (2, -1, 0), 'P'); d.piston('Bs', True, 4, (6, -1, 0), 'P')
    fz = 5 if oz > 0 else 4          # observer faces back toward z = 0
    H1.at(1, *[(x, 2, 0) for x in range(-1, 5)]); H1.at(1, (0, 2, oz)); H1.at(1, (0, 1, oz), kind=('O', fz))
    H2.at(4, *[(x, -2, 0) for x in range(1, 7)]); H2.at(4, (2, -2, oz)); H2.at(4, (2, -1, oz), kind=('O', fz))
    return d

if __name__ == '__main__':
    d = build()
    for x in d.check(): print(x)
    d.report()
