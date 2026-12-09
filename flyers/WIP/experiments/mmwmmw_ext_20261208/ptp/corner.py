"""Hand edits of segment-0 bodies of the symmetric push-then-pull 12-ring (c12s.pkl), applied to all four rot90
images; prints checker errors, components and loads.  python corner.py 'X0:-(-2,-1,1);X0:R(-1,1,2);X0:G(-1,0,1)' [OUT]"""
import sys, json, pickle, collections
sys.path.insert(0, '.')
from gen2 import comps
d = pickle.load(open('c12s.pkl', 'rb'))
sp, A, (cy2, cz2) = json.load(open('chain4.json'))[0]
def r90(c):
    Y, Z = 2 * c[0] - cy2, 2 * c[1] - cz2; Y, Z = -Z, Y
    return ((Y + cy2) // 2, (Z + cz2) // 2)
def rr(c, n):
    for _ in range(n): c = (c[0],) + r90(c[1:])
    return c
for op in sys.argv[1].split(';'):
    b, rest = op.split(':'); k = int(b[1:]); kind = rest[0]; c = eval(rest[1:])
    for s in range(4):
        B = d.bodies[f'X{(k + 3 * s) % 12}']; q = rr(c, s)
        if kind == '-': del B.cells[q]
        else: B.cells[q] = (kind,)
e = d.check(); print(collections.Counter(x[0] for x in e), e[:5])
cc = comps(d); print('components', {b: v for b, v in cc.items() if v != 1})
L = d.loads(); print('cells', [len(d.bodies[f'X{k}'].cells) for k in range(3)], 'loads', {b: max(v[0] + v[1] for (bb, t), v in L.items() if bb == b) for b in ('X0', 'X1', 'X2')})
if len(sys.argv) > 2 and (len(sys.argv) > 3 or (not e and all(v == 1 for v in cc.values()))): pickle.dump(d, open(sys.argv[2], 'wb')); print('saved')
