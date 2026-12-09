"""draw one body's cells of a routed pick in a slot frame: python drawb.py PICK BODY SLOT"""
import sys, json, importlib
from w3 import *
pick, b, s = sys.argv[1], sys.argv[2], int(sys.argv[3])
mods = importlib.import_module(pick).MODS
d0 = build(mods).d; d = build(mods).d
for bb, cs in json.load(open(f'{pick}_sol.json')).items():
    for c in cs: d.bodies[bb].cells[tuple(c)] = ('G',)
B = d.bodies[b]
pts = {sx(c, B.D[s]): k for c, k in B.cells.items()}; base = {sx(c, B.D[s]) for c in d0.bodies[b].cells}
others = {}
for ob, OB in d.bodies.items():
    if ob == b: continue
    for c in OB.cells: others[sx(c, OB.D[s])] = ob[-1] if ob.startswith('W') else ob.lower()
pis = {p.P[s]: '>' if not p.sticky else '<' for p in d.pistons}
xs = sorted({p[0] for p in pts}); ys = sorted({p[1] for p in pts}); zs = sorted({p[2] for p in pts})
for z in range(zs[0] - 1, zs[-1] + 2):
    print('z', z)
    for y in range(ys[-1] + 1, ys[0] - 2, -1):
        row = ''
        for x in range(xs[0] - 1, xs[-1] + 3):
            k = pts.get((x, y, z))
            row += (k[0] if (x, y, z) in base else '+') if k else pis.get((x, y, z), others.get((x, y, z), '.'))
        print(f'{y:3d} {row}')
