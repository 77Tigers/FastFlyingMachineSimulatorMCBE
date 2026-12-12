"""Unit AQ: Unit A (plate P = M0 clamped by prescribed towers T1, T4) + a second mmwmmw plate Q (= M2, rests 2,5)
moved by two hopper clamp pairs (fired 0 and 3, Q's own RBs) that P carries (P is the only body moving in slot 5 / 2
that never sits beside a fire-0 / fire-3 hopper while moving in its fire slot).  2-fold via c5.S."""
import sys, time
sys.path.insert(0, '../../../../../tools')
import c5
from c5 import *
from spacetime_route import route

def build(qmat='H', mods=None):
    c5.QMAT = qmat
    D = D5()
    D.cell('P', 1, (1, 0, 0)); D.cell('P', 1, (2, 0, 0)); D.cell('P', 1, (3, 0, 0))
    D.cell('P', 1, (1, 1, 0)); D.cell('P', 1, (1, -1, 0))
    D.bod['P'].at(1, (0, 0, 0), (4, 0, 0), kind='R')
    D.d.piston('Ap', False, 1, (0, 1, 0), 'P'); D.d.piston('As', True, 1, (4, 1, 0), 'P')
    D.d.piston('Bp', False, 4, (2, -1, 0), 'P'); D.d.piston('Bs', True, 4, (6, -1, 0), 'P')
    D.cell('T1', 1, (0, 2, 0)); D.cell('T1', 1, (4, 2, 0))
    for (kind, name, p, pw) in (mods or MODS):
        getattr(D, kind)(name, 0, p, 'Q', pw)
    return D
MODS = [('push', 'QB1', (2, 0, 1), ('Q', (0, 0, 1))), ('pull', 'QB2', (1, 1, 1), ('Q', (0, 0, 1)))]
BOX = {'P': ((-2, 6), (-3, 3), (-2, 2)), 'Q': ((-5, 8), (-3, 3), (-3, 3)),
       'T1': ((-3, 6), (1, 3), (-2, 2)), 'T4': ((-3, 7), (-3, -1), (-2, 2))}
def tie_for(d):
    def tie(b, p):
        b2 = IMG[b]; q = S(p)
        return (b2, (q[0] - d.bodies[b2].D[3], q[1], q[2]))
    return tie
if __name__ == '__main__':
    mat = sys.argv[1] if len(sys.argv) > 1 else 'H'
    D = build(mat); d = D.d
    e = d.check()
    print('errors', [q for q in e if q[0] != 'no_carrier'])
    print('no_carrier', sorted({(q[2], q[1]) for q in e if q[0] == 'no_carrier'}))
    if 'route' in sys.argv:
        T = time.time()
        sol = route(d, BOX, budget=3.5, tie=tie_for(d), first='first' in sys.argv, conn='lazy' if 'lazy' in sys.argv else True, rounds=4)
        print(sol, round(time.time() - T, 1))
        if sol: print({k: len(v.cells) for k, v in d.bodies.items()})
