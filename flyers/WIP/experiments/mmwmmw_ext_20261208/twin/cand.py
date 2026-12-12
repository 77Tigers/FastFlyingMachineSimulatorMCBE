"""Unit A clamps on the twin engines' rear hosts B11 (E, rests 4,5) and B11' (O = rot180 image, rests 1,2).
Plate (class rests 0,3) frame at slot 4: RB r = h - p - s (h a B11 honey cell at slot 4, p/s orthonormal in y-z);
E pusher r+p, sticky r+s (fire 4); O = rot180 about the core line through r (fire 1); plate = core r-3x..r+x
+ contacts.  The rotation axis is r, so (Y2, Z2) = 2 r.  Prints candidates that miss every engine block."""
import sys, pickle, itertools, collections, time, os
t0 = time.time()
sys.path.insert(0, '.')
from occw import occ, H0, S
X = (1, 0, 0)
def add(a, b, k=1): return (a[0] + k * b[0], a[1] + k * b[1], a[2] + k * b[2])
def nb(p): return [add(p, d) for d in ((1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1))]
DP = [0, 0, 1, 2, 2, 3]; DE = [0, 1, 2, 3, 4, 4]; DO = [0, 1, 1, 1, 2, 3]
U = [(0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)]
honey = [p for p in H0 if S[0][p] == 2]; rbs = [p for p in H0 if S[0][p] == 6]
cache = {}
out = []
for h0 in honey:
    h = add(h0, X, 4)
    for p, s in itertools.permutations(U, 2):
        if p[1] * s[1] + p[2] * s[2] != 0 or p == s or add(p, s) == (0, 0, 0): continue
        r = add(add(h, p, -1), s, -1)
        Y2, Z2 = 2 * r[1], 2 * r[2]
        R = lambda q: (q[0], Y2 - q[1], Z2 - q[2])
        plate = {r: 'R'}
        for k in (1, -1, -2, -3): plate[add(r, X, k)] = 'G'
        c1 = add(add(r, p), X); c2 = add(add(r, s), X, -3)
        for c in (c1, c2, R(c1), R(c2)): plate[c] = 'G'
        Ep = [(add(r, p), False), (add(r, s), True)]
        Op = [(add(R(q), X, -2), st) for q, st in Ep]   # at slot 1
        if (Y2, Z2) not in cache: cache[(Y2, Z2)] = occ(Y2, Z2)
        O = cache[(Y2, Z2)]
        bad = None
        for t in range(6):
            cells = {}
            for q, k in plate.items(): cells[add(q, X, DP[t] - DP[4])] = 'plate'
            for q, st in Ep:
                cells[add(q, X, DE[t] - 4)] = 'Epist'
                if t in (4, 5): cells[add(q, X, DE[t] - 4 + (-1 if st else 1))] = 'Earm'
            for q, st in Op:
                cells[add(q, X, DO[t] - 1)] = 'Opist'
                if t in (1, 2): cells[add(q, X, DO[t] - 1 + (-1 if st else 1))] = 'Oarm'
            # hosts at slot t
            hE = {add(q, X, DE[t]): S[0][q] for q in H0}
            hO = {(q[0] + DE[(t + 3) % 6] + (4 if t + 3 >= 6 else 0) - 2, Y2 - q[1], Z2 - q[2]): S[0][q] for q in H0}
            for q, what in cells.items():
                if q in O[t] or q in hE or q in hO: bad = ('overlap', t, what, q); break
                for n in nb(q):
                    if n in O[t]: bad = ('touch', t, what, q, n); break
                    if what != 'plate' and (hE.get(n) == 6 or hO.get(n) == 6): bad = ('hostRB', t, what, q); break
                if bad: break
            if bad: break
        out.append((bad is None, h0, p, s, (Y2, Z2), bad))
ok = [o for o in out if o[0]]
print(len(out), 'candidates,', len(ok), 'clean', '%.1fs' % (time.time() - t0))
for o in ok: print(o[1:5])
for o in out[:200]:
    if not o[0]: print('  ', o[1:])
pickle.dump(ok, open('cand_ok.pkl', 'wb'))
