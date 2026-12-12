"""Neighbour-carrier straight screw chain: X_n's pistons carried by X_{n-1} (E, slots f+2,f+3) then X_{n+1} (C).
Template body X0 (class 0): core + E-kit around X1 + C-kit around X_{-1}; BFS joins the kit to the core."""
import sys, time, itertools, collections
from chain import word, Dc, step_cell, step_piston, sx, add
sys.path.insert(0, '../../../../tools')
from spacetime import Design

G, R = ('G',), ('R',)
OBS = lambda d: ('O', d)       # DIRS index: 0 +x 1 -x 2 +y 3 -y 4 +z 5 -z
CORE = {(0, 1, 0): G, (0, 0, 1): G, (0, 0, 0): G, (-1, 0, 0): R}
PIST = [('Pa', False, 1, (-1, 1, 0)), ('Pb', True, 1, (3, 1, 0)), ('Qa', False, 4, (1, 0, 1)), ('Qb', True, 4, (5, 0, 1))]

def images(cells, delta, k):
    """cells of the template (class 0) moved k steps along the screw (k may be negative)."""
    out = dict(cells)
    if k >= 0:
        for i in range(k):
            out = {step_cell(p, i % 3, delta): v for p, v in out.items()}
    else:
        for i in range(-k):
            c = (-i - 1) % 3          # class of the body we step back to
            dd = Dc(c)[5] - 4
            out = {(p[0] - dd - delta[0], p[1] - delta[1], p[2] - delta[2]): v for p, v in out.items()}
    return out

def chain(tmpl, delta, n=7, piston_bodies=None):
    d = Design()
    pist = list(PIST)
    allp = []
    for k in range(n):
        c = k % 3
        name = f'X{k}'
        d.body(name, word(c), 'SH'[k % 2])
        for p, v in images(tmpl, delta, k).items():
            d.bodies[name].cells[p] = v
        if piston_bodies is None or k in piston_bodies:
            for (nm, st, f, pf) in pist: d.piston(f'{nm}{k}', st, f, pf, name)
        pist = [(nm, st) + step_piston(f, pf, delta) for (nm, st, f, pf) in pist]
    return d

def victim_rel(delta, k):
    """slot-0 x of body X_k's contact and lateral origin, in X0's frame."""
    p = images({(0, 0, 0): G}, delta, k)
    return list(p)[0]
