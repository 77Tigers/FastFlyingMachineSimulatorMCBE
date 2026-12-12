"""Longer chain segments: FOLD-fold ring (2: rot180, 4: rot90) of segments of L bodies (L a multiple of 3).
With FOLD 2 and L 6 the ring is a 12-ring whose rot180 keeps material (period 2) AND class (period 3).
Closure solved directly: the image of A0's core must touch A_{L-1}'s free column S (DC 1) or lie within DC.
python chainL.py FOLD L [N]  -> chainF{FOLD}L{L}.json   (env RELAX=1: lanes of different bodies may touch)"""
import sys, json, time, os
_src = open('chain6.py').read().split("res = []")[0]
if os.environ.get('RELAX'): _src = _src.replace("if L == L2 or ad(L, L2): return False", "if L == L2: return False")   # lanes may touch
exec(_src)
T0 = time.time(); fold = int(sys.argv[1]); L = int(sys.argv[2]); N = int(sys.argv[3]) if len(sys.argv) > 3 else 8
DC = int(os.environ.get('DC', 1)); TMAX = float(os.environ.get('TMAX', 4.5))
def img(c, cen):
    if fold == 2: return (cen[0] - c[0], cen[1] - c[1])
    cy2, cz2 = cen; Y, Z = 2 * c[0] - cy2, 2 * c[1] - cz2; Y, Z = -Z, Y
    return ((Y + cy2) // 2, (Z + cz2) // 2)
def centres(K0, S):
    out = set()
    for dy in range(-DC, DC + 1):
        for dz in range(-DC, DC + 1):
            if not 1 <= abs(dy) + abs(dz) <= DC: continue
            n = (S[0] + dy, S[1] + dz); y, z = K0
            if fold == 2: out.add((n[0] + y, n[1] + z))
            else: out.add((n[0] + z - n[1] + y, n[0] + z + n[1] - y))
    return out
res = []; st = {'chains': 0, 'cand': 0}
def close(A):
    for cen in centres(A[0][2], A[-1][3]):
        st['cand'] += 1
        ring = list(A)
        for s in range(1, fold): ring += [tuple(img(c, cen) for c in x) for x in ring[-L:]]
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
        res.append(((max(ys) - min(ys) + 1) * (max(zs) - min(zs) + 1), A, cen))
def dfs(A):
    if time.time() - T0 > TMAX: return
    if len(A) == L: st['chains'] += 1; close(A); return
    for u in U:
        K = add2(A[-1][3], u)
        for a in pairs_at(K):
            if ok_pair(A, a): dfs(A + [a])
for a0 in pairs_at((0, 1)): dfs([a0])
res.sort(key=lambda r: r[0])
print(len(res), st, '%.1fs' % (time.time() - T0), 'TIMEOUT' if time.time() - T0 > TMAX else '')
for r in res[:N]: print(r)
json.dump([[r[0], r[1], r[2]] for r in res[:200]], open(f'chainF{fold}L{L}{"r" if os.environ.get("RELAX") else ""}.json', 'w'))
