"""Power plate D (record-frame word mwmmwm) carrying A's and B's RB roles: smallest glue tree holding the four power
cells (each power cell needs a D glue neighbour; glue face-connected).  python dcap2.py MAT [MARGIN]
Tries every option combination; allowed glue cells = route candidates (clean alone)."""
import sys, time, itertools, collections
from pt1 import *
from spacetime_route import candidates
T0 = time.time()
OPT = {'S11': [((6, 2, 2), ('O', 4)), ((6, 3, 3), ('O', 3))], 'S8': [((6, 1, 5), ('O', 5)), ((6, 0, 4), ('O', 2))],
       'S40': [((7, 3, 4), ('R',)), ((8, 4, 4), ('R',)), ((7, 4, 3), ('R',))], 'S60': [((7, 6, 5), ('R',)), ((8, 5, 5), ('R',)), ((7, 5, 6), ('R',))]}
mat = sys.argv[1]; m = int(sys.argv[2]) if len(sys.argv) > 2 else 2
WD = tuple(1 if ch == 'm' else 0 for ch in 'mwmmwm')
res = []
for combo in itertools.product(*[range(len(OPT[k])) for k in ('S11', 'S8', 'S40', 'S60')]):
    d, _ = base(['A:R', 'B:R'])
    Dd = d.body('D', WD, mat)
    pcs = []
    for k, i in zip(('S11', 'S8', 'S40', 'S60'), combo):
        p, kind = OPT[k][i]; Dd.cells[p] = kind; pcs.append(p)
    e = d.check()
    if e: continue
    bx = tuple((min(c[i] for c in pcs) - m, max(c[i] for c in pcs) + m) for i in range(3))
    allowed = {c for (b, c) in candidates(d, 'D', bx)}
    # Steiner heuristic: grow from each attachment of the first power cell
    att = [[q for q in nb(p) if q in allowed] for p in pcs]
    if any(not a for a in att): continue
    best = None
    for start in att[0]:
        tree = {start}; okc = True
        for a in sorted(att[1:], key=lambda a: min(sum(abs(x - y) for x, y in zip(q, start)) for q in a)):
            if tree & set(a): continue
            prev = {q: None for q in tree}; dq = collections.deque(tree); hit = None
            while dq:
                c = dq.popleft()
                if c in a: hit = c; break
                for q in nb(c):
                    if q in prev or q not in allowed or q in pcs: continue
                    prev[q] = c; dq.append(q)
            if hit is None: okc = False; break
            c = hit
            while c not in tree: tree.add(c); c = prev[c]
        if okc and (best is None or len(tree) < len(best)): best = tree
    if best is None: continue
    for c in best: Dd.cells[c] = ('G',)
    e = d.check()
    res.append((len(best) + 4, len(e), combo, sorted(best), [x for x in e][:3]))
    if time.time() - T0 > 4.5: print('time cap'); break
res.sort()
for r in res[:8]: print(r)
print(len(res), '%.1fs' % (time.time() - T0))
