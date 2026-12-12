"""cand.py with host stubs: the clamp host cell h may be any cell reachable from B11's honey through k added honey
cells (stub, rides with B11).  Score: k (host load ~ 15 + 2 pistons + k).  Plate / pistons / stub must miss every
engine block (both engines) at every slot.  Usage: python cand2.py KMAX"""
import sys, pickle, itertools, collections, time
t0 = time.time()
sys.path.insert(0, '.')
from occw import occ, H0, S, feasible
X = (1, 0, 0)
def add(a, b, k=1): return (a[0] + k * b[0], a[1] + k * b[1], a[2] + k * b[2])
NB = ((1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1))
def nb(p): return [add(p, d) for d in NB]
DP = [0, 0, 1, 2, 2, 3]; DE = [0, 1, 2, 3, 4, 4]; DO = [0, 1, 1, 1, 2, 3]
U = [(0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)]
KMAX = int(sys.argv[1]) if len(sys.argv) > 1 else 4
honey = [p for p in H0 if S[0][p] == 2]
H0s = set(H0)
# E-only occupancy in host frame (O added per placement below), cells unsafe for the stub
oc0 = occ(0, 0)  # Y2=Z2=0 puts O far away (negative y/z) - E part only matters here
def hostframe_bad(O, t):
    return {add(q, X, -DE[t]) for q in O[t]}
res = []
seen_pl = {}
for Y2 in range(14, 30):
  for Z2 in range(18, 40):
    pass
# candidate h: BFS from honey over cells safe w.r.t. E occupancy (O checked per candidate)
badE = set()
for t in range(6):
    for q in oc0[t]:
        if q[1] < 0 or q[2] < 0: continue  # O part when Y2=Z2=0
        qq = add(q, X, -DE[t]); badE.add(qq); badE.update(nb(qq))
dist = {p: 0 for p in honey}; prev = {}
dq = collections.deque(honey)
while dq:
    c = dq.popleft()
    if dist[c] >= KMAX: continue
    for n in nb(c):
        if n in dist or n in H0s or n in badE: continue
        dist[n] = dist[c] + 1; prev[n] = c; dq.append(n)
cands = []
for h0, k in dist.items():
    stub = []; c = h0
    while c in prev: stub.append(c); c = prev[c]
    h = add(h0, X, 4)
    for p, s in itertools.permutations(U, 2):
        if p[1] * s[1] + p[2] * s[2] != 0 or add(p, s) == (0, 0, 0): continue
        cands.append((k, h0, p, s, stub))
cache = {}
ok = []
for k, h0, p, s, stub in sorted(cands):
    if time.time() - t0 > 4.5: print('time cap'); break
    h = add(h0, X, 4)
    r = add(add(h, p, -1), s, -1)
    Y2, Z2 = 2 * r[1], 2 * r[2]
    if not feasible(Y2, Z2): continue
    R = lambda q: (q[0], Y2 - q[1], Z2 - q[2])
    plate = {r: 'R'}
    for kk in (1, -1, -2, -3): plate[add(r, X, kk)] = 'G'
    c1 = add(add(r, p), X); c2 = add(add(r, s), X, -3)
    for c in (c1, c2, R(c1), R(c2)): plate[c] = 'G'
    Ep = [(add(r, p), False), (add(r, s), True)]
    Op = [(add(R(q), X, -2), st) for q, st in Ep]
    if (Y2, Z2) not in cache: cache[(Y2, Z2)] = occ(Y2, Z2, T=range(24, 300, 2))
    O = cache[(Y2, Z2)]
    bad = None
    hostE = set(H0) | set(stub)
    for t in range(6):
        cells = {}
        for q in plate: cells[add(q, X, DP[t] - DP[4])] = 'plate'
        for q, st in Ep:
            cells[add(q, X, DE[t] - 4)] = 'Epist'
            if t in (4, 5): cells[add(q, X, DE[t] - 4 + (-1 if st else 1))] = 'Earm'
        for q, st in Op:
            cells[add(q, X, DO[t] - 1)] = 'Opist'
            if t in (1, 2): cells[add(q, X, DO[t] - 1 + (-1 if st else 1))] = 'Oarm'
        for q in stub: cells[add(q, X, DE[t])] = 'Estub'; cells[R(add(q, X, DE[(t + 3) % 6] + (4 if t >= 3 else 0) - 2))] = 'Ostub'
        hE = {add(q, X, DE[t]): S[0].get(q, 2) for q in hostE}
        hO = {R(add(q, X, DE[(t + 3) % 6] + (4 if t >= 3 else 0) - 2)): S[0].get(q, 2) for q in hostE}
        for q, what in cells.items():
            if q in O[t] or (what[1:] != 'stub' and (q in hE or q in hO)): bad = ('overlap', t, what, q); break
            for n in nb(q):
                if n in O[t]: bad = ('touch', t, what, q, n); break
                if what[1:] != 'stub' and what != 'plate' and (hE.get(n) == 6 or hO.get(n) == 6): bad = ('hostRB', t, what, q); break
            if bad: break
        if bad: break
    if bad is None: ok.append((k, h0, p, s, stub, (Y2, Z2)))
print(len(cands), 'cands', len(ok), 'clean', '%.1fs' % (time.time() - t0))
for o in ok[:30]: print(o)
pickle.dump(ok, open('cand2_ok.pkl', 'wb'))
