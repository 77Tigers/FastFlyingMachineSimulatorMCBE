"""Fit X1Pb's RB and X2Pb's observer onto the joined T0 carrier body MT0S_j (both Pb carriers + 11 glue, 13 cells)
with as few cells as possible: a power cell next to the body's glue costs 1 cell, an option's power + glue cell
next to the body's glue costs 2.  rot90 images go to MT0S_1..3.  Slot level allows the T0 body 16 cells
(NOTES 11:05).  usage: python t0fit.py IN.pkl OUT.pkl   (IN: carriers joined, e.g. ../s1t/t0km.pkl)"""
import sys, pickle, time, itertools
sys.path.insert(0, '../../../../../tools')
from spacetime import nb
t0 = time.time()
d = pickle.load(open(sys.argv[1], 'rb'))
opts = pickle.load(open('powopts12.pkl', 'rb'))
NB = [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)]
rot = lambda c: (c[0], c[2] - 5, 6 - c[1])
def rotv(v): return (v[0], v[2], -v[1])
flip = {'S': 'H', 'H': 'S'}
B = [d.bodies[f'MT0S_{j}'] for j in range(4)]
glue = {c for c, v in B[0].cells.items() if v[0] == 'G'}
base = {repr(e) for e in d.check()}
def variants(s):
    out = []
    for o in opts[s]:
        _, wn, kind, mat, q, g, v = o
        m = mat; qq, gg, vv = q, g, v
        for k in range(4):
            if m == 'S':
                pc = {qq: ('R',) if kind == 'R' else ('O', NB.index(tuple(-x for x in vv)))}
                if any(y in glue for y in nb(qq)): out.append((1, pc))
                if any(y in glue for y in nb(gg)): out.append((2, {**pc, gg: ('G',)}))
            qq, gg, vv, m = rot(qq), rot(gg), rotv(vv), flip[m]
    return sorted(out, key=lambda x: x[0])
def put(cells, sign):
    for c, kind in cells.items():
        cc, kk = c, kind
        for j in range(4):
            if sign > 0: B[j].cells[cc] = kk
            else: B[j].cells.pop(cc, None)
            cc = rot(cc)
            if kk[0] == 'O': kk = ('O', NB.index(rotv(NB[kk[1]])))
V = {s: variants(s) for s in ('X1Pb', 'X2Pb')}
print({s: len(v) for s, v in V.items()})
best = None
for (ca, a), (cb, b) in sorted(itertools.product(V['X1Pb'], V['X2Pb']), key=lambda x: x[0][0] + x[1][0]):
    if set(a) & set(b): continue
    put(a, 1); put(b, 1)
    e = [x for x in d.check() if repr(x) not in base]
    left = [x for x in d.check() if x[0] == 'power']
    if not e and not left: best = (ca + cb, a, b); break
    put(a, -1); put(b, -1)
    if time.time() - t0 > 4.5: break
if best is None: print('no fit', f'{time.time() - t0:.1f}s'); sys.exit(1)
print('fit +%d cells' % best[0], best[1], best[2], 'body', len(B[0].cells), 'cells', 'errors', len(d.check()), f'{time.time() - t0:.1f}s')
pickle.dump(d, open(sys.argv[2], 'wb'))
