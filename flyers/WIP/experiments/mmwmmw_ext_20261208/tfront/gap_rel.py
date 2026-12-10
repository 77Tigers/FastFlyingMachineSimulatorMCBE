"""Distance diagnostic for fit_rel.py: per open duty (sticky s at slot t), the smallest Manhattan distance from a free
side of the piston at that slot start to the glue of an engine body that moves in t (in that body's frame), and the
body's word.  usage: [RING=..] [AX=dy,dz] python gap_rel.py PHI DX"""
import sys, os
import fit_rel
from fit import NB, add
phi, dx = int(sys.argv[1]), int(sys.argv[2])
data = fit_rel.engine_data(); bl, comps, extra, snap, disp = data
d = fit_rel.build(phi, (dx,) + fit_rel.AX, comps, extra, disp)
base = d.check()
print('hard errors', sum(1 for e in base if e[0] != 'no_carrier'))
pist = {p.name: p for p in d.pistons}
for e in base:
    if e[0] != 'no_carrier': continue
    s, t, pos = e[2], e[1], e[3]
    best = []
    for i in range(len(comps)):
        E = d.bodies[f'E{i}']
        if not E.word[t]: continue
        glue = [c for c, v in E.cells.items() if v[0] == 'G']
        for q in (add(pos, v) for v in NB):
            loc = (q[0] - E.D[t], q[1], q[2])
            dm = min(abs(a[0] - loc[0]) + abs(a[1] - loc[1]) + abs(a[2] - loc[2]) for a in glue)
            best.append((dm, i, ''.join('m' if x else 'w' for x in E.word)))
    best.sort(); print(f'  {s}@{t}', best[:3])
