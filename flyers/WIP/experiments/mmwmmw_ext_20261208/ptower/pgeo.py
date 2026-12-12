"""Joint routing of the four power cells (+ host-material stubs) for an E placement I (pe.py) and an O placement
(Y2, Z2).  solve(I, Y2, Z2, hosts, order, cap) -> dict(g, W, be, bo) or None.
E hosts (B10 / B11 of E, word wwmmmm in the record frame) power S8 / S40; O hosts (images, word mmmwwm) power
S11 / S60.  Strict rules: nothing of the engines' cells or the record touches a stub; power cells touch only their
stub / host and the record (checked by the slot model in pt3)."""
import os, sys, pickle, collections
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from pe import OCC, OCCS, H, DE, REC, gyz, add, nbs, NB6, ENG, ENGN, HOST, ALLH, DW, d as RECD, P as RECP
# record item kinds per slot: pos -> 'S' / 'H' (glue material) or 'X' (piston, arm, RB, observer)
RECK = []
for _r in range(7):
    _o, _ = RECD.state(RECP, _r % 6)
    RECK.append({((p[0] + 4) if _r == 6 else p[0], p[1], p[2]): (RECD.bodies[it[1]].mat if it[0] == 'B' and it[2][0] == 'G' else 'X') for p, it in _o.items()})
HMAT = {'B10': 'S', 'B11': 'H'}
RELAX = os.environ.get('RELAX', '1') == '1'
XO = -2; DWO = [0, 1, 2, 3, 3, 3, 4]
SPE = {'S8': [((7, 0, 4), ('O', 2)), ((7, 1, 5), ('O', 5))], 'S40': [((9, 4, 4), ('R',)), ((8, 3, 4), ('R',)), ((8, 4, 3), ('R',))]}
SPO = {'S11': [((6, 3, 3), ('O', 3)), ((6, 2, 2), ('O', 4))], 'S60': [((7, 5, 6), ('R',)), ((7, 6, 5), ('R',)), ((8, 5, 5), ('R',))]}
RES = pickle.load(open(os.path.join(HERE, 'pe_res.pkl'), 'rb'))
HS = set(H['B10']) | set(H['B11'])
EALL = [ENG[r] | ALLH[r] for r in range(6)]; EALLN = [s | {q for p in s for q in nbs(p)} for s in EALL]


def route(src, ok, tgt, avoid, cap):
    dist = {c: 0 for c in src}; prev = {}; dq = collections.deque(src)
    while dq:
        c = dq.popleft()
        if tgt in nbs(c):
            out = []
            while c in prev: out.append(c); c = prev[c]
            return out
        if dist[c] >= cap: continue
        for q in nbs(c):
            if q in dist or q in avoid or not ok(q): continue
            dist[q] = dist[c] + 1; prev[q] = c; dq.append(q)
    return None


def solve(I, Y2, Z2, hosts=('B10', 'B10', 'B10', 'B10'), order='EO', cap=5):
    g, D = RES[I][1], RES[I][8]
    W = lambda p: (p[0] - D[0], p[1] - D[1], p[2] - D[2])
    recw = [{W(gyz(g, p)) for p in REC[r]} for r in range(6)]
    R = lambda p: (p[0], Y2 - p[1], Z2 - p[2])
    Oocc, Ohost = [], []
    for r in range(6):
        e = (r - 2) % 6; e3 = (e + 3) % 6; sh = (-4 if r < 2 else 0) + (4 if e + 3 >= 6 else 0) + XO
        Oocc.append({R((p[0] + sh, p[1], p[2])) for p in OCC[e3]})
        Ohost.append({R((p[0] + DE[e3] + sh, p[1], p[2])) for p in HS})
        if r == 0: OH0 = {hn: [R((p[0] + DE[e3] + sh, p[1], p[2])) for p in H[hn]] for hn in H}
    OoccN = [s | {q for p in s for q in nbs(p)} for s in Oocc]
    EST = [set() for _ in range(6)]
    # engine cell kinds per record slot: 'S' / 'H' glue, 'X' anything else; hosts as ('host', side, name, mat)
    KC = {1: 'S', 2: 'H'}
    def kind(cs): return KC[next(iter(cs))] if len(cs) == 1 and next(iter(cs)) in KC else 'X'
    ENGK = []
    for r in range(6):
        e = (r - 2) % 6; sh = -4 if r < 2 else 0; e3 = (e + 3) % 6; sh3 = sh + (4 if e + 3 >= 6 else 0) + XO
        k = {}
        for p, cs in OCCS[e].items(): k[(p[0] + sh, p[1], p[2])] = kind(cs)
        for p, cs in OCCS[e3].items(): k[R((p[0] + sh3, p[1], p[2]))] = kind(cs)
        for hn in H:
            for p in H[hn]:
                k[(p[0] + DE[e] + sh, p[1], p[2])] = ('E', hn, 'S' if hn == 'B10' else 'H')
                k[R((p[0] + DE[e3] + sh3, p[1], p[2]))] = ('O', hn, 'S' if hn == 'B10' else 'H')
        ENGK.append(k)
    def stub_ok(q, dw, sd, hn, mat):
        for r in range(6):
            w = (q[0] + dw[r], q[1], q[2])
            if w in ENGK[r] or w in recw[r] or w in EST[r]: return False
            for x in nbs(w):
                k = ENGK[r].get(x)
                if k is None: continue
                if isinstance(k, tuple):
                    if k[0] == sd and k[1] == hn: continue
                    if k[2] == mat: return False
                elif k == 'X' or k == mat: return False
        return True
    def ok_any(q, dw, bad):
        for r in range(6):
            w = (q[0] + dw[r], q[1], q[2])
            for s in bad:
                if w in s[r]: return False
        return True
    reck = [{W(gyz(g, p)): k for p, k in RECK[r].items()} for r in range(7)]
    def free_rec(q, dw, mat):
        for r in range(6):
            w = (q[0] + dw[r], q[1], q[2])
            if w in reck[r] or (w[0] + dw[r + 1] - dw[r], w[1], w[2]) in reck[r + 1]: return False
            for x in nbs(w):
                k = reck[r].get(x)
                if k is None: continue
                if not RELAX or k == 'X' or k == mat: return False
        return True
    okE = lambda q: ok_any(q, DW, (ENGN, ALLH, recw, EST, OoccN))
    okO = lambda q: ok_any(q, DWO, (OoccN, Ohost, EALLN, recw, EST))
    RE = os.environ.get('RELAXENG') == '1'
    def mk(ok, dw, mat, sd=None, hn=None):
        if RE: return lambda q: stub_ok(q, dw, sd, hn, mat) and free_rec(q, dw, mat)
        return lambda q: ok(q) and free_rec(q, dw, mat)
    def side(spots, names, hs, src_of, ok, free):
        best = None
        for a in spots[names[0]]:
            for b in spots[names[1]]:
                pa, pb = W(gyz(g, a[0])), W(gyz(g, b[0]))
                if not ok(pa) or not ok(pb): continue
                s1 = route(src_of(hs[0]), free(hs[0]), pa, {pa, pb}, cap)
                if s1 is None: continue
                s2 = route(src_of(hs[1]) + (s1 if hs[0] == hs[1] else []), free(hs[1]), pb, {pa, pb} | set(s1), cap)
                if s2 is None: continue
                per = collections.Counter(); per[hs[0]] += len(s1) + 1; per[hs[1]] += len(s2) + 1
                cost = max(per.values())
                if best is None or cost < best[0]: best = (cost, (pa, a[1], s1), (pb, b[1], s2))
        return best
    def mark(sd, dw):
        for pos, kind, stub in sd[1:]:
            for c in stub + [pos]:
                for r in range(6):
                    w = (c[0] + dw[r], c[1], c[2]); EST[r].add(w); EST[r].update(nbs(w))
    srcE = lambda h: list(HOST[h][0]); srcO = lambda h: list(OH0[h])
    if order == 'EO':
        be = side(SPE, ('S8', 'S40'), hosts[:2], srcE, okE, lambda h: mk(okE, DW, HMAT[h], 'E', h))
        if not be: return None
        mark(be, DW); bo = side(SPO, ('S11', 'S60'), hosts[2:], srcO, okO, lambda h: mk(okO, DWO, HMAT[h], 'O', h))
    else:
        bo = side(SPO, ('S11', 'S60'), hosts[2:], srcO, okO, lambda h: mk(okO, DWO, HMAT[h], 'O', h))
        if not bo: return None
        mark(bo, DWO); be = side(SPE, ('S8', 'S40'), hosts[:2], srcE, okE, lambda h: mk(okE, DW, HMAT[h], 'E', h))
    if not be or not bo: return None
    gdir = lambda k: NB6.index(gyz(g, NB6[k]))
    return dict(g=g, W=W, be=be, bo=bo, gdir=gdir, cost=max(be[0], bo[0]))


if __name__ == '__main__':
    import time, glob
    T0 = time.time()
    found = []
    pairs = []
    for f in glob.glob(os.path.join(HERE, 'po_*.pkl')):
        I = int(os.path.basename(f)[3:-4])
        for x in pickle.load(open(f, 'rb')):
            if len(x) == 5: pairs.append((x[0], I, x[3], x[4]))
    pairs.sort()
    print('pairs', len(pairs))
    st = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    for k, (_, I, Y2, Z2) in enumerate(pairs[st:]):
        if time.time() - T0 > 4.3: print('time cap at', st + k); break
        for hs in (('B10',) * 4, ('B11',) * 4, ('B10', 'B11', 'B10', 'B11'), ('B11', 'B10', 'B11', 'B10'), ('B10', 'B10', 'B11', 'B11'), ('B11', 'B11', 'B10', 'B10')):
            for order in ('EO', 'OE'):
                s = solve(I, Y2, Z2, hs, order)
                if s: found.append((s['cost'], I, Y2, Z2, hs, order))
    found.sort()
    for x in found[:15]: print(x)
    print(len(found), '%.1fs' % (time.time() - T0))
