"""General twin-engine Unit A placement.  Host = one engine body (box filter on tick-0 cells), word mmmmww rotation
with rest window starting at fE (fires there); O = E 6 ticks later, rot180 about (Y2/2, Z2/2), x-shifted by xo.
Plate class rests fE+2, fE+5.  Unit A in the fE frame: core origin r0, lane d; plate r0+3x..5x, contacts r0+3x+-d,
RBs r0+2x, r0+6x; E pusher r0+2x-d, sticky r0+6x-d; O = rot180 image firing at fE+3.  Host stub tree (host material)
reaches both E pistons.  python gen.py HOST KMAX [front|behind|any]"""
import sys, pickle, itertools, collections, time
t0 = time.time()
X = (1, 0, 0)
def add(a, b, k=1): return (a[0] + k * b[0], a[1] + k * b[1], a[2] + k * b[2])
NB = ((1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1))
def nb(p): return [add(p, d) for d in NB]
S = collections.defaultdict(dict)
for l in open('snaps.csv').read().split('\n')[1:]:
    if not l: continue
    t, x, y, z, c = map(int, l.split(',')); S[t][(x, y, z)] = c & 15
HOSTS = {  # name: (box (x0,x1,y0,y1,z0,z1), kinds, fE)
    'B11': ((15, 17, 8, 9, 11, 16), (2, 6), 4), 'B10': ((15, 17, 2, 3, 12, 17), (1, 6), 4),
    'B86': ((27, 28, 8, 10, 14, 18), (1, 6), 0), 'B85': ((27, 28, 1, 3, 10, 14), (2, 6), 0),
    'B83': ((27, 28, 3, 5, 6, 9), (2, 6), 0),
    'B44': ((21, 22, 8, 10, 15, 17), (1, 6), 4), 'B43': ((21, 22, 1, 3, 11, 13), (2, 6), 4), 'B84': ((27, 28, 6, 8, 19, 22), (1, 6), 0),
}
def disp(win):  # displacement at slot starts of an mmmmww body resting at win, win+1
    D = [0] * 7
    for t in range(6): D[t + 1] = D[t] + (0 if (t - win) % 6 in (0, 1) else 1)
    return D[:6]
def hostcells(name):
    if '+' in name: return sorted(set(sum((hostcells(n) for n in name.split('+')), [])))
    (x0, x1, y0, y1, z0, z1), kinds, fE = HOSTS[name]
    return [p for p, c in S[0].items() if x0 <= p[0] <= x1 and y0 <= p[1] <= y1 and z0 <= p[2] <= z1 and c in kinds]
def track(H0):
    DX = {}
    for t in S:
        for dx in range(0, 400):
            if all(S[t].get((p[0] + dx, p[1], p[2])) == S[0][p] for p in H0): DX[t] = dx; break
    return DX
class Twin:
    def __init__(self, host):
        self.host = host; self.H0 = hostcells(host); self.fE = HOSTS[host.split('+')[0]][2]
        self.mat = 2 if any(S[0][p] == 2 for p in self.H0) else 1
        self.DE = disp(self.fE); self.DO = disp((self.fE + 3) % 6)
        pm = [0 if (t - self.fE - 2) % 3 == 0 else 1 for t in range(6)]   # plate rests fE+2, fE+5
        self.DP = [sum(pm[:t]) for t in range(6)]
        self.fO = (self.fE + 3) % 6
        self.xo = self.DE[self.fE] - self.DE[3] + self.DP[self.fO] - self.DP[self.fE] - self.DO[self.fO]
        self.DX = track(self.H0)
        assert all(self.DX[t] == self.DE[(t // 2) % 6] + 4 * (t // 12) for t in range(0, 60, 2)), 'host word'
        self._occ = {}; self._feas = {}
    def occ(self, Y2, Z2, T=range(24, 300, 2)):
        if (Y2, Z2) in self._occ: return self._occ[(Y2, Z2)]
        out = collections.defaultdict(dict)
        for t in T:
            k = t // 12; s = (t % 12) // 2
            he = {(p[0] + self.DX[t], p[1], p[2]) for p in self.H0}
            for p, c in S[t].items():
                if p not in he: out[s][(p[0] - 4 * k, p[1], p[2])] = c
            ho = {(p[0] + self.DX[t + 6], p[1], p[2]) for p in self.H0}
            for p, c in S[t + 6].items():
                if p not in ho: out[s][(p[0] + self.xo - 4 * k, Y2 - p[1], Z2 - p[2])] = c
        self._occ[(Y2, Z2)] = dict(out); return self._occ[(Y2, Z2)]
    def feasible(self, Y2, Z2, T=range(24, 240, 2)):
        if (Y2, Z2) in self._feas: return self._feas[(Y2, Z2)]
        ok = True
        for t in T:
            e = set(S[t])
            for (x, y, z) in S[t + 6]:
                q = (x + self.xo, Y2 - y, Z2 - z)
                if q in e or any(n in e for n in nb(q)): ok = False; break
            if not ok: break
        self._feas[(Y2, Z2)] = ok; return ok
    def ohost(self, q, t, Y2, Z2):  # O image (slot t) of an E-host cell given at tick 0
        sh = self.DE[(t + 3) % 6] + (4 if t >= 3 else 0) + self.xo
        return (q[0] + sh, Y2 - q[1], Z2 - q[2])

def search(host, KMAX, where, tcap=4.5):
    T = Twin(host); H0, fE, DE, DO, DP, fO = T.H0, T.fE, T.DE, T.DO, T.DP, T.fO
    H0s = set(H0); glue = [p for p in H0 if S[0][p] in (1, 2)]
    oc0 = T.occ(-1000, -1000)
    badE = set()
    for t in range(6):
        for q in oc0[t]:
            if q[1] < -500: continue
            qq = add(q, X, -DE[t]); badE.add(qq); badE.update(nb(qq))
    def bfs(src):
        dist = {p: 0 for p in src}; prev = {}; dq = collections.deque(src)
        while dq:
            c = dq.popleft()
            if dist[c] >= KMAX: continue
            for n in nb(c):
                if n in dist or n in H0s or n in badE: continue
                dist[n] = dist[c] + 1; prev[n] = c; dq.append(n)
        return dist, prev
    def path(prev, c):
        out = []
        while c in prev: out.append(c); c = prev[c]
        return out
    dist0, prev0 = bfs(glue); BF = {}
    U = [(0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)]
    cands = []
    hx0, hx1 = min(p[0] for p in H0), max(p[0] for p in H0)
    for P0 in {n for c in dist0 for n in nb(c)}:   # pusher at tick 0, host frame
        if P0 in H0s or P0 in badE or (P0 in dist0 and dist0[P0] == 0): continue
        S0 = add(P0, X, 4)
        if S0 in H0s or S0 in badE: continue
        for d in U:
            best = None
            A1 = [n for n in nb(P0) if n not in (add(P0, X), add(P0, d)) and (n in dist0 or (n in H0s and S[0][n] in (1, 2)))]
            A2 = [n for n in nb(S0) if n not in (add(S0, X, -1), add(S0, d)) and (n in dist0 or (n in H0s and S[0][n] in (1, 2)))]
            for a2 in A2:
                st2 = path(prev0, a2) if a2 in dist0 else []
                for a1 in A1:
                    if a1 in H0s or a1 in st2: st = st2
                    else:
                        key = tuple(st2)
                        if key not in BF: BF[key] = bfs(set(glue) | set(st2))
                        d1, p1 = BF[key]
                        if a1 not in d1: continue
                        st = st2 + path(p1, a1)
                    if len(st) <= KMAX and (best is None or len(st) < best[0]): best = (len(st), st)
            if best: cands.append((best[0], P0, d, best[1]))
    cands.sort(key=lambda c: (c[0], -c[1][0] if where == 'front' else c[1][0]))
    ok, REJ = [], collections.Counter()
    for k, P0, d, stub in cands:
        if time.time() - t0 > tcap: print('time cap at k', k); break
        Pf = add(P0, X, DE[fE]); r0 = add(add(Pf, X, -2), d)
        Y2, Z2 = 2 * r0[1], 2 * r0[2]
        if not T.feasible(Y2, Z2): REJ['placement'] += 1; continue
        R = lambda q: (q[0], Y2 - q[1], Z2 - q[2])
        plate = {add(r0, X, 3): 'G', add(r0, X, 4): 'G', add(r0, X, 5): 'G', add(add(r0, X, 3), d): 'G',
                 add(add(r0, X, 3), d, -1): 'G', add(r0, X, 2): 'R', add(r0, X, 6): 'R'}
        Ep = [(add(add(r0, X, 2), d, -1), False), (add(add(r0, X, 6), d, -1), True)]
        Op = [(add(R(q), X, DP[fO] - DP[fE]), st) for q, st in Ep]
        O = T.occ(Y2, Z2)
        bad = None; hostE = set(H0) | set(stub)
        for t in range(6):
            cells = {}
            for q in plate: cells[add(q, X, DP[t] - DP[fE])] = 'plate'
            for q, st in Ep:
                cells[add(q, X, DE[t] - DE[fE])] = 'Epist'
                if t in (fE, (fE + 1) % 6): cells[add(q, X, DE[t] - DE[fE] + (-1 if st else 1))] = 'Earm'
            for q, st in Op:
                cells[add(q, X, DO[t] - DO[fO])] = 'Opist'
                if t in (fO, (fO + 1) % 6): cells[add(q, X, DO[t] - DO[fO] + (-1 if st else 1))] = 'Oarm'
            for q in stub: cells[add(q, X, DE[t])] = 'Estub'; cells[T.ohost(q, t, Y2, Z2)] = 'Ostub'
            hE = {add(q, X, DE[t]): S[0].get(q, T.mat) for q in hostE}
            hO = {T.ohost(q, t, Y2, Z2): S[0].get(q, T.mat) for q in hostE}
            for q, what in cells.items():
                if q in O[t] or (what[1:] != 'stub' and (q in hE or q in hO)): bad = 'overlap'; break
                for n in nb(q):
                    if n in O[t]: bad = 'touch'; break
                    if what[1:] != 'stub' and what != 'plate' and (hE.get(n) == 6 or hO.get(n) == 6): bad = 'hostRB'; break
                if bad: break
            if bad: break
        if bad is None and where != 'any':
            for t in range(6):
                ex = [q[0] for q in O[t]] + [add(q, X, DE[t])[0] for q in H0]
                pq = [q[0] + DP[t] - DP[fE] for q in plate]
                if where == 'behind' and max(pq) >= min(ex): bad = 'where'; break
                if where == 'front' and min(pq) <= max(ex): bad = 'where'; break
        if bad: REJ[bad] += 1; continue
        ok.append(dict(host=host, k=k, plate=plate, Ep=Ep, stub=stub, Y2=Y2, Z2=Z2, xo=T.xo, fE=fE, mat=T.mat))
    print(host, len(cands), 'cands', dict(REJ), len(ok), 'clean', '%.1fs' % (time.time() - t0))
    return ok
if __name__ == '__main__':
    ok = search(sys.argv[1], int(sys.argv[2]), sys.argv[3] if len(sys.argv) > 3 else 'any')
    for o in ok[:8]: print(o['k'], o['stub'], (o['Y2'], o['Z2']), o['Ep'])
    pickle.dump(ok, open(f'gen_{sys.argv[1]}.pkl', 'wb'))
