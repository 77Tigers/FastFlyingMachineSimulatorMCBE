"""E+C lattice clusters: every body (K core column, lanes P = K+p, Q = K+q, pad column S = K+p+q) is carried by
a class c+1 body (C role, f+4/f+5) and a class c-1 body (E role, f+2/f+3) whose core columns touch its S, and its own
core touches the S of the bodies it carries.  So K's foreign neighbours are K-p, K-q (two S's), S's are S+p, S+q (two
K's), and no other cell may touch a K or an S.  Finite clusters by DFS on open demands.  python lat.py NMAX"""
import sys, itertools, time
T0 = time.time()
NMAX = int(sys.argv[1]) if len(sys.argv) > 1 else 12
U = [(1, 0), (-1, 0), (0, 1), (0, -1)]
def add(a, b): return (a[0] + b[0], a[1] + b[1])
def sub(a, b): return (a[0] - b[0], a[1] - b[1])
def nb(a): return [add(a, u) for u in U]
ORI = [(p, q) for p in U for q in U if p[0] * q[0] + p[1] * q[1] == 0 and p < q]   # unordered lane pair
def cells(K, p, q): return {K: 'K', add(K, p): 'L', add(K, q): 'L', add(add(K, p), q): 'S'}
def ok(bodies):
    occ = {}
    for i, (K, p, q, c) in enumerate(bodies):
        for x, t in cells(K, p, q).items():
            if x in occ: return False
            occ[x] = (i, t)
    for i, (K, p, q, c) in enumerate(bodies):
        S = add(add(K, p), q)
        for x, want, cls in ((sub(K, p), 'S', None), (sub(K, q), 'S', None), (add(S, p), 'K', None), (add(S, q), 'K', None)):
            pass
        # K: neighbours other than own lanes must be (if occupied) foreign S
        for y in nb(K):
            if y in (add(K, p), add(K, q)): continue
            if y in occ and (occ[y][1] != 'S' or occ[y][0] == i): return False
        for y in nb(S):
            if y in (add(K, p), add(K, q)): continue
            if y in occ and (occ[y][1] != 'K' or occ[y][0] == i): return False
        # classes: K's two foreign S's have classes c-1, c+1 (distinct), S's two foreign K's likewise
        ks = [occ[y] for y in nb(K) if y in occ and occ[y][0] != i and occ[y][1] == 'S']
        ss = [occ[y] for y in nb(S) if y in occ and occ[y][0] != i and occ[y][1] == 'K']
        for grp in (ks, ss):
            cl = [bodies[j][3] for j, _ in grp]
            if any((x - c) % 3 == 0 for x in cl) or len(set(cl)) < len(cl): return False
    return True
def demands(bodies):
    occ = {}
    for i, (K, p, q, c) in enumerate(bodies):
        for x, t in cells(K, p, q).items(): occ[x] = (i, t)
    for i, (K, p, q, c) in enumerate(bodies):
        S = add(add(K, p), q)
        for y in (sub(K, p), sub(K, q)):
            if y not in occ: return ('S', y, i)
        for y in (add(S, p), add(S, q)):
            if y not in occ: return ('K', y, i)
    return None
sols = []
def dfs(bodies):
    if time.time() - T0 > 4.5: return
    d = demands(bodies)
    if d is None: sols.append(list(bodies)); return
    if len(bodies) >= NMAX: return
    kind, y, i = d
    for p, q in ORI:
        for c in range(3):
            if kind == 'S': K = sub(sub(y, p), q)
            else: K = y
            nbn = bodies + [(K, p, q, c)]
            if ok(nbn): dfs(nbn)
dfs([((0, 0), (1, 0), (0, 1), 0)])
print(len(sols), 'closed clusters', '%.1fs' % (time.time() - T0))
seen = set()
for s in sols[:20]:
    print(len(s), s)
