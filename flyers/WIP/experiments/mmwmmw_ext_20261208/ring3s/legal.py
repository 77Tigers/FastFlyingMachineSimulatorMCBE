"""yz maps per x layer: legal free cells per body (no new hard error alone), fixed cells (upper case), lanes (#).
python legal.py SPEC.json [SOL.json]"""
import sys, json, os
import r3
from spacetime_route import candidates
spec = dict(r3.SPEC); spec.update(json.load(open(sys.argv[1])))
if len(sys.argv) > 2:
    for b, cs in json.load(open(sys.argv[2])).items():
        for c in cs: spec['cells'] = spec['cells'] + [[b, 'G', c]]
d = r3.build(spec)
box = json.loads(os.environ.get('R3BOX', '[[-6,3],[-3,4],[-3,4]]'))
leg = {b: {p for (_, p) in candidates(d, b, box)} for b in 'ABC'}
lanes = set()
for b, L in spec['lanes'].items():
    for y, z, x in L: lanes |= {(y, z), r3.R((0, y, z))[1:]}
for x in range(box[0][0], box[0][1] + 1):
    print('x =', x, '   (rows z high->low, cols y)  each cell: A B C legal letters or fixed')
    for z in range(box[2][1], box[2][0] - 1, -1):
        row = []
        for y in range(box[1][0], box[1][1] + 1):
            p = (x, y, z); s = ''
            fixed = [b for b in 'ABC' if p in d.bodies[b].cells]
            if fixed:
                k = d.bodies[fixed[0]].cells[p][0]
                s = '[' + fixed[0] + ('*' if k == 'R' else '') + ']'
            else:
                s = ''.join(b.lower() if p in leg[b] else '.' for b in 'ABC')
                if (y, z) in lanes: s = s.replace('.', '#', 1) if s == '...' else s
            row.append('%-5s' % s)
        print('  z%2d ' % z + ''.join(row))
