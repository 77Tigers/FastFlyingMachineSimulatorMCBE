"""Unit H: an mmwmmw plate driven with no mmmmww body.  Plate P (class 0, rests 0 and 3) is pushed and pulled by its
own four pistons (Unit A lanes: pusher 1 behind the contact, sticky 3 ahead; lane A fires at 1, lane B at 4), powered
by its own two RBs.  Each piston is carried:
- by P itself at u3, u4 (K ext at contact-2 for the pushers, the core cell at contact+2 for the stickies);
- by a helper of the third four-move class at u2, u3, u5: H1 'mwmmmw' (rests 1, 5) for lane A, and its 2-fold image
  H2 'mmwmwm' (rests 2, 4) for lane B.  A helper meets its pistons at two offsets (u2-u3 and u5), so it is a 6-cell rod.
K ext is cut off by the pushers' RB, so it hangs on a 3-cell bridge at z = 1.  See ../NOTES.md (12-09 ~19:43)."""
from geo import *

def build():
    d = Design()
    P = B(d, 'P', mmwmmw(0), 'S')
    H1 = B(d, 'H1', 'mwmmmw', 'H')
    H2 = B(d, 'H2', 'mmwmwm', 'H')
    # plate, slot-1 frame (contacts at x = 1)
    P.at(1, (1, 1, 0), (1, -1, 0), (-1, 0, 0), (1, 0, 0), (2, 0, 0), (3, 0, 0), (-1, 0, 1), (0, 0, 1), (1, 0, 1))
    P.at(1, (0, 0, 0), (4, 0, 0), kind='R')
    d.piston('Ap', False, 1, (0, 1, 0), 'P'); d.piston('As', True, 1, (4, 1, 0), 'P')
    d.piston('Bp', False, 4, (2, -1, 0), 'P'); d.piston('Bs', True, 4, (6, -1, 0), 'P')
    H1.at(1, *[(x, 2, 0) for x in range(-1, 5)])
    H2.at(4, *[(x, -2, 0) for x in range(1, 7)])
    return d

if __name__ == '__main__':
    d = build()
    for x in d.check(): print(x)
    d.report()
