"""Classify candidate glue cells for one body: which no_carrier errors each cell fixes, which errors it adds."""
import time
from chain import *

def classify(d, bname, xs, ys, zs):
    base = d.check()
    nc = {e for e in base if e[0] == 'no_carrier'}
    other = {repr(e) for e in base if e[0] != 'no_carrier'}
    b = d.bodies[bname]
    occ0 = set()
    for t in range(1):
        o, _ = d.state(d.instantiate(), 0); occ0 = set(o)
    res = {}
    for x in xs:
        for y in ys:
            for z in zs:
                p = (x, y, z)
                if p in occ0: continue
                b.cells[p] = ('G',)
                e = d.check()
                del b.cells[p]
                fixed = {(q[1], q[2]) for q in nc if q not in set(e)}
                bad = [q for q in e if q[0] != 'no_carrier' and repr(q) not in other]
                res[p] = (fixed, bad)
    return res

def show(res, xs, ys, zs, names=None):
    """per z layer: rows y, cols x. '#' bad, letter = fixes pistons, '.' neutral"""
    for z in zs:
        print(f'z={z}   x:' + ''.join(f'{x:>4d}' for x in xs))
        for y in ys:
            row = []
            for x in xs:
                r = res.get((x, y, z))
                if r is None: row.append('  ##'); continue
                fixed, bad = r
                if bad: row.append('   x')
                elif fixed:
                    s = ''.join(sorted({(f[1][1] if f[1][0]=='P' else f[1][1].upper()) + f[1][2:] for f in fixed}))
                    row.append(f'{s[:4]:>4s}')
                else: row.append('   .')
            print(f'  y={y:3d}  ' + ''.join(row))
