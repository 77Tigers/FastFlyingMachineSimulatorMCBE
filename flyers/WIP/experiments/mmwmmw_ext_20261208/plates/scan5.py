"""Scan clean placements of one f0 hopper module (with its image) on top of c5.base() (+ already chosen modules).
usage: python scan5.py TYPE [x0 x1 y0 y1 z0 z1]   TYPE in HB1 HB2 QB1 QB2 (T4 / Q, push / pull at fire slot 0)"""
import sys, time
from c5 import *

def mods(D, chosen):
    for (kind, name, p, v, pw) in chosen:
        getattr(D, kind)(name, 0, p, v, pw)

def scan(typ, region, chosen=(), pw_bodies=None):
    kind = 'push' if typ.endswith('1') else 'pull'
    v = 'T4' if typ.startswith('H') else 'Q'
    pwb = pw_bodies or ([v] if v == 'T4' else ['Q', 'T4'])
    out = []
    T = time.time()
    (x0, x1), (y0, y1), (z0, z1) = region
    for x in range(x0, x1 + 1):
        for y in range(y0, y1 + 1):
            for z in range(z0, z1 + 1):
                p = (x, y, z)
                es = LAT + ([X] if kind == 'pull' else [])
                for b in pwb:
                    for e in es:
                        D = base(); mods(D, chosen)
                        try:
                            getattr(D, kind)(typ, 0, p, v, (b, e))
                        except Exception:
                            continue
                        if errs(D.d): continue
                        Pg = [c for c, k in D.d.bodies['P'].cells.items() if k[0] == 'G']
                        dist = min(sum(abs(p[i] - c[i]) for i in range(3)) for c in Pg)
                        out.append((dist, p, b, e))
        if time.time() - T > 4.5: print('time cap at x', x); break
    return sorted(out)

if __name__ == '__main__':
    typ = sys.argv[1]
    r = list(map(int, sys.argv[2:8])) if len(sys.argv) > 7 else [-3, 7, -4, 4, -3, 3]
    res = scan(typ, ((r[0], r[1]), (r[2], r[3]), (r[4], r[5])))
    print(len(res), 'clean'); 
    for o in res[:25]: print(o)
