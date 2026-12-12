"""Give a routed square-clamp plate (sq3 result) a glue tail so that it is the rearmost body at every slot.
python tail.py SQ3PKL I OUT.pkl"""
import sys, collections, pickle
sys.path.insert(0, '.')
from gen import S, Twin, add, nb, X
c = pickle.load(open(sys.argv[1], 'rb'))[int(sys.argv[2])]
T = Twin(c['host']); H0 = T.H0; fE, fO, DE, DO, DP = T.fE, T.fO, T.DE, T.DO, T.DP
Y2, Z2 = c['Y2'], c['Z2']; R = lambda q: (q[0], Y2 - q[1], Z2 - q[2])
O = T.occ(Y2, Z2, T=range(24, 300, 2))
Ep = c['Ep']; Op = [(add(R(q), X, DP[fO] - DP[fE]), st) for q, st in Ep]
hostE = H0 + c['stub']
forb = set(); emin = []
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
    allb = set(O[t]) | hE | hO | pist
    emin.append(min(q[0] for q in allb) - sh)       # in plate frame
    for q in allb:
        forb.add(add(q, X, -sh))
        for n in nb(q): forb.add(add(n, X, -sh))
lim = min(emin)
print('plate frame: engine min x over slots', emin, '-> need a cell with x <', lim, '; plate min', min(q[0] for q in c['plate']))
P = dict(c['plate'])
glue = [q for q, k in P.items() if k == 'G']
prev = {q: None for q in glue}; dq = collections.deque(glue); goal = None
while dq:
    q = dq.popleft()
    if q[0] < lim and q not in P: goal = q; break
    for n in nb(q):
        if n in prev or n in forb or n in P: continue
        if abs(n[1] - Y2 / 2) > 6 or abs(n[2] - Z2 / 2) > 6: continue
        prev[n] = q; dq.append(n)
tail = []
q = goal
while q is not None and q not in P: tail.append(q); q = prev[q]
print('tail', len(tail), tail)
for q in tail: P[q] = 'G'
c2 = dict(c); c2['plate'] = P; c2['n'] = len(P)
pickle.dump([c2], open(sys.argv[3], 'wb'))
