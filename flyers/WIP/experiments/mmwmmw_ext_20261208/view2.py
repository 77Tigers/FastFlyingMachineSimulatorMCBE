import sys
sys.argv = sys.argv[:1] + ['0'] + sys.argv[1:]
src = open('scan3.py').read().split("cands = []")[0]
exec(src)
from amap import allowed
delta = tuple(int(v) for v in sys.argv[2].split(',')); var = sys.argv[3]; oc = int(sys.argv[4])
t = build_kit(delta, var, oc)
ok, _ = allowed(t, delta)
e, d = errs(t, delta, 5)
occ, _ = d.state(d.instantiate(), 0)
X = [p[0] for p in t]; Y = [p[1] for p in t]; Z = [p[2] for p in t]
zs = range(min(Z) - 1, max(Z) + 2); ys = range(min(Y) - 1, max(Y) + 2)
print('template', t)
for x in range(min(X) - 1, max(X) + 2):
    lines = []
    for y in ys:
        row = ''
        for z in zs:
            p = (x, y, z)
            if p in t: row += {'G': 'G', 'R': 'R', 'O': 'O'}[t[p][0]]
            elif p in occ:
                it = occ[p]; row += 'p' if it[0] == 'P' else ('a' if it[0] == 'A' else it[1][1] if it[0] == 'B' else '?')
            elif p in ok: row += '.'
            else: row += 'x'
        lines.append(row)
    print(f'x={x:3d} ' + ' '.join(lines))
print('cols: each group = one y (from', ys.start, '), chars = z from', zs.start)
