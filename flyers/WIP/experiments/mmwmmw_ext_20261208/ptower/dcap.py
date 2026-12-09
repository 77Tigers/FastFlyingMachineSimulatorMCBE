"""Power plate D (word mwmmwm in the record frame) carrying the four RB roles of A and B: route its glue cap.
python dcap.py MAT S11 S8 S40 S60   (indices into the option lists)  [MARGIN]"""
import sys, time, itertools
from pt1 import *
from spacetime_route import route, candidates
T0 = time.time()
O = {'S11': [((6, 2, 2), ('O', 4)), ((6, 3, 3), ('O', 3))], 'S8': [((6, 1, 5), ('O', 5)), ((6, 0, 4), ('O', 2))],
     'S40': [((7, 3, 4), ('R',)), ((8, 4, 4), ('R',)), ((7, 4, 3), ('R',))], 'S60': [((7, 6, 5), ('R',)), ((8, 5, 5), ('R',)), ((7, 5, 6), ('R',))]}
mat = sys.argv[1]; idx = list(map(int, sys.argv[2:6])); m = int(sys.argv[6]) if len(sys.argv) > 6 else 1
d, _ = base(['A:R', 'B:R'])
Dd = d.body('D', (0, 1, 0, 1, 1, 0)[::-1] if False else tuple(1 if ch == 'm' else 0 for ch in 'mwmmwm'), mat)
for k, i in zip(('S11', 'S8', 'S40', 'S60'), idx):
    p, kind = O[k][i]; Dd.cells[p] = kind
e = d.check(); print('base', [x for x in e if x[0] != 'no_carrier'][:6])
cs = list(Dd.cells)
bx = tuple((min(c[i] for c in cs) - m, max(c[i] for c in cs) + m) for i in range(3))
best = None
p0 = O['S40'][idx[2]][0]
for q in nb(p0):
    if q in Dd.cells: continue
    Dd.cells[q] = ('G',)
    if not [x for x in d.check() if x[0] != 'no_carrier']:
        sol = route(d, {'D': bx}, budget=min(1.5, 4.6 - (time.time() - T0)), conn=['D'], carry=True, verbose=False)
        if sol is not None and (best is None or len(sol['D']) < best[0]): best = (len(sol['D']), q, sol['D'])
    del Dd.cells[q]
    if time.time() - T0 > 4.4: break
print(sys.argv[2:6], 'D cap', best and best[0] + 5, best, '%.1fs' % (time.time() - T0))
