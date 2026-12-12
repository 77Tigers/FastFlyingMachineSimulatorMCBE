"""Split square clamp: pusher and sticky may hang on different E hosts of the same window (e.g. B11 and B44), each
host with its own stub budget; the pusher may also ride in front of a host cell (pushed from behind).  Keeps clamps
whose host loads (base + stub cells + pistons) stay <= LMAX.  Output in the sq2 format for sq3.py.
python sq4.py HOSTA KA BASEA HOSTB KB BASEB LMAX   -> sq4_HOSTA+HOSTB.pkl"""
import sys, itertools, collections, time, pickle
t0 = time.time()
sys.path.insert(0, '.')
from gen import S, Twin, add, nb, X, hostcells
HA, KA, LA, HB, KB, LB, LMAX = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4], int(sys.argv[5]), int(sys.argv[6]), int(sys.argv[7])
T = Twin(HA + '+' + HB); H0 = T.H0; fE, DE, DP = T.fE, T.DE, T.DP
H0s = set(H0)
U = [(0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)]
FAR = -1000
OE = {t: {q: c for q, c in v.items() if q[1] > FAR // 2} for t, v in T.occ(FAR, FAR).items()}
badE = set()
for t in range(6):
    for q in OE[t]:
        qq = add(q, X, -DE[t]); badE.add(qq); badE.update(nb(qq))
def bfs(glue, K):
    dist = {p: 0 for p in glue}; prev = {}; dq = collections.deque(glue)
    while dq:
        c = dq.popleft()
        if dist[c] >= K: continue
        for n in nb(c):
            if n in dist or n in H0s or n in badE: continue
            dist[n] = dist[c] + 1; prev[n] = c; dq.append(n)
    return dist, prev
def stubof(prev, c):
    out = []
    while c in prev: out.append(c); c = prev[c]
    return out
hosts = {}
for name, K, base in ((HA, KA, LA), (HB, KB, LB)):
    cells = hostcells(name); g = [p for p in cells if S[0][p] in (1, 2)]
    dist, prev = bfs(g, K); hosts[name] = (set(cells), dist, prev, base)
def attach(q0, sticky):
    """(host, stub) options for a piston at tick-0 host-frame position q0."""
    out = []
    for name, (cells, dist, prev, base) in hosts.items():
        for n in nb(q0):
            if n == add(q0, X, -1 if sticky else 1): continue          # the face side
            if n in dist: out.append((name, tuple(stubof(prev, n))))
        if not sticky:
            b = add(q0, X, -1)
            if b in cells or b in dist: out.append((name, tuple(stubof(prev, b)) if b in dist else ()))
    return out
def piston_ok(Ep, stub):
    for t in range(6):
        hE = {add(q, X, DE[t]): S[0][q] for q in H0}
        hE.update({add(q, X, DE[t]): 1 for q in stub})
        pist = []
        for q, st in Ep:
            pist.append(add(q, X, DE[t] - DE[fE]))
            if t == (fE + 1) % 6: pist.append(add(q, X, DE[t] - DE[fE] + (-1 if st else 1)))
        for q in pist:
            if q in OE[t] or q in hE: return 'overlap'
            if any(OE[t].get(n) in (1, 2, 6, 7) for n in nb(q)): return 'touch'
            if any(hE.get(n) == 6 for n in nb(q)): return 'hostRB'
    return None
# candidate RB positions r (fE world frame): both lateral pairs around r
cand_r = set()
for name, (cells, dist, prev, base) in hosts.items():
    for c in list(dist) + [p for p in cells]:
        for d1 in U:
            for d2 in U:
                cand_r.add(add(add(add(c, d1), d2), X, DE[fE]))
EC = []; REJ = collections.Counter(); seen = set()
for r in sorted(cand_r):
    for p, s in itertools.permutations(U, 2):
        if p == s: continue
        qp, qs = add(r, p), add(r, s)
        ap = attach(add(qp, X, -DE[fE]), False); as_ = attach(add(qs, X, -DE[fE]), True)
        for (hp, sp), (hs, ss) in itertools.product(ap, as_):
            stub = tuple(sorted(set(sp) | set(ss)))
            load = {}
            for name in hosts:
                st = set(); n = 0
                if hp == name: st |= set(sp); n += 1
                if hs == name: st |= set(ss); n += 1
                load[name] = hosts[name][3] + len(st) + n
            if max(load.values()) > LMAX: REJ['load'] += 1; continue
            key = (r, p, s, stub)
            if key in seen: continue
            seen.add(key)
            Ep = [(qp, False), (qs, True)]
            bad = piston_ok(Ep, stub)
            c1 = add(qp, X); c2 = add(qs, X, -3)
            if not bad:
                for t in range(6):
                    sh = DP[t] - DP[fE]; hE = {add(q, X, DE[t]) for q in H0 + list(stub)}
                    for m in (r, c1, c2):
                        q = add(m, X, sh)
                        if q in OE[t] or q in hE or any(n in OE[t] for n in nb(q)): bad = 'plate'; break
                    if bad: break
            if bad: REJ[bad] += 1; continue
            EC.append((None, p, s, r, Ep, c1, c2, list(stub), load, hp, hs))
EC.sort(key=lambda e: (max(e[8].values()), len(e[7])))
print(len(EC), 'split clamps', dict(REJ), '%.1fs' % (time.time() - t0))
for e in EC[:15]: print('  r', e[3], 'p', e[1], 's', e[2], 'stub', e[7], e[8], e[9], e[10])
pickle.dump([e[:8] for e in EC], open(f'sq4_{HA}+{HB}.pkl', 'wb'))
