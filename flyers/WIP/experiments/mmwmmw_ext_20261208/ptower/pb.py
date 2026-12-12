"""Build the twin + record flyer for an E placement I of pe.py and an O placement (Y2, Z2) (pa.py output).
python pb.py I Y2 Z2 OUT [LIMIT]
World tick 0: E = eng.flyer (engine slot 0), O = eng_t6 rot180 (+xo), record = its tick-4 state (record slot 2),
transformed by g and shifted by -D.  Stubs (host material) found by BFS with the pa.py rules; power cells as found."""
import sys, os, time, pickle, collections, subprocess
T0 = time.time()
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..', '..', '..'))
sys.path.insert(0, ROOT)
from fastflyer import Flyer, Block, Kind
from pe import OCC, H, DE, REC, gyz, add, nbs, NB6, ENG, ENGN, HOST, ALLH, DW
TW = os.path.join(HERE, '..', 'twin')
XO = -2; DWO = [0, 1, 2, 3, 3, 3, 4]
SPE = {'S8': [((7, 0, 4), ('O', 2)), ((7, 1, 5), ('O', 5))], 'S40': [((9, 4, 4), ('R',)), ((8, 3, 4), ('R',)), ((8, 4, 3), ('R',))]}
SPO = {'S11': [((6, 3, 3), ('O', 3)), ((6, 2, 2), ('O', 4))], 'S60': [((7, 5, 6), ('R',)), ((7, 6, 5), ('R',)), ((8, 5, 5), ('R',))]}
I, Y2, Z2, OUT = int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
LIMIT = int(sys.argv[5]) if len(sys.argv) > 5 else 21
HOSTS = os.environ.get('PBHOSTS', 'B10,B10,B10,B10').split(',')   # hosts for S8, S40, S11, S60
res = pickle.load(open(os.path.join(HERE, 'pe_res.pkl'), 'rb'))
_, g, *_rest = res[I]; D = res[I][8]
W = lambda p: (p[0] - D[0], p[1] - D[1], p[2] - D[2])
recw = [{W(gyz(g, p)) for p in REC[r]} for r in range(6)]
recn = [s | {q for p in s for q in nbs(p)} for s in recw]
R = lambda p: (p[0], Y2 - p[1], Z2 - p[2])
HS = set(H['B10']) | set(H['B11'])
ORAW = []
for r in range(6):
    e = (r - 2) % 6; e3 = (e + 3) % 6; sh = (-4 if r < 2 else 0) + (4 if e + 3 >= 6 else 0) + XO
    ORAW.append(({R((p[0] + sh, p[1], p[2])) for p in OCC[e3]}, {R((p[0] + DE[e3] + sh, p[1], p[2])) for p in HS}, sh, e3))
Oocc = [o[0] for o in ORAW]; Ohost = [o[1] for o in ORAW]
OoccN = [s | {q for p in s for q in nbs(p)} for s in Oocc]
OH0 = {hn: [R((p[0] + DE[ORAW[0][3]] + ORAW[0][2], p[1], p[2])) for p in H[hn]] for hn in H}
Eall = [ENG[r] | ALLH[r] for r in range(6)]; EallN = [s | {q for p in s for q in nbs(p)} for s in Eall]

def gdir(k):
    v = NB6[k]; w = gyz(g, v); return NB6.index(w)

def route(src, dw, ok, tgt, avoid):
    """BFS from src cells (slot-0 host frame) to a cell beside tgt; returns the path cells (excl. src)."""
    dist = {c: 0 for c in src}; prev = {}; dq = collections.deque(src)
    while dq:
        c = dq.popleft()
        if tgt in nbs(c):
            out = []
            while c in prev: out.append(c); c = prev[c]
            return out
        for q in nbs(c):
            if q in dist or q in avoid or not ok(q): continue
            dist[q] = dist[c] + 1; prev[q] = c; dq.append(q)
    return None

def okE(q):
    return all((q[0] + DW[r], q[1], q[2]) not in ENGN[r] and (q[0] + DW[r], q[1], q[2]) not in ALLH[r] and (q[0] + DW[r], q[1], q[2]) not in recw[r] for r in range(6))
def freeE(q): return okE(q) and all(x not in recw[r] for r in range(6) for x in nbs((q[0] + DW[r], q[1], q[2])))
EST = [set() for r in range(6)]
def okO(q):
    for r in range(6):
        w = (q[0] + DWO[r], q[1], q[2])
        if w in OoccN[r] or w in Ohost[r] or w in EallN[r] or w in recw[r] or w in EST[r]: return False
    return True
def freeO(q): return okO(q) and all(x not in recw[r] for r in range(6) for x in nbs((q[0] + DWO[r], q[1], q[2])))

def best_side(spots, names, hosts, src_of, ok, free):
    """route both spots (first the one with more options fixed by order), sharing stubs; minimise total cells."""
    best = None
    for a in spots[names[0]]:
        for b in spots[names[1]]:
            pa_, pb_ = W(gyz(g, a[0])), W(gyz(g, b[0]))
            if not ok(pa_) or not ok(pb_): continue
            s1 = route(src_of(hosts[0]), None, free, pa_, {pa_, pb_})
            if s1 is None: continue
            src2 = src_of(hosts[1]) + (s1 if hosts[0] == hosts[1] else [])
            s2 = route(src2, None, free, pb_, {pa_, pb_} | set(s1))
            if s2 is None: continue
            cost = len(set(s1) | set(s2)) + 2
            if best is None or cost < best[0]: best = (cost, (pa_, a[1], s1), (pb_, b[1], s2))
    return best

be = best_side(SPE, ('S8', 'S40'), HOSTS[:2], lambda h: list(HOST[h][0]), okE, freeE)
if be:
    for (pos, kind, stub) in be[1:]:
        for c in stub + [pos]:
            for r in range(6):
                w = (c[0] + DW[r], c[1], c[2]); EST[r].add(w); EST[r].update(nbs(w))
bo = best_side(SPO, ('S11', 'S60'), HOSTS[2:], lambda h: list(OH0[h]), okO, freeO)
print('E side', be); print('O side', bo)
if not be or not bo: sys.exit('no route')
# ---------------------------------------------------------------- assemble at world tick 0
E = Flyer.load(os.path.join(TW, 'eng.flyer'))
O6 = Flyer.load(os.path.join(TW, 'eng_t6.flyer'))
sys.path.insert(0, TW); cwd = os.getcwd(); os.chdir(TW)
from gen import S
os.chdir(cwd)
mins = lambda P: tuple(min(q[i] for q in P) for i in range(3))
ob = dict(O6.blocks()); off = tuple(a - b for a, b in zip(mins(S[6]), mins(ob)))
O6.mirror('y'); O6.mirror('z')
E.paste(O6, (off[0] + XO, Y2 - off[1], Z2 - off[2]), overwrite=False)
mat = {h: (Block(Kind.SLIME) if S[0][next(iter(H[h]))] in (1,) or any(S[0][p] == 1 for p in H[h]) else Block(Kind.HONEY)) for h in H}
def put(p, blk):
    assert E.get(p) is None, ('occupied', p, E.get(p)); E.set(p, blk)
def pblock(kind, k):
    return Block(Kind.REDSTONE_BLOCK) if kind[0] == 'R' else Block.observer(gdir(kind[1]) if k else kind[1])
# E side: slot-0 positions == tick-0 positions (wwmmmm: D[2] = 0)
for (pos, kind, stub), h in ((be[1], HOSTS[0]), (be[2], HOSTS[1])):
    for c in stub:
        if E.get(c) is None: put(c, mat[h])
    put(pos, pblock(kind, True))
# O side: tick 0 = record slot 2 -> + DWO[2]
for (pos, kind, stub), h in ((bo[1], HOSTS[2]), (bo[2], HOSTS[3])):
    for c in stub:
        q = (c[0] + DWO[2], c[1], c[2])
        if E.get(q) is None: put(q, mat[h])
    put((pos[0] + DWO[2], pos[1], pos[2]), pblock(kind, True))
# record at its tick 4, minus A's and B's RBs, transformed
rp = os.path.join(HERE, 'rec_t4.flyer')
if not os.path.exists(rp):
    subprocess.run([os.path.join(ROOT, 'target', 'release', 'human-snapshot'), os.path.join(ROOT, 'flyers/bank/pl22/pull_twice_mmwmmw.flyer'), '4', rp, '22'], check=True)
Rf = Flyer.load(rp)
d_rbA = (6, 2, 4); d_rbB = (7, 4, 5)   # slot-0 record positions; at slot 2: A moved 2? use the design positions
from pt1 import base
d0, _ = base([])
rb_now = []
for b in ('A', 'B'):
    Bd = d0.bodies[b]
    for c, k in Bd.cells.items():
        if k[0] == 'R': rb_now.append(Bd.pos(c, 2))
for p in rb_now:
    assert Rf.get(p) is not None and Rf.get(p).kind == Kind.REDSTONE_BLOCK, ('rb not found', p, Rf.get(p))
    Rf.remove(p)
cells = list(Rf.blocks())
sw, sy, sz = g
for p, blk in cells:
    q = W(gyz(g, p))
    if blk.kind in (Kind.OBSERVER, Kind.PISTON, Kind.ROD):
        from dataclasses import replace
        blk = replace(blk, direction=gdir(blk.direction))
    put(q, blk)
for pos, members in Rf._piston_blocks.items():
    E.set_piston_blocks(W(gyz(g, pos)), [W(gyz(g, m)) for m in members])
E.push_limit = LIMIT
E.save(OUT)
print('saved', OUT, 'blocks', len(list(E.blocks())), '%.1fs' % (time.time() - T0))
