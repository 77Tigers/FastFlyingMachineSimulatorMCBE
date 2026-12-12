"""Two PL19 rings side by side sharing redstone: ring B = T(A) (mirror + translation, time shift tau).  Score each
non-colliding T by how many pistons of one ring have a glue cell of the other ring within distance 2 at the
piston's fire slot (room for a shared RB).  Save the best few designs (A + B, all RBs kept) for rbshare.py.
usage: python tworb.py [--tau K] [--top N]"""
import sys, pickle, itertools, time, copy
import v1add
from spacetime import nb, sx, Piston
from v1 import HERE
t0 = time.time()
a = sys.argv
TAU = int(a[a.index('--tau') + 1]) if '--tau' in a else 0
TOP = int(a[a.index('--top') + 1]) if '--top' in a else 5
A = pickle.load(open(HERE.parent / 'ptp' / 'pl19_six.pkl', 'rb'))
PA = A.instantiate()
def occA():
    o = {}
    for t in range(6):
        for b in A.bodies.values():
            for c, k in b.cells.items(): o[(t, b.pos(c, t))] = (b.name, k[0], b.word[t])
        for p in PA: o[(t, p.P[t])] = ('P', 'P', p.mv(t))
    return o
oA = occA()
def shiftkey(t, c):  # A's state at slot t seen as B's slot t - TAU
    t2 = (t - TAU) % 6; return (t2, sx(c, -4 * ((t2 + TAU) // 6)))
oAs = {shiftkey(t, c): x for (t, c), x in oA.items()}
fireA = [(p.f, p.P[p.f]) for p in PA]
mirrors = {'id': lambda c: c, 'y': lambda c: (c[0], -c[1], c[2]), 'z': lambda c: (c[0], c[1], -c[2]), 'yz': lambda c: (c[0], -c[1], -c[2])}
def near(o, t, pos):
    for dx, dy, dz in itertools.product((-2, -1, 0, 1, 2), repeat=3):
        if 0 < abs(dx) + abs(dy) + abs(dz) <= 2:
            x = o.get((t, (pos[0] + dx, pos[1] + dy, pos[2] + dz)))
            if x and x[1] == 'G': return True
    return False
res = []
for mn, M in mirrors.items():
    for v in itertools.product(range(-2, 3), range(-9, 10), range(-7, 8)):
        T = lambda c, M=M, v=v: tuple(x + y for x, y in zip(M(c), v))
        oB = {(t, T(c)): x for (t, c), x in oAs.items()}
        if any(k in oA for k in oB): continue
        sA = sum(near(oB, f, pos) for f, pos in fireA)
        fireB = [shiftkey(f, pos) for f, pos in fireA]
        sB = sum(near(oA, t, T(pos)) for t, pos in fireB)
        res.append((sA + sB, sA, sB, mn, v))
res.sort(reverse=True)
print('tau', TAU, 'transforms', len(res), 'time %.1f' % (time.time() - t0))
for r in res[:TOP]: print(r)
