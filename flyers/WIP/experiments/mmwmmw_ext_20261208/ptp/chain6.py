"""Tight push-then-pull 6-ring geometries (cross-section only): A0 -> A1 -> A2 -> B0 -> B1 -> B2 -> A0 with B_k the
rot180 image of A_k.  Each body: diagonal lane pair (P, Q) with core column K (one shared lateral) and free shared
column S (the other).  Successor's core must touch the predecessor's S column and no foreign lane; lanes of different
bodies never touch; same-material bodies (A0 A2 B1 / A1 B0 B2) keep their lanes / cores >= 3 apart.
python chain6.py [N]  -> top N geometries (by spread), saved to chain6.json"""
import sys, json, time, itertools
T0 = time.time()
U = [(1, 0), (-1, 0), (0, 1), (0, -1)]
def ad(a, b): return abs(a[0] - b[0]) + abs(a[1] - b[1]) == 1
def add2(a, b): return (a[0] + b[0], a[1] + b[1])
def pairs_at(K):
    """lane pairs having K as a shared lateral: lanes K+u, K+v, u _|_ v; the other shared lateral S = K+u+v."""
    out = []
    for u, v in itertools.combinations(U, 2):
        if u[0] * v[0] + u[1] * v[1] != 0 or (u[0] + v[0], u[1] + v[1]) == (0, 0): continue
        a, b = add2(K, u), add2(K, v)
        for P, Q in ((a, b), (b, a)): out.append((P, Q, K, add2(K, add2(u, v))))
    return out
def ok_pair(bodies, new):
    P, Q, K, S = new
    for (P2, Q2, K2, S2) in bodies:
        for L in (P, Q):
            for L2 in (P2, Q2):
                if L == L2 or ad(L, L2): return False
            if L in (K2, S2) or ad(L, K2): return False
        if K in (P2, Q2, K2, S2) or ad(K, P2) or ad(K, Q2): return False
        if S in (P2, Q2): return False
    return True
res = []; st = {'chains': 0, 'close': 0, 'ring': 0}
A0s = pairs_at((0, 1))
for a0 in A0s:
    for K1 in [add2(a0[3], u) for u in U]:
        for a1 in pairs_at(K1):
            if not ok_pair([a0], a1) or not (ad(a1[2], a0[3])): continue
            for K2 in [add2(a1[3], u) for u in U]:
                for a2 in pairs_at(K2):
                    if not ok_pair([a0, a1], a2) or not ad(a2[2], a1[3]): continue
                    A = [a0, a1, a2]; st['chains'] += 1
                    for cy in range(-12, 13):
                        for cz in range(-12, 13):
                            im = lambda c: (cy - c[0], cz - c[1])
                            B = [tuple(im(c) for c in x) for x in A]
                            ring = A + B   # order A0 A1 A2 B0 B1 B2
                            DC = int(__import__('os').environ.get('DC', 1))
                            dd = lambda a, b: abs(a[0] - b[0]) + abs(a[1] - b[1])
                            if not (1 <= dd(B[0][2], A[2][3]) <= DC): continue
                            good = True; st['close'] += 1
                            for i in range(6):
                                if not ok_pair([ring[j] for j in range(6) if j != i], ring[i]): good = False; break
                            if not good: continue
                            st['ring'] += 1
                            # same material: indices with equal parity (A0 S, A1 H, A2 S, B0 H, B1 S, B2 H)
                            for i in range(6):
                                for j in range(i + 1, 6):
                                    if (i - j) % 2: continue
                                    ci = [ring[i][0], ring[i][1], ring[i][2]]; cj = [ring[j][0], ring[j][1], ring[j][2]]
                                    if min(abs(a[0] - b[0]) + abs(a[1] - b[1]) for a in ci for b in cj) < 3: good = False
                            if not good: continue
                            ys = [c[0] for x in ring for c in x[:3]]; zs = [c[1] for x in ring for c in x[:3]]
                            spread = (max(ys) - min(ys) + 1) * (max(zs) - min(zs) + 1)
                            res.append((spread, A, (cy, cz)))
res.sort(key=lambda r: r[0])
print(st, len(res), '%.1fs' % (time.time() - T0))
N = int(sys.argv[1]) if len(sys.argv) > 1 else 10
for r in res[:N]: print(r)
json.dump([[r[0], r[1], r[2]] for r in res[:200]], open('chain6.json', 'w'))
