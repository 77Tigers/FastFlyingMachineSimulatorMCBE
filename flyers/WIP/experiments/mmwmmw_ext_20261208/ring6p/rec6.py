"""Symmetric rings from the PL22 record's own links.  The record is the 3-ring C -> B -> A -> C (ordered by wait slot;
each body's pushers ride the previous body, its stickies and their RB ride the next one).  Open it at the A -> C link
and close it with images: 6-ring C B A R(C) R(B) R(A), R = rot180 about an x-line (2-fold), or 12-ring with
R = rot90 (4-fold).  The links C -> B and B -> A keep the record's glue; the new link A -> R(C) has to be re-routed.
python rec6.py scan 2|4        -> axes ranked by the number of checker errors with the record's full glue
python rec6.py show 2|4 CY2 CZ2 -> error list for one axis (centre = (CY2/2, CZ2/2))"""
import sys, os, time, collections, pathlib
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'ptower'))
from pt1 import base, ROOT
from spacetime import Design, Piston, sx, nb, DIRS

ORDER = ['C', 'B', 'A']
# record glue of the A <-> C link (link.py) + A's RB (powers C's stickies)
DROP = {('A', (5, 2, 4)), ('A', (6, 2, 4)), ('C', (3, 4, 5)), ('C', (3, 3, 4))}


def rot(k, cy2, cz2):
    """rotation by k quarter turns about the x-line through (cy2/2, cz2/2); returns point map and direction map."""
    def pt(p):
        x, y, z = p
        Y, Z = 2 * y - cy2, 2 * z - cz2
        for _ in range(k % 4): Y, Z = -Z, Y
        return (x, (Y + cy2) // 2, (Z + cz2) // 2)
    def dr(di):
        v = DIRS[di]; x, y, z = v
        for _ in range(k % 4): y, z = -z, y
        return DIRS.index((x, y, z))
    return pt, dr


def ring(fold, cy2, cz2, drop=(), bodies=None):
    """fold 2 -> 6 bodies, fold 4 -> 12.  drop: cells to remove from the base copy (body, cell)."""
    d0, _ = base([])
    k = 4 // fold   # quarter turns between consecutive segments: rot180 = 2, rot90 = 1
    d = Design()
    for s in range(fold):
        pt, dr = rot(k * s, cy2, cz2)
        for j, b in enumerate(ORDER):
            B0 = d0.bodies[b]; nm = f'X{3 * s + j}'
            B = d.body(nm, B0.word, B0.mat)
            for c, kd in B0.cells.items():
                if (b, c) in drop: continue
                B.cells[pt(c)] = kd if kd[0] != 'O' else ('O', dr(kd[1]))
    names = {b: [f'X{3 * s + j}' for s in range(fold)] for j, b in enumerate(ORDER)}
    for s in range(fold):
        pt, dr = rot(k * s, cy2, cz2)
        for p in d0.pistons:
            v = f'X{3 * s + ORDER.index(p.victim)}'
            d.piston(f'{p.name}_{s}', p.sticky, p.f, pt(p.pf), v)
    return d


if __name__ == '__main__':
    T0 = time.time(); mode = sys.argv[1]; fold = int(sys.argv[2])
    if mode == 'scan':
        res = []
        for cy2 in range(-30, 31):
            for cz2 in range(-30, 31):
                if fold == 4 and (cy2 - cz2) % 2: continue
                d = ring(fold, cy2, cz2, drop=DROP)
                e = d.check()
                c = collections.Counter(x[0] for x in e)
                hard = sum(v for k, v in c.items() if k not in ('no_carrier', 'power'))
                res.append((hard, len(e), cy2, cz2, dict(c)))
            if time.time() - T0 > 4.5: print('time cap at', cy2); break
        res.sort()
        for r in res[:12]: print(r)
    else:
        cy2, cz2 = int(sys.argv[3]), int(sys.argv[4])
        d = ring(fold, cy2, cz2, drop=DROP); e = d.check()
        for x in e[:60]: print(x)
        print(len(e))
