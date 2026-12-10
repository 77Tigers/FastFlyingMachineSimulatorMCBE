"""Merge n4_37's 40 front bodies into one body per (tower word, material) per quarter and join the pieces with glue
paths, rot90 symmetric ((x,y,z) -> (x,z-5,6-y), slime <-> honey).  Bodies of one word move identically, so a merged
body is a legal body as soon as its pieces are glued together.  The join is an A* search per word body over cells where one
more glue cell (plus its three rot90 images) adds no checker error, from the growing body to any other piece.
usage: [PKL=../s1t/s12both.pkl] python merge12.py OUT.pkl [--words T2S,T0S,...] [--budget 4.5] [--full [--fwords T0S,..]] [--merge T0S,..] [--xmin X] [--via X] [--loosep]
--loosep: new glue may touch a ring piston in slots where the piston moves too or the body rests (default: never).
--full then merges the quarter bodies into one body per (word, material): six bodies, images under rot90."""
import sys, os, copy, pickle, time
import heapq
sys.path.insert(0, '../../../../../tools')
from spacetime import nb
t0 = time.time()
d = pickle.load(open(os.environ.get('PKL', '../s1t/s12both.pkl'), 'rb'))
OUT = sys.argv[1]
XMIN = int(sys.argv[sys.argv.index('--xmin') + 1]) if '--xmin' in sys.argv else -99   # new glue only at x >= XMIN
XMAX = int(sys.argv[sys.argv.index('--xmax') + 1]) if '--xmax' in sys.argv else 12
VIA = int(sys.argv[sys.argv.index('--via') + 1]) if '--via' in sys.argv else 0   # --full: stalks to x >= VIA first
BUDGET = float(sys.argv[sys.argv.index('--budget') + 1]) if '--budget' in sys.argv else 4.5
TW = {(0, 0, 1, 1, 1, 1): 'T0', (1, 1, 0, 0, 1, 1): 'T2', (1, 1, 1, 1, 0, 0): 'T4'}
rot = lambda c: (c[0], c[2] - 5, 6 - c[1])
front = sorted({n[:-2] for n in d.bodies if n[0] in 'FP'})   # none when PKL is already merged
groups = {}
for f in front:
    b = d.bodies[f + '_0']
    groups.setdefault(TW.get(tuple(b.word), str(b.word)) + b.mat, []).append(f)
if '--merge' in sys.argv: groups = {g: fs for g, fs in groups.items() if g in sys.argv[sys.argv.index('--merge') + 1].split(',')}
for g, fs in groups.items():
    for j in range(4):
        m = d.bodies.get(f'M{g}_{j}')   # an existing merged body (pick12.py) takes the members in
        if m is None: m = copy.deepcopy(d.bodies[fs[0] + f'_{j}']); m.name = f'M{g}_{j}'; m.cells = {}
        for f in fs:
            m.cells.update(d.bodies.pop(f + f'_{j}').cells)
        d.bodies[m.name] = m
base = d.check(); BASE = {repr(x) for x in base}   # errors already there (e.g. unpowered stickies) are not new
print('groups', {g: fs for g, fs in groups.items()}, 'errors after merge', len(base))
def pieces(cells):
    # only glue sticks: a glue cell takes every neighbour along, an RB or observer takes nothing.  So a piece is a
    # glue-glue component (plus the sources it touches); a source next to two components does not join them.
    # Pieces are returned as their glue cells.
    left = {c for c, v in cells.items() if v[0] == 'G'}; out = []
    while left:
        s = left.pop(); comp = {s}; q = [s]
        while q:
            c = q.pop()
            for y in nb(c):
                if y in left: left.remove(y); comp.add(y); q.append(y)
        out.append(comp)
    return out
# the checker lets new glue touch a ring piston that does not fire (it only knows the carrier relation), but in the
# simulator that glue sticks to the piston and moves the ring with the front body: keep joins off every piston cell
_P = d.instantiate(); NEARP = [set() for t in range(6)]
for t in range(6):
    occ, _ = d.state(_P, t)
    for pos, it in occ.items():
        if it[0] == 'A' or (it[0] == 'P' and ('--loosep' not in sys.argv or it[2].frozen(t))):
            NEARP[t].update(nb(pos)); NEARP[t].add(pos)
OCC = []
AXIS = {(0, 5), (1, 5), (1, 6), (0, 6)}
def imgs(c):
    cs = [c]
    for _ in range(3): cs.append(rot(cs[-1]))
    return cs
def ok(B, c):
    cs = imgs(c)
    if any(cs[j] in B[j].cells for j in range(4)): return False
    if c[0] < XMIN: return False
    if (c[1], c[2]) in AXIS: return False   # the rot90 orbit around the axis: a path there meets its own images
    if '--nopiston' not in sys.argv and any(B[j].pos(cs[j], t) in NEARP[t] for j in range(4) for t in range(6) if '--loosep' not in sys.argv or B[j].word[t]): return False
    if any(cs[j] in b.cells for j in range(4) for b in d.bodies.values()): return False
    # fast path: no cell of another body, piston or arm next to any image in any slot -> no new checker error
    own = {b.name for b in B}
    if all(OCC[t].get(q, own) in own for j in range(4) for t in range(6)
           for p in [B[j].pos(cs[j], t)] for q in [p] + list(nb(p))): return True
    for j in range(4): B[j].cells[cs[j]] = ('G',)
    e = [x for x in d.check() if repr(x) not in BASE]
    for j in range(4): del B[j].cells[cs[j]]
    return not e
only = sys.argv[sys.argv.index('--words') + 1].split(',') if '--words' in sys.argv else list(groups)
if not groups and '--words' not in sys.argv: only = sorted({n[1:-2] for n in d.bodies if n[0] == 'M'})   # pre-merged (pick12.py)
def self_hit(prev, c, y):
    """does y's rot90 orbit meet the orbit of a cell on the branch path root -> c?  (ok() checks cells alone)"""
    orb = set()
    while prev.get(c) is not None:
        orb.update(imgs(c)); c = prev[c]
    iy = imgs(y)
    # also no image straight in front of / behind another image cell (S pushing H of the same word: into_other_group)
    return any(x in orb or (x[0] + 1, x[1], x[2]) in orb or (x[0] - 1, x[1], x[2]) in orb for x in iy[1:]) or iy[0] in orb
def stalk(B, piece, XV):
    """grow one glue path from piece to x >= XV (A*), re-checked cell by cell; returns True when added"""
    prev = {c: None for c in piece}; bad = set()
    q = [(max(0, XV - c[0]), 0, c) for c in piece]; heapq.heapify(q); hit = None
    while q and hit is None and time.time() - t0 < BUDGET:
        _, gc, c = heapq.heappop(q)
        for y in nb(c):
            if y in prev or y in bad or not (-4 <= y[0] <= XMAX) or self_hit(prev, c, y): continue
            if ok(B, y):
                prev[y] = c; heapq.heappush(q, (gc + 1 + max(0, XV - y[0]), gc + 1, y))
                if y[0] >= XV: hit = y; break
            else: bad.add(y)
    if hit is None: return False
    path = []
    while prev[hit] is not None: path.append(hit); hit = prev[hit]
    for c in reversed(path):
        for j, cj in enumerate(imgs(c)): B[j].cells[cj] = ('G',)
    if [x for x in d.check() if repr(x) not in BASE]:
        for c in path:
            for j, cj in enumerate(imgs(c)): B[j].cells.pop(cj, None)
        return False
    return True
def join(g, B):
    n = 0; ban = set()
    while True:
        P = pieces(B[0].cells)
        if len(P) == 1 or time.time() - t0 > BUDGET: break
        _Q = d.instantiate(); OCC[:] = [{pos: it[1] for pos, it in d.state(_Q, t)[0].items()} for t in range(6)]
        P.sort(key=len, reverse='--rootsmall' not in sys.argv); root = P[0]; others = set().union(*P[1:])   # --rootsmall: grow from the smallest piece (a carrier)
        tgt = [y for o in others for y in nb(o)]
        h = lambda c: min(abs(c[0] - t[0]) + abs(c[1] - t[1]) + abs(c[2] - t[2]) for t in tgt)
        prev = {c: None for c in root}; gd = {c: 0 for c in root}; bad = set(ban); hit = None
        q = [(h(c), 0, c) for c in root]; heapq.heapify(q)
        while q and hit is None and time.time() - t0 < BUDGET:
            _, gc, c = heapq.heappop(q)
            for y in nb(c):
                if y in prev or y in bad or not (-4 <= y[0] <= XMAX): continue
                if y in others: hit = c; break
                if y in B[0].cells: continue
                if self_hit(prev, c, y): continue   # y's images meet this branch's path or its images
                if ok(B, y): prev[y] = c; gd[y] = gc + 1; heapq.heappush(q, (gc + 1 + h(y), gc + 1, y))
                else: bad.add(y)
        if hit is None: print(g, 'no path' if not q else 'timeout', len(P), 'pieces left, reached', len(prev) - len(root)); break
        path = []
        while hit not in root: path.append(hit); hit = prev[hit]
        done = []   # single cells were checked alone; add the path cell by cell and ban the first that clashes
        for c in path:
            for j, cj in enumerate(imgs(c)): B[j].cells[cj] = ('G',)
            done.append(c)
            ee = [x for x in d.check() if repr(x) not in BASE]
            if ee:
                if '-v' in sys.argv: print('  ban', c, 'path', len(path), ee[:2])
                for x in done:
                    for j, cj in enumerate(imgs(x)): B[j].cells.pop(cj, None)
                ban.add(c); done = None; break
        if done is None: continue
        n += len(path)
    print(g, 'pieces', len(pieces(B[0].cells)), 'glue added', n, 'cells', len(B[0].cells), f'{time.time() - t0:.1f}s')
for g in only:
    join(g, [d.bodies[f'M{g}_{j}'] for j in range(4)])
if '--full' in sys.argv:   # one body per (word, material): M<g>_j joins the other quarter bodies of its word and material
    flip = {'S': 'H', 'H': 'S'}; W = {}
    for n in [n for n in d.bodies if n[0] in 'MW']:
        b = d.bodies.pop(n); k = n[1:3] + b.mat
        if k not in W: W[k] = copy.deepcopy(b); W[k].name = 'W' + k; W[k].cells = {}
        W[k].cells.update(b.cells)
    for k, b in W.items(): d.bodies[b.name] = b
    print('full bodies', {k: len(b.cells) for k, b in W.items()}, 'errors', len(d.check()))
    FW = sys.argv[sys.argv.index('--fwords') + 1].split(',') if '--fwords' in sys.argv else [k for k in sorted(W) if k[-1] == 'S']
    for k in FW:
        W0 = [W[k], W[k[:2] + 'H'], W[k], W[k[:2] + 'H']]
        if VIA:   # every piece first grows a stalk to x >= VIA, then the stalks are joined at x >= VIA - 1
            for pc in pieces(W[k].cells):
                _Q = d.instantiate(); OCC[:] = [{pos: it[1] for pos, it in d.state(_Q, t)[0].items()} for t in range(6)]
                print(k, 'stalk', stalk(W0, pc, VIA), f'{time.time() - t0:.1f}s')
            XMIN = VIA - 1
        join('W' + k, W0)
print('errors', len(d.check()), 'front bodies', sum(1 for n in d.bodies if n[0] in 'MW'),
      'front cells', sum(len(b.cells) for n, b in d.bodies.items() if n[0] in 'MW'))
pickle.dump(d, open(OUT, 'wb'))
