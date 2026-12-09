"""Split-lane carry rings for push-then-pull mmwmmw bodies.  Body = (P, Q, K): diagonal lane pair P = K+u, Q = K+v
around core column K.  Pads sit next to K (K-u, K-v) and reach N2(K) = {K-2u, K-u-v, K-2v}.
Link i -> i+1: Q_{i+1} in N2(K_i) (body i carries i+1's Q run at its r+1 / r+4) and P_i in N2(K_{i+1}) (body i+1
carries i's P run).  Then every body carries its own run + one neighbour run per move: 4 riders every slot.
Rings: FOLD 4 (rot90, segment L), FOLD 2 (rot180, segment L), FOLD m (mirror, segment L).
python ringA.py FOLD L [N]   (env REACH 2/3: pad reach from K; SEP same-material spacing;
PAIRS d / s / ds: diagonal and / or straight lane pairs)  -> ringA_{FOLD}_{L}.json"""
import sys, json, time, os, itertools
T0 = time.time(); fold = sys.argv[1]; L = int(sys.argv[2]); N = int(sys.argv[3]) if len(sys.argv) > 3 else 6
TMAX = float(os.environ.get('TMAX', 4.5)); SEP = int(os.environ.get('SEP', 3))
U = [(1, 0), (-1, 0), (0, 1), (0, -1)]
def add(a, b): return (a[0] + b[0], a[1] + b[1])
def sub(a, b): return (a[0] - b[0], a[1] - b[1])
def dist(a, b): return abs(a[0] - b[0]) + abs(a[1] - b[1])
PAIRS = os.environ.get('PAIRS', 'd')   # d: diagonal lane pairs (u _|_ v), s: straight (v = -u), ds: both
ORI = [(u, v) for u in U for v in U if ('d' in PAIRS and u[0] * v[0] + u[1] * v[1] == 0) or ('s' in PAIRS and (u[0] + v[0], u[1] + v[1]) == (0, 0))]
def body(K, u, v): return (add(K, u), add(K, v), K, u, v)
REACH = int(os.environ.get('REACH', 2))
def N2(b):
    """cells a pad of b can serve: within REACH of K, not adjacent to K or to b's own lanes (REACH 2: K-2u, K-u-v, K-2v)"""
    P, Q, K, u, v = b; out = set()
    for dy in range(-REACH, REACH + 1):
        for dz in range(-REACH, REACH + 1):
            c = (K[0] + dy, K[1] + dz)
            if 2 <= dist(c, K) <= REACH and dist(c, P) >= 2 and dist(c, Q) >= 2: out.add(c)
    return out
def link(a, b): return b[1] in N2(a) and a[0] in N2(b)
def ok(bs, new, par):
    P, Q, K = new[:3]
    for j, b in enumerate(bs):
        P2, Q2, K2 = b[:3]
        for l in (P, Q):
            for l2 in (P2, Q2):
                if dist(l, l2) <= 1: return False
            if dist(l, K2) <= 1: return False
        if K == K2 or dist(K, P2) <= 1 or dist(K, Q2) <= 1: return False
        if (par - j) % 2 == 0 and min(dist(a, c) for a in (P, Q, K) for c in (P2, Q2, K2)) < SEP: return False
    return True
def succs(a):
    K = a[2]
    for dy in range(-5, 6):
        for dz in range(-5, 6):
            K2 = (K[0] + dy, K[1] + dz)
            for u, v in ORI:
                b = body(K2, u, v)
                if link(a, b): yield b
def img(c, cen):
    if fold == '2': return (cen[0] - c[0], cen[1] - c[1])
    if fold == '4':
        cy2, cz2 = cen; Y, Z = 2 * c[0] - cy2, 2 * c[1] - cz2; Y, Z = -Z, Y
        return ((Y + cy2) // 2, (Z + cz2) // 2)
    mn, k = cen
    return {'y': (k - c[0], c[1]), 'z': (c[0], k - c[1]), 'd': (c[1] + k, c[0] - k), 'a': (k - c[1], k - c[0])}[mn]
def imb(b, cen):
    P, Q, K = (img(c, cen) for c in b[:3])
    return (P, Q, K, sub(P, K), sub(Q, K))
def cens():
    if fold == '2': return [(a, b) for a in range(-20, 21) for b in range(-20, 21)]
    if fold == '4': return [(a, b) for a in range(-30, 31) for b in range(-30, 31) if (a - b) % 2 == 0]
    return [(m, k) for m in 'yzda' for k in range(-30, 31)]
res = []; st = {'chains': 0, 'closed': 0}
CEN = cens()
def close(A):
    nf = {'2': 2, '4': 4, 'm': 2}[fold]
    for cen in CEN:
        B0 = imb(A[0], cen)
        if not link(A[-1], B0): continue
        ring = list(A)
        for s in range(1, nf): ring += [imb(b, cen) for b in ring[-L:]]
        if not link(ring[-1], ring[0]): continue
        n = len(ring)
        if all(ok([ring[j] for j in range(n) if j != i] if False else [], ring[i], i) for i in range(n)) and \
           all(ok([ring[j]], ring[i], i - j + j) for i in range(n) for j in range(n) if i != j and ok_par(i, j, ring)):
            st['closed'] += 1
            ys = [c[0] for x in ring for c in x[:3]]; zs = [c[1] for x in ring for c in x[:3]]
            res.append(((max(ys) - min(ys) + 1) * (max(zs) - min(zs) + 1), [b[:3] for b in A], cen))
def ok_par(i, j, ring):
    # pairwise check with parity i-j
    return not okp(ring[i], ring[j], (i - j) % 2 == 0)
def okp(a, b, same):
    P, Q, K = a[:3]; P2, Q2, K2 = b[:3]
    for l in (P, Q):
        for l2 in (P2, Q2):
            if dist(l, l2) <= 1: return False
        if dist(l, K2) <= 1: return False
    if K == K2 or dist(K, P2) <= 1 or dist(K, Q2) <= 1: return False
    if same and min(dist(x, y) for x in (P, Q, K) for y in (P2, Q2, K2)) < SEP: return False
    return True
def ringok(ring):
    n = len(ring)
    return all(okp(ring[i], ring[j], (i - j) % 2 == 0) for i in range(n) for j in range(n) if i != j)
def close(A):
    nf = {'2': 2, '4': 4, 'm': 2}[fold]
    for cen in CEN:
        B0 = imb(A[0], cen)
        if not link(A[-1], B0): continue
        ring = list(A)
        for s in range(1, nf): ring += [imb(b, cen) for b in ring[-L:]]
        if not link(ring[-1], ring[0]) or not ringok(ring): continue
        st['closed'] += 1
        ys = [c[0] for x in ring for c in x[:3]]; zs = [c[1] for x in ring for c in x[:3]]
        res.append(((max(ys) - min(ys) + 1) * (max(zs) - min(zs) + 1), [b[:3] for b in A], cen))
def dfs(A):
    if time.time() - T0 > TMAX: return
    if len(A) == L: st['chains'] += 1; close(A); return
    for b in succs(A[-1]):
        if all(okp(b, A[j], (len(A) - j) % 2 == 0) for j in range(len(A))): dfs(A + [b])
for u, v in ORI: dfs([body((0, 0), u, v)])
res.sort(key=lambda r: r[0])
print(len(res), st, '%.1fs' % (time.time() - T0), 'TIMEOUT' if time.time() - T0 > TMAX else '')
for r in res[:N]: print(r)
json.dump(res[:300], open(f'ringA_{fold}_{L}{os.environ.get("TAG", "")}.json', 'w'))
