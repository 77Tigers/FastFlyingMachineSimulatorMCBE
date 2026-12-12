"""Steiner lower bound for one front body (generalises t0steiner.py): carriers F<i> (with the image shift that makes
them slime in quarter 0) merged into body M_j of one tower word, plus one power cell for each listed sticky (any
option of powopts12.pkl touching a tree glue cell).  Free cells: one glue cell of M_0 (+ rot90 images) adds no new
checker error, loose piston rule, other power bodies absent (a relaxation, so the result is a lower bound).
usage: python stbound.py PKL WORD F0:0,F1:0 X0Pb,X2Qb [X0 X1 Y0 Y1 Z0 Z1] [--build OUT.pkl] [--avoid X0Pb,X2Qb]
  F<i>:<k> takes F<i>_<(j+k)%4> into M_j (k = 1 when F<i>_0 is honey).  Prints tree cells + power cells."""
import sys, pickle, time, heapq, itertools
sys.path.insert(0, '../../../../../tools')
from spacetime import nb
from slot_closure import PRESETS
t0 = time.time()
d = pickle.load(open(sys.argv[1], 'rb'))
W = {'T0': 'wwmmmm', 'T2': 'mmwwmm', 'T4': 'mmmmww'}[sys.argv[2]]
word = tuple(1 if c == 'm' else 0 for c in W)
car = [(x.split(':')[0], int(x.split(':')[1])) for x in sys.argv[3].split(',')] if sys.argv[3] != '-' else []
sticks = sys.argv[4].split(',')
box = tuple(map(int, sys.argv[5:11])) if len(sys.argv) > 10 and sys.argv[5] != '--build' else (0, 7, -8, 6, -4, 6)
M = [d.body(f'M_{j}', word, 'S' if j % 2 == 0 else 'H') for j in range(4)]
terms = []
for f, k in car:
    for j in range(4):
        b = d.bodies.pop(f'{f}_{(j + k) % 4}')
        assert b.mat == M[j].mat and tuple(b.word) == word, (f, j, b.mat, b.word)
        M[j].cells.update(b.cells)
        if j == 0: terms.append(set(b.cells))
NB = [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)]
rot = lambda c: (c[0], c[2] - 5, 6 - c[1])
def rotv(v): return (v[0], v[2], -v[1])
fl = {'S': 'H', 'H': 'S'}
def imgs(c):
    cs = [c]
    for _ in range(3): cs.append(rot(cs[-1]))
    return cs
BASE = {repr(e) for e in d.check()}
P = d.instantiate(); NEAR = [set() for t in range(6)]
for t in range(6):
    for pos, it in d.state(P, t)[0].items():
        if it[0] == 'A' or (it[0] == 'P' and it[2].frozen(t)): NEAR[t].update(nb(pos)); NEAR[t].add(pos)
occ = set().union(*[b.cells for b in d.bodies.values()])
free = set()
X0, X1, Y0, Y1, Z0, Z1 = box
for c in itertools.product(range(X0, X1 + 1), range(Y0, Y1 + 1), range(Z0, Z1 + 1)):
    if time.time() - t0 > 4.0: print('free: time (box cut)'); break
    cs = imgs(c)
    if any(x in occ for x in cs) or len(set(cs)) < 4: continue
    if any(M[j].pos(cs[j], t) in NEAR[t] for j in range(4) for t in range(6) if word[t]): continue
    own = {f'M_{j}' for j in range(4)}
    for j in range(4): M[j].cells[cs[j]] = ('G',)
    ok = not [x for x in d.check() if repr(x) not in BASE]
    for j in range(4): del M[j].cells[cs[j]]
    if ok: free.add(c)
opts = pickle.load(open('powopts12.pkl', 'rb')); PW = []
if '--avoid' in sys.argv:   # keep the tree off the S power cells (and their neighbours) of other stickies, all images
    av = set()
    for s_ in sys.argv[sys.argv.index('--avoid') + 1].split(','):
        for _, w, kind, mat, q, gq, v in opts[s_]:
            m, qq = mat, q
            for k in range(4):
                if m == 'S':
                    for x in imgs(qq): av.add(x); av.update(nb(x))
                qq, m = rot(qq), fl[m]
    free -= av; print('avoid', len(av), 'free left', len(free))
_qc = {}
def qok(q, pk):
    """the power cell alone (with images) adds no error but its own sticky's power fix (clashes with other bodies)"""
    if (q, pk) in _qc: return _qc[(q, pk)]
    cs = imgs(q)
    if any(x in occ for x in cs): _qc[(q, pk)] = False; return False
    kk = pk
    for j in range(4):
        M[j].cells[cs[j]] = kk
        if kk[0] == 'O': kk = ('O', NB.index(rotv(NB[kk[1]])))
    e = [x for x in d.check() if repr(x) not in BASE and x[0] != 'power']
    for j in range(4): del M[j].cells[cs[j]]
    _qc[(q, pk)] = not e; return not e
for s in sticks:
    g = {}
    for _, w, kind, mat, q, gq, v in opts[s]:
        m, qq, vv = mat, q, v
        for k in range(4):
            if m == 'S':
                pk = ('R',) if kind == 'R' else ('O', NB.index(tuple(-x for x in vv)))
                if not qok(qq, pk): qq, vv, m = rot(qq), rotv(vv), fl[m]; continue
                for y in nb(qq):
                    if y in free or any(y in T for T in terms[:len(car)]): g.setdefault(y, (qq, pk))
            qq, vv, m = rot(qq), rotv(vv), fl[m]
    terms.append(set(g)); PW.append(g)
nodes = free | set().union(*terms[:len(car)]) if car else free
INF = 10 ** 9
def dijk(init):
    dist = dict(init); h = [(v, c) for c, v in init.items()]; heapq.heapify(h)
    while h:
        dv, c = heapq.heappop(h)
        if dv > dist.get(c, INF): continue
        for y in nb(c):
            if y in nodes and dv + 1 < dist.get(y, INF): dist[y] = dv + 1; heapq.heappush(h, (dv + 1, y))
    return dist
n = len(terms); dp = {}
for i in range(n): dp[1 << i] = dijk({c: 1 for c in terms[i] if c in nodes})
full = (1 << n) - 1
for S in range(1, full + 1):
    if S & (S - 1) == 0: continue
    init = {}; sub = (S - 1) & S
    while sub:
        a, b = dp.get(sub), dp.get(S ^ sub)
        for c in a:
            if c in b and a[c] + b[c] - 1 < init.get(c, INF): init[c] = a[c] + b[c] - 1
        sub = (sub - 1) & S
    dp[S] = dijk(init)
best = min(dp[full].values()) if dp[full] else None
print(sys.argv[2], 'carriers', [f for f, _ in car], 'power', sticks, 'free', len(free), 'tree', best, '+ power', len(sticks),
      '=', best + len(sticks) if best else None, f'{time.time() - t0:.1f}s')

if '--build' in sys.argv:   # greedy Steiner: grow from the carriers, add the nearest group by BFS over free cells
    from collections import deque
    tree = set().union(*terms[:len(car)]) if car else set(next(iter(terms[0])) for _ in [0])
    power = {}
    todo = list(range(len(car), len(terms)))
    if len(car) > 1: todo = [i for i in range(1, len(car))] + todo
    for i in todo:
        goal = terms[i] - tree
        if i < len(car) and terms[i] <= tree: continue
        prev = {c: None for c in tree}; q = deque(tree); hit = None
        if i >= len(car):
            hit = next((c for c in tree if c in terms[i]), None)
        while q and hit is None:
            c = q.popleft()
            for y in nb(c):
                if y in prev or y not in nodes: continue
                prev[y] = c; q.append(y)
                if y in terms[i]: hit = y; break
        if hit is None: print('build: group', i, 'unreachable'); sys.exit(1)
        x = hit
        while x is not None and x not in tree: tree.add(x); x = prev[x]
        if i >= len(car): qq, pk = PW[i - len(car)][hit]; power[qq] = pk
    for c in tree:
        if c in M[0].cells: continue
        for j, cj in enumerate(imgs(c)): M[j].cells[cj] = ('G',)
    for c, k in power.items():
        kk = k
        for j, cj in enumerate(imgs(c)):
            M[j].cells[cj] = kk
            if kk[0] == 'O': kk = ('O', NB.index(rotv(NB[kk[1]])))
    for j in range(4): M[j].name = f'M{sys.argv[2]}S_{j}'; d.bodies[M[j].name] = d.bodies.pop(f'M_{j}')
    e = [x for x in d.check() if repr(x) not in BASE]
    print('built', len(M[0].cells), 'cells, new errors', len(e), e[:3])
    pickle.dump(d, open(sys.argv[sys.argv.index('--build') + 1], 'wb'))
