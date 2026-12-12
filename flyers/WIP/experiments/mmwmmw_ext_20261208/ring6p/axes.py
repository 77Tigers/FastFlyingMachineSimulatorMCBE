"""Candidate axes for the re-closed record ring: the new link X2 = A <-> X3 = R(C) needs A to carry R(C)'s stickies
(S11 @3, S8 @0) and R(C) to carry A's pushers (P38 @2, P58 @5); score = sum over the 4 needs of the distance (in the
carrier's slot-0 frame) from the piston's neighbour cells to the carrier's remaining glue (0 = one new pad cell
touching existing glue).  python axes.py FOLD [K]"""
import sys, time, collections
from rec6 import *
T0 = time.time(); fold = int(sys.argv[1]); K = int(sys.argv[2]) if len(sys.argv) > 2 else 15
d0, _ = base([])
for b, c in DROP: del d0.bodies[b].cells[c]
P = {p.name: p for p in d0.pistons}
A, C = d0.bodies['A'], d0.bodies['C']
gA = [c for c, k in A.cells.items() if k[0] == 'G']; gC = [c for c, k in C.cells.items() if k[0] == 'G']
k = 4 // fold
def man(a, b): return sum(abs(x - y) for x, y in zip(a, b))
res = []
for cy2 in range(-40, 41):
    for cz2 in range(-40, 41):
        if fold == 4 and (cy2 - cz2) % 2: continue
        pt, _ = rot(k, cy2, cz2); ipt, _ = rot(-k, cy2, cz2)
        sc = 0; det = []
        # A carries R(C)'s stickies: piston pos (world) = pt(P.P[t]); A frame cell = world - A.D[t]
        for nm, t in (('S11', 3), ('S8', 0)):
            w = pt(P[nm].P[t]); dmin = min(man((w[0] - A.D[t], w[1], w[2]), g) for g in gA) - 1
            sc += max(dmin - 1, 0); det.append(dmin)
        # R(C) carries A's pushers: in R(C)'s own frame the pusher sits at ipt(world)
        for nm, t in (('P38', 2), ('P58', 5)):
            w = ipt(P[nm].P[t]); dmin = min(man((w[0] - C.D[t], w[1], w[2]), g) for g in gC) - 1
            sc += max(dmin - 1, 0); det.append(dmin)
        res.append((sc, cy2, cz2, det))
res.sort()
for r in res[:K]: print(r)
print(len(res), '%.1fs' % (time.time() - T0))
if len(sys.argv) > 3:
    good = []
    for sc, cy2, cz2, det in res[:int(sys.argv[3])]:
        if time.time() - T0 > 4.6: print('time cap'); break
        d = ring(fold, cy2, cz2, drop=DROP); e = d.check()
        c = collections.Counter(x[0] for x in e)
        hard = sum(v for kk, v in c.items() if kk not in ('no_carrier', 'power'))
        if hard <= int(sys.argv[4] if len(sys.argv) > 4 else 0): good.append((hard, sc, cy2, cz2, dict(c)))
    print('checked; clean:', good)
