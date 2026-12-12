"""Lifecycle explorer: one victim (class v) with 4 actuations, each in its own lane around a lane block.
spec: list of (name, kind, fire, lane(y,z), contact x) ; kind 'push' (fires at f, pushes cell at pos+1) or 'pull'
(sticky facing -X, extends at f, pulls at f+1 the cell at pos-2 at start of f+1).
Prints, per carrier class, the clean single pad cells (which piston-slots they carry) and unique power options
(RB on a body of class c at a lateral cell / observer)."""
import sys, itertools
from chain import word, Dc
sys.path.insert(0, '../../../../tools')
from spacetime import Design, DIRS

def build(v, spec, extra_cells=()):
    d = Design()
    D = Dc(v)
    d.body('V', word(v), 'S')
    for (nm, kind, f, lane, cx) in spec:
        d.glue('V', (cx, lane[0], lane[1]))
        ff = f % 6; w = -4 if f >= 6 else 0
        if kind == 'push':
            # contact cell at slot-0 x cx; at start of slot ff it is at cx + D[ff]; pusher one behind
            d.piston(nm, False, ff, (cx + D[f] - 1 + w, lane[0], lane[1]), 'V')
        else:
            # victim cell at cx; at start of f+1 it must be at pos-2: cx + D[f+1] = pos - 2
            d.piston(nm, True, ff, (cx + D[f + 1] + 2 + w, lane[0], lane[1]), 'V')
    for p in extra_cells: d.glue('V', p)
    for c in range(3):
        d.body(f'K{c}', word(c), 'H')
    return d

def scan(v, spec, extra=(), lanes_box=None):
    d = build(v, spec, extra)
    base = d.check()
    nc = {e for e in base if e[0] == 'no_carrier'}
    lanes = [s[3] for s in spec]
    ys = range(min(l[0] for l in lanes) - 2, max(l[0] for l in lanes) + 3)
    zs = range(min(l[1] for l in lanes) - 2, max(l[1] for l in lanes) + 3)
    vc = set(d.bodies['V'].cells)
    out = {}
    for c in range(3):
        rel = {0: 'own', 1: 'C', 2: 'E'}[(c - v) % 3]
        b = d.bodies[f'K{c}'] if rel != 'own' else d.bodies['V']
        rows = []
        for y in ys:
            for z in zs:
                for x in range(-8, 9):
                    p = (x, y, z)
                    if p in vc: continue
                    b.cells[p] = ('G',)
                    e = d.check()
                    del b.cells[p]
                    fixed = sorted((q[2], q[1]) for q in nc if q not in e)
                    bad = [q for q in e if q[0] != 'no_carrier' and q not in base]
                    if fixed and not bad: rows.append((p, fixed))
        out[rel] = rows
    return d, base, out

if __name__ == '__main__':
    pass
