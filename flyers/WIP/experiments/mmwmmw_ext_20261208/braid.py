"""Braid: lanes of consecutive bodies side by side. X_n: P lane (y=n, z=0), Q lane (y=n, z=1), contacts domino.
Screw: X_{n+1} = X_n delayed one slot, shifted (dx, 1, 0)."""
import sys
from chain import word, Dc, step_cell, step_piston, sx, add
sys.path.insert(0, '../../../../tools')
from spacetime import Design
G, R = ('G',), ('R',)
OBS = lambda d: ('O', d)
PIST = [('Pa', False, 1, (-1, 0, 0)), ('Pb', True, 1, (3, 0, 0)), ('Qa', False, 4, (1, 0, 1)), ('Qb', True, 4, (5, 0, 1))]
CORE = {(0, 0, 0): G, (0, 0, 1): G}

def images(cells, delta, k):
    out = dict(cells)
    for i in range(k):
        out = {step_cell(p, i % 3, delta): v for p, v in out.items()}
    return out

def chain(tmpl, delta, n=7, pb=None, pist=PIST, mats='SH'):
    d = Design()
    P = list(pist)
    for k in range(n):
        name = f'X{k}'
        d.body(name, word(k % 3), mats[k % 2])
        for p, v in images(tmpl, delta, k).items():
            d.bodies[name].cells[p] = v
        if pb is None or k in pb:
            for (nm, st, f, pf) in P: d.piston(f'{nm}{k}', st, f, pf, name)
        P = [(nm, st) + step_piston(f, pf, delta) for (nm, st, f, pf) in P]
    return d

def summary(d, mid):
    e = d.check()
    nc = sorted((x[2], x[1]) for x in e if x[0] == 'no_carrier' and x[2][-1] == str(mid))
    other = [x for x in e if x[0] != 'no_carrier']
    return nc, other

if __name__ == '__main__':
    for dx in range(-3, 4):
        delta = (dx, 1, 0)
        d = chain(CORE, delta, 5, pb={2})
        nc, other = summary(d, 2)
        print(dx, 'missing carriers', nc, 'other', other[:3])
