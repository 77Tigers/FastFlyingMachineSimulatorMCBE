"""Helpers for hand-built plate / tower designs on tools/spacetime.py.
Bodies are given in 'slot-s frame' (positions at the start of slot s) and converted to slot-0 cells."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[5] / 'tools'))
from spacetime import Design, DIRS, add, sx

def word(s):
    return tuple(1 if c == 'm' else 0 for c in s)
def D(w, t):
    return sum(w[:t])
def mmwmmw(c):
    """class c: rests at c and c+3."""
    return ''.join('w' if t % 3 == c % 3 else 'm' for t in range(6))
def tower(win):
    """mmmmww rotation resting at win, win+1."""
    return ''.join('w' if (t - win) % 6 in (0, 1) else 'm' for t in range(6))

class B:
    def __init__(self, d, name, w, mat):
        self.d, self.name, self.w = d, name, word(w)
        d.body(name, self.w, mat)
    def at(self, s, *cells, kind='G'):
        for c in cells:
            p = sx(c, -D(self.w, s))
            if kind == 'G': self.d.glue(self.name, p)
            elif kind == 'R': self.d.rb(self.name, p)
            else: self.d.obs(self.name, p, kind[1])
        return self

def clamp(d, host, victim, s, P, lp=(1, 0), ls=(0, 1), name='C'):
    """user's power trick clamp at slot s (host window s, s+1): pusher at (P, lp), sticky at (P, ls) facing -x.
    Returns (contact, pulled cell, RB cell) positions at the start of slot s (victim frame at s)."""
    d.piston(name + 'p', False, s % 6, (P, lp[0], lp[1]), victim)
    d.piston(name + 's', True, s % 6, (P, ls[0], ls[1]), victim)
    return (P + 1, lp[0], lp[1]), (P - 3, ls[0], ls[1])
