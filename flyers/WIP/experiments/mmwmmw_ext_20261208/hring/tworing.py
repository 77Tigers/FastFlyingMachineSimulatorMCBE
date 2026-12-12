"""Two strict mmwmmw rings carrying each other's pushers: ring A = a half-stripped ring, ring B = a mirror/translate of A.
Score each transform by how many lost carriers (A's and B's) the other ring supplies; check the best with the checker.
usage: python tworing.py IN.pkl [--top 10] [--save OUT.pkl]"""
import sys, pickle, copy, time, itertools
import v1add
from spacetime import nb, sx, Piston
from collections import Counter
t0 = time.time()
A = pickle.load(open(sys.argv[1], 'rb'))
P = A.instantiate()
def occ(d, Ps, T):
    o = {}
    for t in range(6):
        for b in d.bodies.values():
            for c, k in b.cells.items(): o[(t, T(b.pos(c, t)))] = (b.name, k[0], b.word[t])
        for p in Ps: o[(t, T(p.P[t]))] = ('P:' + p.name, 'P', p.mv(t))
    return o
I = lambda c: c
oA = occ(A, P, I)
needA = [(e[1], e[2], e[3]) for e in A.check() if e[0] == 'no_carrier']
def covered(needs, o, T):
    n = 0
    for t, name, pos in needs:
        ok = any((t, q) in o and o[(t, q)][1] == 'G' and o[(t, q)][2] for q in nb(pos)) or ((t, sx(pos, -1)) in o and o[(t, sx(pos, -1))][2])
        n += ok
    return n
mirrors = {'id': lambda c: c, 'y': lambda c: (c[0], -c[1], c[2]), 'z': lambda c: (c[0], c[1], -c[2]), 'yz': lambda c: (c[0], -c[1], -c[2])}
res = []
TAU = int(sys.argv[sys.argv.index('--tau') + 1]) if '--tau' in sys.argv else 0
def shift(t, c):  # B at slot t shows A at slot t + TAU
    s = t + TAU; return (s % 6, sx(c, 4 * (s // 6)))
oAs = {}
for (t, c), x in oA.items():  # re-key A's occupancy by B's slot
    t2 = (t - TAU) % 6; c2 = sx(c, -4 * ((t2 + TAU) // 6))
    oAs[(t2, c2)] = x
needAs = []
for t, name, pos in needA:
    t2 = (t - TAU) % 6; needAs.append((t2, name, sx(pos, -4 * ((t2 + TAU) // 6))))
for mn, M in mirrors.items():
    for v in itertools.product(range(-2, 3), range(-10, 11), range(-8, 9)):
        T = lambda c, M=M, v=v: tuple(a + b for a, b in zip(M(c), v))
        oB = {(t, T(c)): x for (t, c), x in oAs.items()}
        if any(k in oA for k in oB): continue
        # A's needs covered by B, B's needs covered by A
        cA = covered(needA, oB, I); cB = covered([(t, n, T(p)) for t, n, p in needAs], oA, I)
        if cA + cB: res.append((cA + cB, mn, v))
res.sort(reverse=True)
print('tau', TAU, 'transforms', len(res), 'time %.1f' % (time.time() - t0))
for r in res[:int(sys.argv[sys.argv.index('--top') + 1]) if '--top' in sys.argv else 10]: print(r)
