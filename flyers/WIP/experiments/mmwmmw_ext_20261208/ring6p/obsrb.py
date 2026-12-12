"""Observer -> RB swap in the routed ring: remove the observers of one record body's copies (their pushers lose
power) and look for an RB on the copies' carrier body (the body carrying those pushers) that powers them, alone or
as the carrier's only RB (replacing its record RB).  python obsrb.py PKL FOLD CY2 CZ2 BODY(A|B|C)"""
import sys, time, collections, pickle
from rec6 import *
T0 = time.time()
d = pickle.load(open(sys.argv[1], 'rb')); fold, cy2, cz2 = map(int, sys.argv[2:5]); V = sys.argv[5]
k = 4 // fold; n = 3 * fold; pt, dr = rot(k, cy2, cz2)
vi = ORDER.index(V); ci = (vi + 1) % 3       # pushers ride the next body (carrier Z)
def hard(e): return [x for x in e if x[0] not in ('power',)]
def imgs(c):
    out = [c]
    for _ in range(fold - 1): out.append(pt(out[-1]))
    return out
h0 = collections.Counter(x[0] for x in d.check())
obs = [c for c, kd in d.bodies[f'X{vi}'].cells.items() if kd[0] == 'O']
for s in range(fold):
    B = d.bodies[f'X{3 * s + vi}']
    for c in [c for c, kd in B.cells.items() if kd[0] == 'O']: del B.cells[c]
e = d.check(); print('without', V, 'observers:', collections.Counter(x[0] for x in e), [x for x in e if x[0] == 'power'][:6])
# carrier of segment 0 copy of V: X{vi+1} (for V = A that is X3 = R(C), segment 1 -> use the body whose index is vi+1)
cb = f'X{(vi + 1) % n}'; Cb = d.bodies[cb]
orb = [c for c, kd in Cb.cells.items() if kd[0] == 'R']
cells = sorted({r for c in Cb.cells for q in nb(c) for r in nb(q) + [q] if r not in Cb.cells})
def bodies_of(c):   # symmetric images: carrier copies are X{(vi+1+3s) % n}
    out = []; q = c
    for s in range(fold): out.append((f'X{(vi + 1 + 3 * s) % n}', q)); q = pt(q)
    return out
nP = sum(x[0] == 'power' for x in e); best = []
for mode in ('add', 'replace'):
    for c in cells:
        im = bodies_of(c); rm = bodies_of(orb[0]) if mode == 'replace' else []
        for b, q in rm: del d.bodies[b].cells[q]
        for b, q in im: d.bodies[b].cells[q] = ('R',)
        e2 = d.check()
        for b, q in im: del d.bodies[b].cells[q]
        for b, q in rm: d.bodies[b].cells[q] = ('R',)
        cnt = collections.Counter(x[0] for x in e2)
        extra = sum(v for kk, v in cnt.items() if kk not in ('power', 'no_carrier')) - sum(v for kk, v in h0.items() if kk not in ('power', 'no_carrier'))
        best.append((cnt['power'], extra, cnt['no_carrier'], mode, c))
    if time.time() - T0 > 4.5: break
best.sort(); print('power errors before', nP)
for r in best[:10]: print(r)
print('%.1fs' % (time.time() - T0))
