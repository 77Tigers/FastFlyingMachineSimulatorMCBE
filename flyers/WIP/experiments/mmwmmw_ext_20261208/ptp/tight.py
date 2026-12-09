"""Can a tight push-then-pull chain close at all (no symmetry)?  DFS over chains A0..A_{n-1} (successor's core on the
predecessor's free column, chain6 rules), closing when A0's core touches A_{n-1}'s free column; same-material bodies
(equal index parity) >= 3 apart.  Prunes chains whose end is farther from A0's core than the remaining steps allow.
python tight.py N"""
import sys, time
exec(open('chain6.py').read().split("res = []")[0])
T0 = time.time(); n = int(sys.argv[1]); found = []; st = {'nodes': 0}
def dist(a, b): return abs(a[0] - b[0]) + abs(a[1] - b[1])
def dfs(A):
    st['nodes'] += 1
    if time.time() - T0 > 4.5: return
    k = len(A)
    if k == n:
        if ad(A[0][2], A[-1][3]) and all(ok_pair([A[j] for j in range(n) if j != i], A[i]) for i in range(n)):
            if all(min(dist(a, b) for a in A[i][:3] for b in A[j][:3]) >= 3 for i in range(n) for j in range(i + 1, n) if (i - j) % 2 == 0 and n % 2 == 0):
                found.append(A)
        return
    if dist(A[-1][3], A[0][2]) > 3 * (n - k) + 1: return
    for u in U:
        for a in pairs_at(add2(A[-1][3], u)):
            if ok_pair(A, a) and ad(a[2], A[-1][3]): dfs(A + [a])
for a0 in pairs_at((0, 1))[:1]: dfs([a0])
print('n', n, 'closed tight chains', len(found), st, '%.1fs' % (time.time() - T0), 'TIMEOUT' if time.time() - T0 > 4.5 else '')
if found: print(found[0])
