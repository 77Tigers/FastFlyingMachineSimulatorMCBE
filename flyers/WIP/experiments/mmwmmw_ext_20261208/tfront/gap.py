"""Diagnostic: per ring sticky (n4_27 ring behind mixed_screw_pl15), the Manhattan distance at its fire slot from the
sticky to the nearest glue of each rear engine body (E0-E5) and whether that body's word can power it there (RB at
f = w+2 rule is enforced by the checker later; here only geometry).  usage: python gap.py PHI DX"""
import sys, fit
phi, dx = int(sys.argv[1]), int(sys.argv[2])
bl, comps, extra, snap, disp = fit.engine_data()
T = (dx, 3, 13); d = fit.build(phi, T, bl, comps, extra, disp)
ep = fit.engine_pistons(snap, phi, T)
for p in [p for p in d.pistons if p.sticky]:
    f = p.f; pos = p.P[f]; row = []
    for i in range(20):
        E = d.bodies[f'E{i}']
        cs = [(c[0] + E.D[f], c[1], c[2]) for c, v in E.cells.items() if v[0] == 'G']
        dist = min(sum(abs(a - b) for a, b in zip(c, pos)) for c in cs)
        row.append(dist)
    pd = min((sum(abs(a - b) for a, b in zip(q, pos)) for q in ep[f]), default=99)
    best = sorted(range(20), key=lambda i: row[i])[:3]
    print(p.name, 'f', f, 'pos', pos, 'nearest engine glue', [(f'E{i}', ''.join('m' if w else 'w' for w in d.bodies[f'E{i}'].word), row[i]) for i in best], 'engine piston', pd)
