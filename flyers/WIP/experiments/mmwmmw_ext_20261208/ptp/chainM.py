"""Mirror-symmetric tight chains: ring A0..A_{L-1} B0..B_{L-1} with B_k = mirror image of A_k (2-fold, a reflection
of the cross-section).  m(A0.K) within DC of A_{L-1}.S closes both links at once (m is an involution).
Mirrors: y (y -> c-y), z (z -> c-z), d (across y-z=c), a (across y+z=c).
python chainM.py L [N]  -> chainM{L}.json   (env DC, default 1)"""
import sys, json, time, os
exec(open('chain6.py').read().split("res = []")[0])
T0 = time.time(); L = int(sys.argv[1]); N = int(sys.argv[2]) if len(sys.argv) > 2 else 8
DC = int(os.environ.get('DC', 1)); TMAX = float(os.environ.get('TMAX', 4.5))
MIR = {'y': lambda c, k: (k - c[0], c[1]), 'z': lambda c, k: (c[0], k - c[1]),
       'd': lambda c, k: (c[1] + k, c[0] - k), 'a': lambda c, k: (k - c[1], k - c[0])}
res = []; st = {'chains': 0, 'cand': 0}
def close(A):
    for mn, m in MIR.items():
        for k in range(-30, 31):
            t = m(A[0][2], k); S = A[-1][3]
            if not 1 <= abs(t[0] - S[0]) + abs(t[1] - S[1]) <= DC: continue
            st['cand'] += 1
            ring = list(A) + [tuple(m(c, k) for c in x) for x in A]
            n = len(ring)
            if not all(ok_pair([ring[j] for j in range(n) if j != i], ring[i]) for i in range(n)): continue
            good = True
            for i in range(n):
                for j in range(i + 1, n):
                    if (i - j) % 2: continue
                    if min(abs(a[0] - b[0]) + abs(a[1] - b[1]) for a in ring[i][:3] for b in ring[j][:3]) < 3: good = False; break
                if not good: break
            if not good: continue
            ys = [c[0] for x in ring for c in x[:3]]; zs = [c[1] for x in ring for c in x[:3]]
            res.append(((max(ys) - min(ys) + 1) * (max(zs) - min(zs) + 1), A, [mn, k]))
def dfs(A):
    if time.time() - T0 > TMAX: return
    if len(A) == L: st['chains'] += 1; close(A); return
    for u in U:
        for a in pairs_at(add2(A[-1][3], u)):
            if ok_pair(A, a) and ad(a[2], A[-1][3]): dfs(A + [a])
for a0 in pairs_at((0, 1)): dfs([a0])
res.sort(key=lambda r: r[0])
print(len(res), st, '%.1fs' % (time.time() - T0))
for r in res[:N]: print(r)
json.dump([[r[0], r[1], r[2]] for r in res[:200]], open(f'chainM{L}.json', 'w'))
