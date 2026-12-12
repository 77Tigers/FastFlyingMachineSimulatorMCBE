"""Hybrid-cover ring layouts: every body o has K_o next to S_{o-1} (tight: successor pads for the pushers) AND its
other free K side on S_Y of a body Y of class o+1 (predecessor-style pads for Y's stickies).  2D column blocks
(K, S diagonal, lanes K+(dy,0), K+(0,dz)); blocks may not overlap.  python hring.py N [TMAX]"""
import sys, time, itertools, json
N = int(sys.argv[1]); TMAX = float(sys.argv[2]) if len(sys.argv) > 2 else 4.5; T0 = time.time()
ORI = [(1, 1), (1, -1), (-1, 1), (-1, -1)]
def block(K, o):
    dy, dz = o; return dict(K=K, S=(K[0] + dy, K[1] + dz), L=[(K[0] + dy, K[1]), (K[0], K[1] + dz)])
def cells(b): return [b['K'], b['S']] + b['L']
def nbr(p): return [(p[0] + 1, p[1]), (p[0] - 1, p[1]), (p[0], p[1] + 1), (p[0], p[1] - 1)]
def free(b, p): return [q for q in nbr(p) if q not in cells(b)]
found = []
def dfs(A, occ):
    if time.time() - T0 > TMAX: return
    k = len(A)
    if k == N:
        if A[0]['K'] not in free(A[-1], A[-1]['S']): return
        Spos = {A[i]['S']: i for i in range(N)}
        ok = True
        for o in range(N):
            fk = free(A[o], A[o]['K'])
            if A[(o - 1) % N]['S'] not in fk: ok = False; break
            other = [q for q in fk if q != A[(o - 1) % N]['S']][0]
            y = Spos.get(other)
            if y is None or y % 3 != (o + 1) % 3: ok = False; break
        if ok: found.append([dict(K=a['K'], S=a['S'], L=a['L']) for a in A])
        return
    prev = A[-1]
    for K in free(prev, prev['S']):
        if K in occ: continue
        for o in ORI:
            b = block(K, o)
            if any(c in occ for c in cells(b)): continue
            if prev['S'] not in free(b, K): continue
            B = A + [b]; occ2 = occ | set(cells(b)); Spos = {B[i]['S']: i for i in range(len(B))}; bad = False
            for j in range(1, len(B)):
                other = [q for q in free(B[j], B[j]['K']) if q != B[j - 1]['S']][0]
                if other in occ2 and (other not in Spos or Spos[other] % 3 != (j + 1) % 3): bad = True; break
            if not bad: dfs(B, occ2)
b0 = block((0, 0), (1, 1)); dfs([b0], set(cells(b0)))
print('N', N, 'found', len(found), '%.1fs' % (time.time() - T0), 'TIMEOUT' if time.time() - T0 > TMAX else '')
for f in found[:3]: print([(a['K'], a['S']) for a in f])
json.dump(found, open(f'hring_{N}.json', 'w'))
