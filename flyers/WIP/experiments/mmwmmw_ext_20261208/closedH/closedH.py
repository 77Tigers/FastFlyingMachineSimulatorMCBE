"""Closed Unit H2: plate P (mmwmmw class 0) + helpers H1 (mwmmmw) / H2 (mmwmwm), no mmmmww body, 2-fold symmetric
(slot + 3, x + 2, y -> -y maps P to P and H1 to H2).  Start: n4_25 (plates/unitH2.py), plus the helpers' own pistons.
H1 moves 0 (push fired 0), 2 (push fired 2), 3 (pull fired 2), 4 (pull fired 3): two Unit-A lanes on H1,
L1 = the rod line (pair fired 2) and L2 at z = -1 (push fired 0, pull fired 3)."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / 'plates'))
from geo import *

def img(s, c): return (s + 3) % 6, (c[0] + 2, -c[1], c[2])

class Sym:
    def __init__(self, d): self.d = d; self.B = {}
    def body(self, n, w, mat): self.B[n] = B(self.d, n, w, mat); return self.B[n]
    def cells(self, n, n2, s, cells, kind='G'):
        self.B[n].at(s, *cells, kind=kind)
        if n2:
            s2 = (s + 3) % 6
            k2 = kind if kind in ('G', 'R') else ('O', {2: 3, 3: 2}.get(kind[1], kind[1]))
            self.B[n2].at(s2, *[img(s, c)[1] for c in cells], kind=k2)
    def piston(self, name, sticky, f, pos, victim, victim2):
        self.d.piston(name, sticky, f, pos, victim)
        s2, p2 = img(f, pos)
        # img works in slot frames; the piston position is absolute at the start of f (slot-0 frame of the cycle)
        self.d.piston(name + "'", sticky, s2, p2 if f + 3 < 6 else (p2[0] - 4, p2[1], p2[2]), victim2)

def build(extra=None):
    d = Design(); S = Sym(d)
    S.body('P', mmwmmw(0), 'S'); S.body('H1', 'mwmmmw', 'H'); S.body('H2', 'mmwmwm', 'H')
    # plate (n4_25), slot-1 frame; P maps to itself
    S.cells('P', None, 1, [(1, 1, 0), (1, -1, 0), (-1, 0, 0), (0, 0, 0), (1, 0, 0), (2, 0, 0), (3, 0, 0)])
    S.cells('P', None, 1, [(4, 0, 0)], kind='R')
    d.piston('Ap', False, 1, (0, 1, 0), 'P'); d.piston('As', True, 1, (4, 1, 0), 'P')
    d.piston('Bp', False, 4, (2, -1, 0), 'P'); d.piston('Bs', True, 4, (6, -1, 0), 'P')
    S.cells('H1', 'H2', 1, [(x, 2, 0) for x in range(-1, 5)] + [(0, 2, 1)])
    S.cells('H1', 'H2', 1, [(0, 1, 1)], kind=('O', 5))
    # H1's own lanes
    S.cells('H1', 'H2', 1, [(2, 2, -1)])                       # L2 contact
    S.piston('X2', False, 2, (-2, 2, 0), 'H1', 'H2')
    S.piston('Y2', True, 2, (7, 2, 0), 'H1', 'H2')
    S.piston('X0', False, 0, (0, 2, -1), 'H1', 'H2')
    S.piston('Y3', True, 3, (6, 2, -1), 'H1', 'H2')
    if extra: extra(S)
    return d

if __name__ == '__main__':
    d = build()
    errs = d.check()
    from collections import Counter
    print(Counter(e[0] for e in errs))
    for e in errs:
        if e[0] != 'no_carrier': print(e)
    d.report()
