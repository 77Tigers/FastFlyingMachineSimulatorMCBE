"""Closed 3-body attempt, plan S: plate P (mmwmmw class 0) + towers TA (window 1,2) and TB (window 4,5).
Rigid on TA (fire 1): clamp on P (Ap/As) + sticky A3 pulling TB at 2 - all powered by P's RBs.
Rigid on TB (fire 4): the rot180 images.  Hoppers: TB pair HB (push TB at 0, pull TB at 1) and HA0 (push TA at 0),
powered by TB's RB; images HA pair (push TA 3, pull 4) and HB3 (push TB at 3) powered by TA's RB.
Symmetry: rot180 about the x axis, +3 slots, x+2 (TA <-> TB)."""
import sys
sys.path.insert(0, '../../../../../tools')
from geo import *
from spacetime_route import route

def S(p): return (p[0] + 2, -p[1], -p[2])
FLIP = {2: 3, 3: 2, 4: 5, 5: 4, 0: 0, 1: 1}

def build(x=1, extra=None):
    d = Design()
    P = B(d, 'P', mmwmmw(0), 'S'); TA = B(d, 'TA', tower(1), 'H'); TB = B(d, 'TB', tower(4), 'H')
    P.at(1, (1, 0, 0), (2, 0, 0), (3, 0, 0), (1, 1, 0), (1, -1, 0)); P.at(1, (0, 0, 0), (4, 0, 0), kind='R')
    mine = {'TA': TA, 'TB': TB}
    other = {'TA': 'TB', 'TB': 'TA'}
    # half: (owner tower of pistons, fire slot) ; positions for the TA-half at TA's slots, images for the TB-half
    halfA = dict(
        pist=[('Ap', False, 1, (0, 1, 0), 'P'), ('As', True, 1, (4, 1, 0), 'P'),
              ('A3', True, 1, (0, 0, 1), 'TB'),
              # TB-powered hoppers at slot 0 (TB's RB at (x,0,2)): HB1 pushes TB, HB2 pulls TB, HA0 pushes TA
              ('HB1', False, 0, (x, -1, 2), 'TB'), ('HB2', True, 0, (x - 1, 0, 2), 'TB'), ('HA0', False, 0, (x, 1, 2), 'TA')],
        cells=[  # (body, slot, pos, kind)
            ('TA', 1, (0, 1, 1), 'G'), ('TA', 1, (0, 2, 0), 'G'), ('TA', 1, (4, 2, 0), 'G'),
            ('TB', 2, (-2, 0, 1), 'G'),                       # pulled by A3 at slot 2
            ('TB', 0, (x, 0, 2), 'R'),                         # TB's RB at slot 0
            ('TB', 0, (x + 1, -1, 2), 'G'),                    # pushed by HB1 at 0
            ('TB', 1, (x - 3, 0, 2), 'G'),                     # pulled by HB2 at 1
            ('TA', 0, (x + 1, 1, 2), 'G'),                     # pushed by HA0 at 0
        ])
    for (n, st, f, p, v) in halfA['pist']:
        d.piston(n, st, f, p, v)
        img_v = {'P': 'P', 'TA': 'TB', 'TB': 'TA'}[v]
        n2 = {'A': 'B', 'B': 'A'}[n[1]] if n[0] == 'H' else None
        name = ('H' + n2 + n[2:]) if n[0] == 'H' else 'B' + n[1:]
        if n == 'HA0': name = 'HB3'
        elif n.startswith('HB'): name = 'HA' + n[2:]
        d.piston(name, st, f + 3, S(p), img_v)
    for (b, s, p, k) in halfA['cells'] + (extra or []):
        kind = 'G' if k == 'G' else ('R' if k == 'R' else k)
        mine[b].at(s, p, kind=kind)
        mine[other[b]].at(s + 3, S(p), kind=kind if not isinstance(k, tuple) else ('O', FLIP[k[1]]))
    return d

if __name__ == '__main__':
    x = int(sys.argv[1]) if len(sys.argv) > 1 else 1
    d = build(x)
    e = d.check()
    for q in e:
        if q[0] != 'no_carrier': print(q)
    print('no_carrier', sorted({(q[2], q[1]) for q in e if q[0] == 'no_carrier'}))
    for p in d.pistons: print(p.name, p.f, p.pf, p.victim)
