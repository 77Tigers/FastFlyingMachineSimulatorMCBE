"""Two-phase routing of the push-then-pull skeleton: (1) no-connectivity pads, (2) candidates restricted to cells within
R of that solution (same body), connectivity by flow (or lazy).  python rt2.py CHOICE MARGIN R CAP [lazy]"""
import sys, os, time, collections, pickle
from ptp1 import *
from spacetime_route import route, candidates
T0 = time.time()
ch = sys.argv[1]; m = int(sys.argv[2]); R = int(sys.argv[3]); cap = int(sys.argv[4]); lazy = len(sys.argv) > 5
RBS = {'B': [((1, 3, 7), (1, 4, 6)), ((5, 3, 7), (5, 4, 6))], 'A': [((3, 4, 5), (3, 5, 4)), ((7, 4, 5), (7, 5, 4))],
       'C': [((3, 1, 3), (3, 2, 4)), ((7, 1, 3), (7, 2, 4))]}
def build(ch):
    d, con = skeleton(); i = 0
    for b in 'BAC':
        for j in range(2): d.bodies[b].cells[RBS[b][j][int(ch[i])]] = ('R',); i += 1
        if os.environ.get('CORE') and ch[i - 2] == ch[i - 1]:   # Unit A core column RB,G,G,G,RB
            r0 = RBS[b][0][int(ch[i - 2])]
            for dx in (1, 2, 3): d.bodies[b].cells[(r0[0] + dx, r0[1], r0[2])] = ('G',)
    return d
d = build(ch)
cs = [c for BB in d.bodies.values() for c in BB.cells]
bx = tuple((min(c[i] for c in cs) - m - (3 if i == 0 else 0), max(c[i] for c in cs) + m + (2 if i == 0 else 0)) for i in range(3))
cand = {}
for b in d.bodies: cand.update(candidates(d, b, bx))
sol = route(d, {}, budget=1.0, conn=False, minload=bool(os.environ.get('MINLOAD')), cand=cand, verbose=False)
print('nocon', {b: len(v) for b, v in sol.items()}, '%.1fs' % (time.time() - T0))
def comps(d):
    out = {}
    for b, B in d.bodies.items():
        seen = set(); n = 0
        for c0 in B.cells:
            if c0 in seen: continue
            n += 1; st = [c0]; seen.add(c0)
            while st:
                c = st.pop()
                if B.cells[c][0] != 'G' and c != c0: continue
                for q in nb(c):
                    if q in B.cells and q not in seen and (B.cells[c][0] == 'G' or B.cells[q][0] == 'G'): seen.add(q); st.append(q)
        out[b] = n
    return out
def man(a, b): return sum(abs(x - y) for x, y in zip(a, b))
sub = {}
for (b, c), v in cand.items():
    near = list(sol[b]) + list(d.bodies[b].cells)
    if min(man(c, q) for q in near) <= R: sub[(b, c)] = v
print('restricted', len(sub), 'of', len(cand), flush=True)
d = build(ch)   # route() leaves its answer in the design: start phase 2 from the bare skeleton
sol2 = route(d, {}, budget=max(0.5, 4.75 - (time.time() - T0)), conn='lazy' if lazy else True, cand=sub,
             caps={b: cap for b in d.bodies}, verbose=True, hint=sol, minload=bool(os.environ.get('MINLOAD2')))
print('route', sol2 and {k: len(v) for k, v in sol2.items()}, '%.1fs' % (time.time() - T0))
if sol2:
    for b, cs in sol2.items():
        for c in cs: d.bodies[b].cells[c] = ('G',)
    print({b: len(B.cells) for b, B in d.bodies.items()}, collections.Counter(x[0] for x in d.check()), 'components', comps(d))
    L = d.loads(); print('max load', max(v[0] + v[1] for v in L.values()))
    pickle.dump(d, open(f'rt2_{ch}_{cap}.pkl', 'wb'))
