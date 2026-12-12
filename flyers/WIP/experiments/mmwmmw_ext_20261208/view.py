import sys
from amap import *
from scan_delta import kit
from join import errs
delta = tuple(int(v) for v in sys.argv[1].split(','))
t = kit(delta)
ok, tt = allowed(t, delta)
e, d = errs(t, delta, 5)
# occupancy of other bodies at slot 0 (for orientation)
occ, _ = d.state(d.instantiate(), 0)
xs = sorted({p[0] for p in t}); ys = range(min(p[1] for p in t) - 1, max(p[1] for p in t) + 2)
zs = range(min(p[2] for p in t) - 1, max(p[2] for p in t) + 2)
for x in range(min(xs) - 1, max(xs) + 2):
    print(f'x={x}   (rows y, cols z {zs.start}..{zs.stop-1})')
    for y in ys:
        row = ''
        for z in zs:
            p = (x, y, z)
            if p in t: row += {'G': 'G', 'R': 'R', 'O': 'O'}[t[p][0]]
            elif p in occ:
                it = occ[p]; row += 'p' if it[0] == 'P' else ('a' if it[0] == 'A' else it[1][1].lower() if it[0]=='B' else '?')
            elif p in ok: row += '.'
            else: row += 'x'
        print(f'  y={y:3d} {row}')
