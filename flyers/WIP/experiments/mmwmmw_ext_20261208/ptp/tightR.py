"""Tight push-then-pull rings when lanes of different bodies may touch (chain6 rules minus lane-lane adjacency):
DFS over tight chains (successor's core on the predecessor's free column) that close tightly at length N.
Same-material bodies (equal index parity) keep lanes / cores >= SEP apart.  python tightR.py N [MAXOUT]
-> tightR_{N}.json (ring lists of (P, Q, K, S))"""
import sys, time, json, os
src = open('chain6.py').read().split("res = []")[0].replace("if L == L2 or ad(L, L2): return False", "if L == L2: return False")
exec(src)
T0 = time.time(); n = int(sys.argv[1]); MAXOUT = int(sys.argv[2]) if len(sys.argv) > 2 else 500
SEP = int(os.environ.get('SEP', 3)); TMAX = float(os.environ.get('TMAX', 4.5))
def dist(a, b): return abs(a[0] - b[0]) + abs(a[1] - b[1])
found = []; seen = set()
def canon(A):
    return min(tuple(sorted((tuple(x) for x in A))) for _ in [0])
def dfs(A):
    if time.time() - T0 > TMAX or len(found) >= MAXOUT: return
    k = len(A)
    if k == n:
        if ad(A[0][2], A[-1][3]) and all(ok_pair([A[j] for j in range(n) if j != i], A[i]) for i in range(n)):
            if all(min(dist(a, b) for a in A[i][:3] for b in A[j][:3]) >= SEP for i in range(n) for j in range(i + 1, n) if (i - j) % 2 == 0):
                key = frozenset(A)
                if key not in seen: seen.add(key); found.append(A)
        return
    if dist(A[-1][3], A[0][2]) > 3 * (n - k) + 1: return
    for u in U:
        for a in pairs_at(add2(A[-1][3], u)):
            if ok_pair(A, a) and ad(a[2], A[-1][3]): dfs(A + [a])
for a0 in pairs_at((0, 1)): dfs([a0])
print('n', n, 'rings', len(found), '%.1fs' % (time.time() - T0), 'TIMEOUT' if time.time() - T0 > TMAX else '')
if found:
    def spread(A):
        ys = [c[0] for x in A for c in x[:3]]; zs = [c[1] for x in A for c in x[:3]]
        return (max(ys) - min(ys) + 1) * (max(zs) - min(zs) + 1)
    found.sort(key=spread); print(spread(found[0]), found[0])
json.dump(found, open(f'tightR_{n}.json', 'w'))
