"""Closed 4-body attempt {P = M0, Q = M2, T1 = tower(1), T4 = tower(4)}: the smallest symmetric set with towers that
passes closure.py (race rule on).  Back loop = P and Q (both mmwmmw).  Rot180 about x, +3 slots, x+2: P, Q fixed,
T1 <-> T4.
  P  1,2 / 4,5 : Unit A clamps on T1 / T4 (P's RBs).
  T4 2 / T1 5  : rigid stickies on T1 (A3) / T4 (B3), P's RBs.
  T4 3 / T1 0  : hopper stickies fired 2 / 5, P's observer.
  T4 0,1 / T1 3,4 : hopper clamp pairs fired 0 / 3, powered by the victim's own RBs.
  Q  0,1 / 3,4 : hopper clamp pairs fired 0 / 3, powered by Q's own RBs.
Carriers: f0 hoppers move 2,3,4,5 (carriers P/T4, Q/T4, P/Q, P), f5 hoppers 1,2,3,4 (.., Q at 4)."""
import sys
from geo import *

def S(p): return (p[0] + 2, -p[1], -p[2])
FLIP = {0: 0, 1: 1, 2: 3, 3: 2, 4: 5, 5: 4}
IMG = {'P': 'P', 'Q': 'Q', 'T1': 'T4', 'T4': 'T1'}
NAMES = {'Ap': 'Bp', 'As': 'Bs', 'A3': 'B3', 'HB1': 'HA1', 'HB2': 'HA2', 'H2s': 'H5s', 'QB1': 'QA1', 'QB2': 'QA2'}

def build(a=-1, b=-1, qlane=(-4, -2), h2=(3, 0, 2), extra=()):
    d = Design()
    bod = {'P': B(d, 'P', mmwmmw(0), 'S'), 'Q': B(d, 'Q', mmwmmw(2), 'S'),
           'T1': B(d, 'T1', tower(1), 'H'), 'T4': B(d, 'T4', tower(4), 'H')}
    P = bod['P']
    P.at(1, (1, 0, 0), (2, 0, 0), (3, 0, 0), (1, 1, 0), (1, -1, 0)); P.at(1, (0, 0, 0), (4, 0, 0), kind='R')
    qy, qz = qlane
    pist = [('Ap', False, 1, (0, 1, 0), 'P'), ('As', True, 1, (4, 1, 0), 'P'),
            ('A3', True, 1, (0, 0, 1), 'T4'),
            ('HB1', False, 0, (a, -4, 0), 'T4'), ('HB2', True, 0, (a + 4, -4, 0), 'T4'),
            ('H2s', True, 2, h2, 'T4'),
            ('QB1', False, 0, (b, qy, qz), 'Q'), ('QB2', True, 0, (b + 4, qy, qz), 'Q')]
    cells = [('T1', 1, (0, 2, 0), 'G'), ('T1', 1, (4, 2, 0), 'G'), ('T1', 1, (0, 1, 1), 'G'),
             ('T4', 2, (-2, 0, 1), 'G'),                                  # A3 contact (pulled at 2)
             ('T4', 0, (a + 1, -4, 0), 'G'),                              # HB1/HB2 contact
             ('T4', 0, (a, -4, 1), 'R'), ('T4', 0, (a + 5, -4, 0), 'R'),  # T4's RBs for HB1, HB2
             ('T4', 2, (h2[0] - 3, h2[1], h2[2]), 'G'),                   # H2s contact
             ('P', 2, (h2[0], h2[1], h2[2] - 1), ('O', 4)),               # P observer facing +z into H2s
             ('Q', 0, (b + 1, qy, qz), 'G'),                              # Q clamp contact
             ('Q', 0, (b, qy, qz - 1), 'R'), ('Q', 0, (b + 5, qy, qz), 'R'),
             ] + list(extra)
    for (n, st, f, p, v) in pist:
        d.piston(n, st, f, p, v)
        d.piston(NAMES[n], st, (f + 3) % 6, S(p), IMG[v])
    for (b_, s, p, k) in cells:
        bod[b_].at(s, p, kind=k)
        k2 = ('O', FLIP[k[1]]) if isinstance(k, tuple) else k
        bod[IMG[b_]].at(s + 3, S(p), kind=k2)
    return d

def report(d, show=True):
    e = d.check()
    hard = [q for q in e if q[0] != 'no_carrier']
    if show:
        for q in hard: print(q)
        print('no_carrier', sorted({(q[2], q[1]) for q in e if q[0] == 'no_carrier'}))
    return e

if __name__ == '__main__':
    d = build()
    report(d)
    P = d.instantiate()
    print({t: d.powered(P, t, d.state(P, t)[0]) for t in range(6)})
