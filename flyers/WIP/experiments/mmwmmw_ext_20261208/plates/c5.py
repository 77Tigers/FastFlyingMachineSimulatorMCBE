"""Module-based builder for the 4-body closure {P=M0, Q=M2, T1, T4} (see closed4.py), 2-fold: rot180 about x,
+3 slots, x+2.  Modules are given for the half fired at slots 0..2 (and Unit A's T1 side); images are automatic."""
import sys
from geo import *
X = (1, 0, 0)
def S(p): return (p[0] + 2, -p[1], -p[2])
FLIP = {0: 0, 1: 1, 2: 3, 3: 2, 4: 5, 5: 4}
QMAT = 'S'
IMG = {'P': 'P', 'Q': 'Q', 'T1': 'T4', 'T4': 'T1'}
LAT = [(0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)]

class D5:
    def __init__(self):
        self.d = d = Design()
        self.bod = {'P': B(d, 'P', mmwmmw(0), 'S'), 'Q': B(d, 'Q', mmwmmw(2), QMAT),
                    'T1': B(d, 'T1', tower(1), 'H'), 'T4': B(d, 'T4', tower(4), 'H')}
        self.n = 0
    def cell(self, b, s, p, k='G'):
        self.bod[b].at(s, p, kind=k)
        k2 = ('O', FLIP[k[1]]) if isinstance(k, tuple) else k
        self.bod[IMG[b]].at(s + 3, S(p), kind=k2)
    def piston(self, name, st, f, p, v, img=None):
        self.d.piston(name, st, f % 6, p, v)
        self.d.piston(img or (name + "'"), st, (f + 3) % 6, S(p), IMG[v])
    def push(self, name, f, p, v, pw=None):
        """pusher at p (fire slot f), victim contact at p+x; pw = (body, e) RB at p+e, or (body, e, 'O') observer
        at p+e facing the piston."""
        self.piston(name, False, f, p, v); self.cell(v, f, add(p, X))
        self._power(f, p, pw)
    def pull(self, name, f, p, v, pw=None):
        """sticky at p (fire f, facing -x), victim contact at p-2x at slot f+1."""
        self.piston(name, True, f, p, v); self.cell(v, f + 1, sx(p, -2))
        self._power(f, p, pw)
    def _power(self, f, p, pw):
        if not pw: return
        q = add(p, pw[1])
        if len(pw) == 2: self.cell(pw[0], f, q, 'R')
        else:
            dd = tuple(-c for c in pw[1]); self.cell(pw[0], f, q, ('O', DIRS.index(dd)))

def base():
    D = D5()
    D.cell('P', 1, (1, 0, 0)); D.cell('P', 1, (2, 0, 0)); D.cell('P', 1, (3, 0, 0))
    D.cell('P', 1, (1, 1, 0)); D.cell('P', 1, (1, -1, 0))
    D.bod['P'].at(1, (0, 0, 0), (4, 0, 0), kind='R')     # symmetric under S already
    D.d.piston('Ap', False, 1, (0, 1, 0), 'P'); D.d.piston('As', True, 1, (4, 1, 0), 'P')
    D.d.piston('Bp', False, 4, (2, -1, 0), 'P'); D.d.piston('Bs', True, 4, (6, -1, 0), 'P')
    D.cell('T1', 1, (0, 2, 0)); D.cell('T1', 1, (4, 2, 0))
    D.pull('A3', 1, (0, 0, 1), 'T4'); D.cell('T1', 1, (0, 1, 1))
    D.pull('H2', 2, (3, 0, 2), 'T4', ('P', (0, 0, -1), 'O'))
    return D

def errs(d):
    return [e for e in d.check() if e[0] != 'no_carrier']

if __name__ == '__main__':
    D = base()
    e = D.d.check()
    for q in e:
        if q[0] != 'no_carrier': print(q)
    print('no_carrier', sorted({(q[2], q[1]) for q in e if q[0] == 'no_carrier'}))
    P = D.d.instantiate(); print({t: D.d.powered(P, t, D.d.state(P, t)[0]) for t in range(6)})
