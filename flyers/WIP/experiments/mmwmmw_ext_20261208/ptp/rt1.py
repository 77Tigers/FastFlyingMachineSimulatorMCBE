"""Route the push-then-pull skeleton: owner RBs (pow1 pairs, choice per body by index bits), glue by
spacetime_route (candidates in boxes around each body's lanes, lazy connectivity, caps).
python rt1.py CHOICE(6 bits: B push, B stick, A push, A stick, C push, C stick) CAP MARGIN"""
import sys, os, time, collections, pickle
from ptp1 import *
from spacetime_route import route, candidates
T0 = time.time()
ch = sys.argv[1]; cap = int(sys.argv[2]); m = int(sys.argv[3])
RBS = {'B': [((1, 3, 7), (1, 4, 6)), ((5, 3, 7), (5, 4, 6))], 'A': [((3, 4, 5), (3, 5, 4)), ((7, 4, 5), (7, 5, 4))],
       'C': [((3, 1, 3), (3, 2, 4)), ((7, 1, 3), (7, 2, 4))]}
d, con = skeleton()
i = 0
for b in 'BAC':
    for j in range(2): d.bodies[b].cells[RBS[b][j][int(ch[i])]] = ('R',); i += 1
e = d.check(); print('base', collections.Counter(x[0] for x in e))
cand = {}
for b, B in d.bodies.items():
    cs = [c for BB in d.bodies.values() for c in BB.cells]
    bx = tuple((min(c[i] for c in cs) - m - (3 if i == 0 else 0), max(c[i] for c in cs) + m + (2 if i == 0 else 0)) for i in range(3))
    cand.update(candidates(d, b, bx))
print('cand', len(cand), '%.1fs' % (time.time() - T0), flush=True)
sol = route(d, {}, budget=max(0.5, 4.75 - (time.time() - T0)), conn=os.environ.get('CONN', 'lazy') if os.environ.get('CONN') != 'flow' else True, cand=cand, caps={b: cap for b in d.bodies}, verbose=True)
print('route', sol and {k: len(v) for k, v in sol.items()}, '%.1fs' % (time.time() - T0))
if sol:
    for b, cs in sol.items():
        for c in cs: d.bodies[b].cells[c] = ('G',)
    print({b: len(B.cells) for b, B in d.bodies.items()}, collections.Counter(x[0] for x in d.check()))
    L = d.loads(); print('max load', max(v[0] + v[1] for v in L.values()))
    pickle.dump(d, open(f'rt1_{ch}_{cap}.pkl', 'wb'))
