"""Screw-symmetric mmwmmw chain: body n+1 = body n delayed one slot and shifted by DELTA.
Template = body 0 (class 0) in its slot-0 frame: cells {pos: kind}, pistons [(name, sticky, f, pos_f)].
Carriers are chosen by the checker (any moving glue); materials alternate S/H."""
import sys, pathlib, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[4] / 'tools'))
from spacetime import Design, Piston, sx, add

def word(c):
    return [0 if t % 3 == c % 3 else 1 for t in range(6)]
def Dc(c):
    w = word(c); return [sum(w[:t]) for t in range(7)]

def step_cell(p, c, delta):
    """slot-0 position of a body-n cell -> slot-0 position in body n+1 (class c -> c+1)."""
    d = Dc(c)[5] - 4
    return (p[0] + d + delta[0], p[1] + delta[1], p[2] + delta[2])

def step_piston(f, pf, delta):
    nf = f + 1
    p = add(pf, delta)
    if nf >= 6:
        nf -= 6; p = sx(p, -4)
    return nf, p

def build(tmpl_cells, tmpl_pistons, delta, n_bodies, with_pistons=None, mats='SH', extra=None):
    """extra: {n: {pos: kind}} cells added to body n (its slot-0 frame)."""
    d = Design()
    cells, pist = dict(tmpl_cells), list(tmpl_pistons)
    for n in range(n_bodies):
        c = n % 3
        b = d.body(f'X{n}', word(c), mats[n % 2])
        allc = dict(cells)
        if extra and n in extra: allc.update(extra[n])
        for p, k in allc.items():
            if k == 'G': d.glue(b.name, p)
            elif k == 'R': d.rb(b.name, p)
            else: d.obs(b.name, p, k[1])
        if with_pistons is None or n in with_pistons:
            for (nm, st, f, pf) in pist:
                d.piston(f'{nm}{n}', st, f, pf, b.name)
        cells = {step_cell(p, c, delta): k for p, k in cells.items()}
        pist = [(nm, st) + step_piston(f, pf, delta) for (nm, st, f, pf) in pist]
    return d
