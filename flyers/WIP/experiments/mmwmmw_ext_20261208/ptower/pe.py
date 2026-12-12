"""Power towers from the twin engines' rear hosts for the PL22 record (E side).  Record phase: record slot r =
engine slot r - 2 (k = 2), so E's rear hosts B10 / B11 (engine window 4,5) rest at record slots 0,1 (word wwmmmm)
and power S8 (A's RB role, f3) and S40 (B's RB role, f2); O's hosts (window 1,2 -> record 3,4) power S11 and S60.
python pe.py [STUBMAX]  -> E-side placements: record yz-symmetry g, offset, anchor spot (no stub), stub for the other.
Rules (strict): record cells never in / beside an engine cell or host glue; power cells beside their host glue and
their piston only."""
import sys, os, time, pickle, itertools, collections
T0 = time.time()
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'twin')); sys.path.insert(0, HERE)
CACHE = os.path.join(HERE, 'eng_occ.pkl')
NB6 = ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))
def add(a, b): return (a[0] + b[0], a[1] + b[1], a[2] + b[2])
def nbs(p): return [add(p, d) for d in NB6]

if not os.path.exists(CACHE):
    cwd = os.getcwd(); os.chdir(os.path.join(HERE, '..', 'twin'))
    from gen import S, hostcells, Twin
    H = {h: hostcells(h) for h in ('B10', 'B11')}
    hs = set(H['B10']) | set(H['B11'])
    DE = Twin('B11').DE; DXh = Twin('B11').DX
    occ = collections.defaultdict(dict); occs = collections.defaultdict(lambda: collections.defaultdict(set))
    for t in range(24, 300, 2):
        k = t // 12; s = (t % 12) // 2
        moved = {(p[0] + DXh[t], p[1], p[2]) for p in hs}
        for p, c in S[t].items():
            if p not in moved:
                occ[s][(p[0] - 4 * k, p[1], p[2])] = c; occs[s][(p[0] - 4 * k, p[1], p[2])].add(c)
    mats = {p: S[0][p] for p in hs}
    pickle.dump(dict(occ=dict(occ), occs={k: {p: frozenset(v) for p, v in d_.items()} for k, d_ in occs.items()}, H=H, DE=DE, mats=mats), open(CACHE, 'wb'))
    os.chdir(cwd)
    print('cached engine occupancy', '%.1fs' % (time.time() - T0)); sys.exit()

E = pickle.load(open(CACHE, 'rb')); OCC, H, DE = E['occ'], E['H'], E['DE']; OCCS = E['occs']
from pt1 import base
d, _ = base(['A:R', 'B:R'])
P = d.instantiate()
REC = []
for r in range(6):
    o, _ = d.state(P, r); REC.append(set(o))
SYMS = [(sw, sy, sz) for sw in (0, 1) for sy in (1, -1) for sz in (1, -1)]
def gyz(g, p):
    sw, sy, sz = g; y, z = (p[2], p[1]) if sw else (p[1], p[2]); return (p[0], sy * y, sz * z)
DW = [0, 0, 0, 1, 2, 3, 4]        # wwmmmm (record frame): position offset at slot starts 0..6
# spots: (name, pos at record slot 0, kind) from pt3 (tower words)
SPE = {'S8': [((7, 0, 4), 'O'), ((7, 1, 5), 'O'), ((7, 0, 4), 'R'), ((8, 1, 4), 'R'), ((7, 1, 5), 'R')][:2],
       'S40': [((9, 4, 4), 'R'), ((8, 3, 4), 'R'), ((8, 4, 3), 'R')]}
def eng_r(r):
    e = (r - 2) % 6; sh = -4 if r < 2 else 0
    return {(p[0] + sh, p[1], p[2]) for p in OCC[e]}
def host_r(h, r):
    e = (r - 2) % 6; sh = -4 if r < 2 else 0
    return [(p[0] + DE[e] + sh, p[1], p[2]) for p in H[h]]
ENG = [eng_r(r) for r in range(6)]; ENGN = [set(q for p in s for q in nbs(p)) | s for s in ENG]
HOST = {h: [host_r(h, r) for r in range(6)] for h in H}
ALLH = [set(HOST['B10'][r]) | set(HOST['B11'][r]) for r in range(6)]
if __name__ == '__main__':
    STUBMAX = int(sys.argv[1]) if len(sys.argv) > 1 else 3
    res = []
    for g in SYMS:
        rec = [{gyz(g, p) for p in REC[r]} for r in range(6)]
        for anchor, other in (('S8', 'S40'), ('S40', 'S8')):
            for (sp, kind) in SPE[anchor]:
                s0 = gyz(g, sp)
                for h in H:
                    for hc in HOST[h][0]:
                        for n in NB6:
                            tgt = add(hc, n)
                            if tgt in ALLH[0]: continue
                            D = (s0[0] - tgt[0], s0[1] - tgt[1], s0[2] - tgt[2])   # record shift: world = g(rec) - D
                            bad = False
                            for r in range(6):
                                for p in rec[r]:
                                    w = (p[0] - D[0], p[1] - D[1], p[2] - D[2])
                                    if w in ENGN[r] or w in ALLH[r] or any(q in ALLH[r] for q in nbs(w)): bad = True; break
                                if bad: break
                                pc = (tgt[0] + DW[r], tgt[1], tgt[2])
                                if pc in ENGN[r]: bad = True; break
                            if bad: continue
                            # stub BFS for the other spot, host frame (slot-0 positions of host-attached cells)
                            recw = [{(p[0] - D[0], p[1] - D[1], p[2] - D[2]) for p in rec[r]} for r in range(6)]
                            def free(q):
                                for r in range(6):
                                    w = (q[0] + DW[r], q[1], q[2])
                                    if w in ENGN[r] or w in ALLH[r]: return False
                                    if w in recw[r] or any(x in recw[r] for x in nbs(w)): return False
                                return True
                            best = None
                            for (sp2, k2) in SPE[other]:
                                t2 = gyz(g, sp2); t2 = (t2[0] - D[0], t2[1] - D[1], t2[2] - D[2])
                                okp = all((t2[0] + DW[r], t2[1], t2[2]) not in ENGN[r] and (t2[0] + DW[r], t2[1], t2[2]) not in ALLH[r] for r in range(6))
                                if not okp: continue
                                # BFS from host glue (both hosts) to a cell beside t2
                                src = [c for hh in H for c in HOST[hh][0]]
                                dist = {c: 0 for c in src}; dq = collections.deque(src)
                                while dq:
                                    c = dq.popleft()
                                    if t2 in nbs(c):
                                        if best is None or dist[c] < best[0]: best = (dist[c], sp2, k2)
                                        break
                                    if dist[c] >= STUBMAX: continue
                                    for q in nbs(c):
                                        if q in dist or q == tgt or q == t2: continue
                                        if not free(q): continue
                                        dist[q] = dist[c] + 1; dq.append(q)
                            if best: res.append((best[0], g, anchor, sp, kind, h, hc, n, D, best[1:]))
                    if time.time() - T0 > 4.5: break
    print('placements with both E spots', len(res), '%.1fs' % (time.time() - T0))
    res.sort(key=lambda x: x[0])
    for x in res[:15]: print(x)
    pickle.dump(res, open(os.path.join(HERE, 'pe_res.pkl'), 'wb'))
