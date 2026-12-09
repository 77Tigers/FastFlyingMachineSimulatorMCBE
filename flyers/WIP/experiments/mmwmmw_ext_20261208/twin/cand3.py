"""Exact Unit A geometry on the twin hosts.  Slot-4 frame, core origin r0, lane d (unit y/z):
plate glue r0+3x,4x,5x, contacts r0+3x+-d, RBs r0+2x, r0+6x; E (=TB, fires 4) pusher r0+2x-d, sticky r0+6x-d;
O (=TA) is the rot180 about the core line (fires 1).  E's host is B11 plus a honey stub tree reaching both pistons;
O's is the image.  Usage: python cand3.py KMAX -> cand3_ok.pkl [(k, plate, Ep, stub, (Y2,Z2))]"""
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
BEHIND = len(sys.argv) > 2 and sys.argv[2] == 'behind'
PXMAX = int(sys.argv[3]) if len(sys.argv) > 3 else 11
honey = [p for p in H0 if S[0][p] == 2]; H0s = set(H0); rbs = {p for p in H0 if S[0][p] == 6}
oc0 = occ(0, 0)
badE = set()
for t in range(6):
    for q in oc0[t]:
        if q[1] < 0 or q[2] < 0: continue
        qq = add(q, X, -DE[t]); badE.add(qq); badE.update(nb(qq))
def bfs(src):
    dist = {p: 0 for p in src}; prev = {}; dq = collections.deque(src)
    while dq:
        c = dq.popleft()
        if dist[c] >= KMAX: continue
        for n in nb(c):
            if n in dist or n in H0s or n in badE: continue
            dist[n] = dist[c] + 1; prev[n] = c; dq.append(n)
    return dist, prev
dist0, prev0 = bfs(honey)
def path(prev, c):
    out = []
    while c in prev: out.append(c); c = prev[c]
    return out
cands = []
BF = {}
# pusher cell at tick 0 (host frame): any cell next to a reachable cell, not in badE
for P0 in {n for c in dist0 for n in nb(c)}:
    if P0 in H0s or P0 in badE or P0 in dist0 and dist0[P0] == 0: continue
    if BEHIND and P0[0] > PXMAX: continue
    S0 = add(P0, X, 4)
    if S0 in H0s or S0 in badE: continue
    for d in U:
        # stub tree: attach a1 next to pusher, a2 next to sticky (not the pistons' fronts / plate side)
        best = None
        A1 = [n for n in nb(P0) if n != add(P0, X) and n != add(P0, d) and (n in dist0 or n in H0s and S[0][n] == 2)]
        A2 = [n for n in nb(S0) if n != add(S0, X, -1) and n != add(S0, d) and (n in dist0 or n in H0s and S[0][n] == 2)]
        for a2 in A2:
            st2 = path(prev0, a2) if a2 in dist0 else []
            for a1 in A1:
                if a1 in H0s or a1 in st2: k = len(st2); st = st2
                else:
                    key = tuple(st2)
                    if key not in BF: BF[key] = bfs(set(honey) | set(st2))
                    d1, p1 = BF[key]
                    if a1 not in d1: continue
                    st = st2 + path(p1, a1); k = len(st)
                if k <= KMAX and (best is None or k < best[0]): best = (k, st)
        if best: cands.append((best[0], P0, d, best[1]))
cands.sort()
print(len(cands), 'raw', '%.1fs' % (time.time() - t0))
cache = {}; ok = []; REJ = {}; EX = {}; NF = [0]
for k, P0, d, stub in cands:
    if time.time() - t0 > 4.5: print('time cap at', k); break
    P4 = add(P0, X, 4); r0 = add(add(P4, X, -2), d)
    Y2, Z2 = 2 * r0[1], 2 * r0[2]
    if not feasible(Y2, Z2): NF[0] += 1; continue
    R = lambda q: (q[0], Y2 - q[1], Z2 - q[2])
    plate = {add(r0, X, 3): 'G', add(r0, X, 4): 'G', add(r0, X, 5): 'G', add(add(r0, X, 3), d): 'G',
             add(add(r0, X, 3), d, -1): 'G', add(r0, X, 2): 'R', add(r0, X, 6): 'R'}
    Ep = [(add(add(r0, X, 2), d, -1), False), (add(add(r0, X, 6), d, -1), True)]
    if any(q[0] - 4 != P0[0] for q, st in Ep[:1]): raise SystemExit('frame')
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
        oshift = DE[(t + 3) % 6] + (4 if t >= 3 else 0) - 2
        for q in stub: cells[add(q, X, DE[t])] = 'Estub'; cells[R(add(q, X, oshift))] = 'Ostub'
        hE = {add(q, X, DE[t]): S[0].get(q, 2) for q in hostE}
        hO = {R(add(q, X, oshift)): S[0].get(q, 2) for q in hostE}
        for q, what in cells.items():
            if q in O[t] or (what[1:] != 'stub' and (q in hE or q in hO)): bad = ('overlap', t, what, q); break
            for n in nb(q):
                if n in O[t]: bad = ('touch', t, what, q, n); break
                if what[1:] != 'stub' and what != 'plate' and (hE.get(n) == 6 or hO.get(n) == 6): bad = ('hostRB', t, what, q); break
            if bad: break
        if bad: break
    if bad is None and BEHIND:
        for t in range(6):
            emin = min(q[0] for q in O[t])
            hm = min(min(q[0] for q in H0) + DE[t], min(q[0] for q in H0) + DE[(t + 3) % 6] + (4 if t >= 3 else 0) - 2)
            pmax = max(q[0] for q in plate) + DP[t] - DP[4]
            if pmax >= min(emin, hm): bad = ('notbehind', t, pmax, emin, hm); break
    if bad is None: ok.append((k, plate, Ep, stub, (Y2, Z2)))
    else: REJ[bad[0]] = REJ.get(bad[0], 0) + 1; EX.setdefault(bad[0], (k, stub, bad))
print(REJ, 'infeasible placement', NF[0]); [print(' ', v) for v in EX.values()]
print(len(ok), 'clean', '%.1fs' % (time.time() - t0))
for o in ok[:15]: print(o[0], o[3], o[4], o[2])
pickle.dump(ok, open('cand3_ok.pkl', 'wb'))
