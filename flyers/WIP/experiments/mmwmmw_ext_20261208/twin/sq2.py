"""sq.py with a free twin axis: E square clamp (h, p, s) checked against E alone first; then for each feasible
(Y2, Z2) the O clamp is its image and the plate = {r, c1, c2} + images + routed glue.  python sq2.py HOST PMAX"""
import sys, itertools, collections, time, pickle
t0 = time.time()
sys.path.insert(0, '.')
from gen import S, Twin, add, nb, X
host = sys.argv[1]; PMAX = int(sys.argv[2]) if len(sys.argv) > 2 else 16
T = Twin(host); H0 = T.H0; fE, fO, DE, DO, DP = T.fE, T.fO, T.DE, T.DO, T.DP
U = [(0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)]
glue = [p for p in H0 if S[0][p] in (1, 2)]
FAR = -1000
OE = T.occ(FAR, FAR)
OE = {t: {q: c for q, c in v.items() if q[1] > FAR // 2} for t, v in OE.items()}
def pistcells(Ep, Op):
    out = []
    for t in range(6):
        pist = {}
        for q, st in Ep:
            pist[add(q, X, DE[t] - DE[fE])] = 'E'
            if t == (fE + 1) % 6: pist[add(q, X, DE[t] - DE[fE] + (-1 if st else 1))] = 'Ea'
        for q, st in Op:
            pist[add(q, X, DO[t] - DO[fO])] = 'O'
            if t == (fO + 1) % 6: pist[add(q, X, DO[t] - DO[fO] + (-1 if st else 1))] = 'Oa'
        out.append(pist)
    return out
# 1. E clamps valid against E alone
KS = int(sys.argv[3]) if len(sys.argv) > 3 else 0
H0s = set(H0)
badE = set()
for t in range(6):
    for q in OE[t]:
        qq = add(q, X, -DE[t]); badE.add(qq); badE.update(nb(qq))
dist = {p: 0 for p in glue}; prev = {}; dq = collections.deque(glue)
while dq:
    c = dq.popleft()
    if dist[c] >= KS: continue
    for n in nb(c):
        if n in dist or n in H0s or n in badE: continue
        dist[n] = dist[c] + 1; prev[n] = c; dq.append(n)
def stubof(c):
    out = []
    while c in prev: out.append(c); c = prev[c]
    return out
EC = []; REJ = collections.Counter()
for h0 in dist:
    stub = stubof(h0)
    h = add(h0, X, DE[fE])
    for p, s in itertools.permutations(U, 2):
        if p[1] * s[1] + p[2] * s[2] != 0: continue
        r = add(add(h, p, -1), s, -1)
        Ep = [(add(r, p), False), (add(r, s), True)]
        bad = None
        for t, pist in enumerate(pistcells(Ep, [])):
            hE = {add(q, X, DE[t]): S[0][q] for q in H0}
            hE.update({add(q, X, DE[t]): T.mat for q in stub})
            for q in pist:
                if q in OE[t] or q in hE: bad = 'overlap'; break
                if any(OE[t].get(n) in (1, 2, 6, 7) for n in nb(q)): bad = "touch"; break
                if any(hE.get(n) == 6 for n in nb(q)): bad = 'hostRB'; break
            if bad: break
        c1 = add(add(r, p), X); c2 = add(add(r, s), X, -3)
        if not bad:
            for t in range(6):
                sh = DP[t] - DP[fE]; hE = {add(q, X, DE[t]) for q in H0 + stub}
                for m in (r, c1, c2):
                    q = add(m, X, sh)
                    if q in OE[t] or q in hE or any(n in OE[t] for n in nb(q)): bad = 'plate'; break
                if bad: break
        if bad: REJ[bad] += 1; continue
        EC.append((h0, p, s, r, Ep, c1, c2, stub))
print(len(EC), 'E clamps', dict(REJ), '%.1fs' % (time.time() - t0))
for e in EC: print('  ', e[0], e[1], e[2], 'r', e[3], 'stub', e[7])
pickle.dump(EC, open(f'sq2E_{host}.pkl', 'wb'))
