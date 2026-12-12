"""Closed 3-body attempt, plan S': plate P (mmwmmw class 0) + towers TA (window 1,2) and TB (window 4,5), 2-fold.
P moves 1,2 (TA clamp, fire 1) and 4,5 (TB clamp, fire 4)        - rigid, powered by P's RBs (Unit A).
TB moves 0,1  : clamp pair HB1/HB2 (hoppers) fired 0 by TB's own RBs (victim = RB owner: no drag race).
TB moves 2    : A3, rigid sticky on TA fired 1 (P's RB), pulls TB at 2.
TB moves 3    : H2s, hopper sticky fired 2 by P's observer (P pulses at 2,3,5,0; offset unique at 2), pulls at 3.
TA moves 3,4,5,0: the rot180 images (x+2, -y, -z; +3 slots)."""
import sys
from geo import *

def S(p): return (p[0] + 2, -p[1], -p[2])
FLIP = {0: 0, 1: 1, 2: 3, 3: 2, 4: 5, 5: 4}
IMG = {'P': 'P', 'TA': 'TB', 'TB': 'TA'}

def build(a=-1, h2=(3, 0, 2), obs=None, extra=()):
    d = Design()
    P = B(d, 'P', mmwmmw(0), 'S'); TA = B(d, 'TA', tower(1), 'H'); TB = B(d, 'TB', tower(4), 'H')
    bod = {'P': P, 'TA': TA, 'TB': TB}
    P.at(1, (1, 0, 0), (2, 0, 0), (3, 0, 0), (1, 1, 0), (1, -1, 0)); P.at(1, (0, 0, 0), (4, 0, 0), kind='R')
    ox = h2[0] - 1 if obs is None else obs      # P observer x at slot 2 (one below H2s)
    pist = [('Ap', False, 1, (0, 1, 0), 'P'), ('As', True, 1, (4, 1, 0), 'P'),
            ('A3', True, 1, (0, 0, 1), 'TB'),
            ('HB1', False, 0, (a, -4, 0), 'TB'), ('HB2', True, 0, (a + 4, -4, 0), 'TB'),
            ('H2s', True, 2, h2, 'TB')]
    cells = [('TA', 1, (0, 2, 0), 'G'), ('TA', 1, (4, 2, 0), 'G'), ('TA', 1, (0, 1, 1), 'G'),
             ('TB', 2, (-2, 0, 1), 'G'),                                  # A3 contact (pulled at 2)
             ('TB', 0, (a + 1, -4, 0), 'G'),                              # HB1/HB2 contact
             ('TB', 0, (a, -4, 1), 'R'), ('TB', 0, (a + 5, -4, 0), 'R'),  # TB's RBs for HB1, HB2 (back of sticky)
             ('TB', 2, (h2[0] - 3, h2[1], h2[2]), 'G'),                   # H2s contact
             ('P', 2, (h2[0], h2[1], h2[2] - 1), ('O', 4)),               # P observer facing +z into H2s
             ] + list(extra)
    for (n, st, f, p, v) in pist:
        d.piston(n, st, f, p, v)
        img = {'Ap': 'Bp', 'As': 'Bs', 'A3': 'B3', 'HB1': 'HA1', 'HB2': 'HA2', 'H2s': 'H5s'}[n]
        d.piston(img, st, (f + 3) % 6, S(p), IMG[v])
    for (b, s, p, k) in cells:
        bod[b].at(s, p, kind=k)
        k2 = ('O', FLIP[k[1]]) if isinstance(k, tuple) else k
        bod[IMG[b]].at(s + 3, S(p), kind=k2)
    return d

def report(d):
    e = d.check()
    for q in e:
        if q[0] != 'no_carrier': print(q)
    print('no_carrier', sorted({(q[2], q[1]) for q in e if q[0] == 'no_carrier'}))
    print('power', {t: d.powered(d.instantiate(), t, d.state(d.instantiate(), t)[0]) for t in range(6)})
    return e

if __name__ == '__main__':
    report(build())
