"""Smallest T0 front body for n4_37's ring (NOTES 11:05: budget 16 cells at load 18): a node-weighted Steiner tree
(Dreyfus-Wagner) over the cells where one glue cell of MT0S_0 (+ rot90 images) adds no checker error, joining
carrier A (2,2,1), carrier B (2,-3,2) (S image of X1Pb's carrier), an X1Pb RB and an X2Pb observer (any option of
powopts12.pkl whose power cell touches a tree glue cell; the power cell costs 1).
usage: python t0steiner.py free [X0 X1 Y0 Y1 Z0 Z1]   (cache t0free.pkl; base ../s1t/t0k.pkl, loose piston rule)
       python t0steiner.py tree OUT.pkl"""
import sys, pickle, time, heapq, itertools
sys.path.insert(0, '../../../../../tools')
from spacetime import nb
t0 = time.time()
d = pickle.load(open('../s1t/t0k.pkl', 'rb'))
B = [d.bodies[f'MT0S_{j}'] for j in range(4)]
NB = [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)]
rot = lambda c: (c[0], c[2] - 5, 6 - c[1])
def rotv(v): return (v[0], v[2], -v[1])
fl = {'S': 'H', 'H': 'S'}
def imgs(c):
    cs = [c]
    for _ in range(3): cs.append(rot(cs[-1]))
    return cs
BASE = {repr(e) for e in d.check()}
if sys.argv[1] == 'free':
    X0, X1, Y0, Y1, Z0, Z1 = map(int, sys.argv[2:8]) if len(sys.argv) > 7 else (1, 5, -6, 4, -2, 4)
    P = d.instantiate(); NEAR = [set() for t in range(6)]
    for t in range(6):
        for pos, it in d.state(P, t)[0].items():
            if it[0] == 'A' or (it[0] == 'P' and it[2].frozen(t)): NEAR[t].update(nb(pos)); NEAR[t].add(pos)
    occ = set().union(*[b.cells for b in d.bodies.values()])
    free = set()
    try: free = pickle.load(open('t0free.pkl', 'rb'))
    except Exception: pass
    done = 0
    for c in itertools.product(range(X0, X1 + 1), range(Y0, Y1 + 1), range(Z0, Z1 + 1)):
        if time.time() - t0 > 4.3: print('time; resume with the same box'); break
        cs = imgs(c)
        if c in free or any(x in occ for x in cs) or len(set(cs)) < 4: continue
        if any(B[j].pos(cs[j], t) in NEAR[t] for j in range(4) for t in range(6) if B[j].word[t]): continue
        for j in range(4): B[j].cells[cs[j]] = ('G',)
        ok = not [x for x in d.check() if repr(x) not in BASE]
        for j in range(4): del B[j].cells[cs[j]]
        if ok: free.add(c)
        done += 1
    pickle.dump(free, open('t0free.pkl', 'wb')); print('free', len(free), 'checked', done, f'{time.time() - t0:.1f}s')
    sys.exit()
free = pickle.load(open('t0free.pkl', 'rb'))
opts = pickle.load(open('powopts12.pkl', 'rb'))
A, Bc = (2, 2, 1), (2, -3, 2)
groups = {}   # terminal group -> {tree cell: power cells to add}
for s in ('X1Pb', 'X2Pb'):
    g = {}
    for _, w, kind, mat, q, gq, v in opts[s]:
        m, qq, vv = mat, q, v
        for k in range(4):
            if m == 'S':
                pc = ('R',) if kind == 'R' else ('O', NB.index(tuple(-x for x in vv)))
                for y in nb(qq):
                    if y in free or y in (A, Bc): g.setdefault(y, (qq, pc))
            qq, vv, m = rot(qq), rotv(vv), fl[m]
    groups[s] = g
print({s: len(g) for s, g in groups.items()})
nodes = free | {A, Bc}
T = [{A: None}, {Bc: None}, groups['X1Pb'], groups['X2Pb']]
INF = 10 ** 9
dp = {}
def dijk(init):
    dist = dict(init); h = [(v, c) for c, v in init.items()]; heapq.heapify(h)
    while h:
        dv, c = heapq.heappop(h)
        if dv > dist.get(c, INF): continue
        for y in nb(c):
            if y in nodes and dv + 1 < dist.get(y, INF): dist[y] = dv + 1; heapq.heappush(h, (dv + 1, y))
    return dist
for i in range(4):
    dp[1 << i] = dijk({c: 1 for c in T[i]})
for S in range(1, 16):
    if S & (S - 1) == 0: continue
    init = {}
    sub = (S - 1) & S
    while sub:
        if sub < S - sub or True:
            a, b = dp.get(sub), dp.get(S ^ sub)
            if a and b:
                for c in a:
                    if c in b:
                        v = a[c] + b[c] - 1
                        if v < init.get(c, INF): init[c] = v
        sub = (sub - 1) & S
    dp[S] = dijk(init)
best = min(dp[15].items(), key=lambda x: x[1])
print('Steiner glue cells', best[1], '+ 2 power cells =', best[1] + 2, 'cells (budget 16)', f'{time.time() - t0:.1f}s')
