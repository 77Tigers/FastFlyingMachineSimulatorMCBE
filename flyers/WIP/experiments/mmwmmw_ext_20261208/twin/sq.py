"""Square clamp with no stub on a twin host: host glue h (at fire slot fE), pusher h-p, sticky h-s, plate RB r=h-p-s,
contacts c1=r+p+x (pushed), c2=r+s-3x (pulled); O = rot180 about the line through r (fires fE+3).  Plate glue is
then routed (BFS Steiner) through cells that no engine block / host / piston ever occupies or touches at the plate's
offsets.  python sq.py HOST [KMAX_PLATE]"""
import sys, itertools, collections, time, pickle
t0 = time.time()
sys.path.insert(0, '.')
from gen import S, Twin, add, nb, X, HOSTS
host = sys.argv[1]; PMAX = int(sys.argv[2]) if len(sys.argv) > 2 else 16
T = Twin(host); H0 = T.H0; fE, fO, DE, DO, DP = T.fE, T.fO, T.DE, T.DO, T.DP
U = [(0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)]
glue = [p for p in H0 if S[0][p] in (1, 2)]
res = []; REJ = collections.Counter()
for h0 in glue:
    h = add(h0, X, DE[fE])
    for p, s in itertools.permutations(U, 2):
        if p[1] * s[1] + p[2] * s[2] != 0: continue
        r = add(add(h, p, -1), s, -1); Y2, Z2 = 2 * r[1], 2 * r[2]
        if not T.feasible(Y2, Z2): REJ['placement'] += 1; continue
        R = lambda q: (q[0], Y2 - q[1], Z2 - q[2])
        O = T.occ(Y2, Z2)
        Ep = [(add(r, p), False), (add(r, s), True)]
        Op = [(add(R(q), X, DP[fO] - DP[fE]), st) for q, st in Ep]
        c1 = add(add(r, p), X); c2 = add(add(r, s), X, -3)
        must = {r: 'R', c1: 'G', c2: 'G', R(c1): 'G', R(c2): 'G'}
        # forbidden cells for any plate cell (plate frame = fE frame), per slot
        forb = set(); bad = None
        for t in range(6):
            sh = DP[t] - DP[fE]
            occ_t = set(O[t])
            hE = {add(q, X, DE[t]) for q in H0}; hO = {T.ohost(q, t, Y2, Z2) for q in H0}
            pist = {}
            for q, st in Ep:
                pist[add(q, X, DE[t] - DE[fE])] = 1
                if t in (fE, (fE + 1) % 6): pist[add(q, X, DE[t] - DE[fE] + (-1 if st else 1))] = 2
            for q, st in Op:
                pist[add(q, X, DO[t] - DO[fO])] = 1
                if t in (fO, (fO + 1) % 6): pist[add(q, X, DO[t] - DO[fO] + (-1 if st else 1))] = 2
            # pistons must not touch engine blocks or host RBs
            for q in pist:
                if q in occ_t or q in hE or q in hO: bad = ('pist-overlap', t); break
                if any(n in occ_t for n in nb(q)): bad = ('pist-touch', t); break
                if any(n in hE and S[0].get(add(n, X, -DE[t])) == 6 for n in nb(q)): bad = ('pist-hostRB', t); break
            if bad: break
            for q in occ_t | hE | hO | set(pist):
                forb.add(add(q, X, -sh))
                if q in occ_t or q in hE or q in hO:   # plate glue must not touch foreign blocks (allow touching pistons: contacts do)
                    for n in nb(q): forb.add(add(n, X, -sh))
        if bad: REJ[bad[0]] += 1; continue
        if any(m in forb for m in must): REJ['must-forb'] += 1; continue
        # BFS Steiner: grow from r's glue neighbours; RB r needs one glue neighbour
        terms = [c1, c2, R(c1), R(c2)]
        tree = {c1}; ok = True
        for tgt in sorted(terms[1:], key=lambda q: abs(q[0] - c1[0]) + abs(q[1] - c1[1]) + abs(q[2] - c1[2])):
            if tgt in tree: continue
            prev = {q: None for q in tree}; dq = collections.deque(tree); found = False
            while dq:
                c = dq.popleft()
                if c == tgt: found = True; break
                for n in nb(c):
                    if n in prev or n in forb or n == r: continue
                    if abs(n[0] - r[0]) > 8 or abs(n[1] - r[1]) > 6 or abs(n[2] - r[2]) > 6: continue
                    prev[n] = c; dq.append(n)
            if not found: ok = False; break
            c = tgt
            while c not in tree: tree.add(c); c = prev[c]
        if not ok: REJ['route'] += 1; continue
        if not any(n in tree for n in nb(r)): REJ['rb-free'] += 1; continue
        if len(tree) + 1 > PMAX: REJ['big'] += 1; continue
        res.append(dict(host=host, h0=h0, p=p, s=s, r=r, Y2=Y2, Z2=Z2, plate={**{q: 'G' for q in tree}, r: 'R'},
                        Ep=Ep, n=len(tree) + 1))
res.sort(key=lambda c: c['n'])
print(host, dict(REJ), len(res), 'routed', '%.1fs' % (time.time() - t0))
for c in res[:10]: print(c['n'], c['h0'], c['p'], c['s'], (c['Y2'], c['Z2']), 'plate x', min(q[0] for q in c['plate']), max(q[0] for q in c['plate']))
pickle.dump(res, open(f'sq_{host}.pkl', 'wb'))
