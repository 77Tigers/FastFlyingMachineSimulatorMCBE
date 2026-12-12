"""Unit B: one mmwmmw plate (class 0: moves 1,2,4,5) driven by the three EVEN towers T0 (window 0,1), T2 (2,3),
T4 (4,5) - the window set of the even 3.333 engines (screw6, mixed_screw, hill_climb).  Slot-level options from
closure.py: P moves 1 = pull by a sticky on T0 fired at 0, powered by an RB on T4 (unique offset at 0);
P moves 2 = push by a pusher on T2 fired at 2, powered by an observer on P itself (P pulses at 2,3,5,0);
P moves 4,5 = Unit A's clamp on T4, powered by P's two core RBs.
Plate (slot-1 frame): core RB,G,G,G,RB (x 0..4) + c4 (1,-1,0) clamp contact + c0 (1,0,-1) pull contact
+ c2 (3,1,0) push contact + observer (2,1,1) facing -z on glue (3,1,1)."""
from geo import *

def build(rods=True):
    d = Design()
    P = B(d, 'P', mmwmmw(0), 'S')
    T0 = B(d, 'T0', tower(0), 'H'); T2 = B(d, 'T2', tower(2), 'H'); T4 = B(d, 'T4', tower(4), 'H')
    P.at(1, (1, 0, 0), (2, 0, 0), (3, 0, 0), (1, -1, 0), (1, 0, -1), (3, 1, 0), (3, 1, 1))
    P.at(1, (0, 0, 0), (4, 0, 0), kind='R')
    P.at(1, (2, 1, 1), kind=('O', 5))
    # T4 clamp at slot 4 (Unit A's TB)
    d.piston('Bp', False, 4, (2, -1, 0), 'P'); d.piston('Bs', True, 4, (6, -1, 0), 'P')
    # T0 sticky at slot 0, pulls P at 1; powered by T4's RB beside it
    d.piston('C0', True, 0, (3, 0, -1), 'P')
    T4.at(0, (3, -1, -1), kind='R')
    # T2 pusher at slot 2 behind c2 (P at slot 2 = slot-1 frame + 1)
    d.piston('C2', False, 2, (3, 1, 0), 'P')
    if rods:
        T4.at(4, *[(x, -2, 0) for x in range(2, 7)])
        T0.at(0, (3, 0, -2))
        T2.at(2, (3, 2, 0))
    return d

if __name__ == '__main__':
    d = build()
    e = d.check()
    for x in e:
        if x[0] != 'no_carrier': print(x)
    print('no_carrier', sorted({(q[2], q[1]) for q in e if q[0] == 'no_carrier'}))
    P = d.instantiate()
    print({t: d.powered(P, t, d.state(P, t)[0]) for t in range(6)})
