"""Phase 2 of sq2: for each E square clamp (sq2E_HOST.pkl) try twin placements (Y2, Z2) near the clamp, route the
plate {r, c1, c2} + images through cells free at every slot (routed glue may not touch any foreign block or piston).
python sq3.py HOST PMAX [I0 I1]  -> sq3_HOST.pkl"""
import sys, collections, time, pickle
t0 = time.time()
sys.path.insert(0, '.')
from gen import S, Twin, add, nb, X
host = sys.argv[1]; PMAX = int(sys.argv[2])
EC = pickle.load(open(sys.argv[5] if len(sys.argv) > 5 else f'sq2E_{host}.pkl', 'rb'))
i0, i1 = (int(sys.argv[3]), int(sys.argv[4])) if len(sys.argv) > 4 else (0, len(EC))
T = Twin(host); H0 = T.H0; fE, fO, DE, DO, DP = T.fE, T.fO, T.DE, T.DO, T.DP
def route(terms, forb, near, r):
    tree = {terms[0]}
    for tgt in sorted(terms[1:], key=lambda q: sum(abs(a - b) for a, b in zip(q, terms[0]))):
        if tgt in tree: continue
        prev = {q: None for q in tree}; dq = collections.deque(tree); found = False
        while dq:
            c = dq.popleft()
            if c == tgt: found = True; break
            for n in nb(c):
                if n in prev or (n in forb and n != tgt) or n in r: continue
                if not near(n): continue
                prev[n] = c; dq.append(n)
        if not found: return None
        c = tgt
        while c not in tree: tree.add(c); c = prev[c]
    return tree
res = []; REJ = collections.Counter(); tried = 0; MINB = [(99,)]
for ei in range(i0, min(i1, len(EC))):
    e = EC[ei]
    if isinstance(e, dict): Ep, c1, c2, rbs, stub = e['Ep'], e['c1'], e['c2'], e['rbs'], e['stub']
    else: h0, p, s, r, Ep, c1, c2, stub = e; rbs = [r]
    r = rbs[0]
    cands = sorted({(Y2, Z2) for Y2 in range(2 * r[1] - 9, 2 * r[1] + 10) for Z2 in range(2 * r[2] - 9, 2 * r[2] + 10)},
                   key=lambda yz: abs(yz[0] - 2 * r[1]) + abs(yz[1] - 2 * r[2]))
    for Y2, Z2 in cands:
        if time.time() - t0 > 4.3: break
        R = lambda q: (q[0], Y2 - q[1], Z2 - q[2])
        if abs(R(r)[1] - r[1]) + abs(R(r)[2] - r[2]) > PMAX - 4: continue
        allrb = set(rbs) | {R(q) for q in rbs}
        if not T.feasible(Y2, Z2, T=range(24, 96, 2)): REJ['placement'] += 1; continue
        tried += 1
        O = T.occ(Y2, Z2, T=range(24, 168, 2))
        Op = [(add(R(q), X, DP[fO] - DP[fE]), st) for q, st in Ep]
        forb = set(); hard = set(); bad = None
        hostE = H0 + stub
        for t in range(6):
            sh = DP[t] - DP[fE]
            hE = {add(q, X, DE[t]) for q in hostE}; hO = {T.ohost(q, t, Y2, Z2) for q in hostE}
            pist = set()
            for q, st in Ep:
                pist.add(add(q, X, DE[t] - DE[fE]))
                if t == (fE + 1) % 6: pist.add(add(q, X, DE[t] - DE[fE] + (-1 if st else 1)))
            for q, st in Op:
                pist.add(add(q, X, DO[t] - DO[fO]))
                if t == (fO + 1) % 6: pist.add(add(q, X, DO[t] - DO[fO] + (-1 if st else 1)))
            for q in pist:
                if q in O[t] or q in hO: bad = 'pist'; break
                if any(O[t].get(n) in (1, 2, 6, 7) for n in nb(q)): bad = 'pist'; break
            if bad: break
            for q in set(O[t]) | hE | hO | pist:
                hard.add(add(q, X, -sh))
                for n in nb(q): forb.add(add(n, X, -sh))
        if bad: REJ[bad] += 1; continue
        must = [c1, c2, R(c1), R(c2)] + sorted(allrb)
        if any(m in hard for m in must): REJ['must-hard'] += 1; continue
        mustset = set(must)
        # must cells may touch pistons/hosts (contacts, RBs) but not engine blocks
        okm = True
        for t in range(6):
            sh = DP[t] - DP[fE]
            for m in must:
                q = add(m, X, sh)
                if any(n in O[t] for n in nb(q)): okm = False; break
            if not okm: break
        if not okm: REJ['must-touch'] += 1; continue
        lo = [min(q[i] for q in must) - 3 for i in range(3)]; hi = [max(q[i] for q in must) + 3 for i in range(3)]
        near = lambda n: all(lo[i] <= n[i] <= hi[i] for i in range(3))
        # RBs need a glue neighbour: add a free neighbour of each RB as a terminal
        rbn = []
        for rr in sorted(allrb):
            if any(n in (c1, c2, R(c1), R(c2)) for n in nb(rr)): continue
            opts = [n for n in nb(rr) if n not in forb and n not in mustset]
            if not opts: break
            rbn.append(opts)
        else:
            rbn = rbn
        if any(not o for o in rbn): REJ['rb-iso'] += 1; continue
        best = None
        import itertools as _it
        for combo in _it.islice(_it.product(*[o[:2] for o in rbn]), 16):
            tree = route([c1, c2, R(c1), R(c2)] + list(combo), forb - mustset, near, tuple(allrb))
            if tree and (best is None or len(tree) < len(best)): best = tree
        if not best: REJ['route'] += 1; continue
        n = len(best) + len(allrb)
        if n > PMAX: REJ['big'] += 1; MINB[0] = min(MINB[0], (n, ei, Y2, Z2)); continue
        res.append(dict(host=host, ei=ei, stub=stub, Y2=Y2, Z2=Z2, r=r, Ep=Ep, n=n,
                        plate={**{q: 'G' for q in best}, **{q: 'R' for q in allrb}}))
res.sort(key=lambda c: (c['n'], len(c['stub'])))
print(host, 'tried', tried, dict(REJ), 'min big', MINB[0], len(res), 'plates', '%.1fs' % (time.time() - t0))
for c in res[:10]: print(c['n'], 'E', c['ei'], c['stub'], (c['Y2'], c['Z2']), 'plate x', min(q[0] for q in c['plate']), max(q[0] for q in c['plate']))
pickle.dump(res, open(f'{sys.argv[6] if len(sys.argv) > 6 else "sq3"}_{host}_{i0}.pkl', 'wb'))
