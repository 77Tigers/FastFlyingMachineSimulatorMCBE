"""O side for an E-side placement from pe.py: python po.py I [STUBMAX]
O = E 6 ticks later, rot180 about (y = Y2/2, z = Z2/2), x + xo (xo = -2).  O's rear hosts (engine window 1,2 = record
3,4, word mmmwwm) power S11 (A's RB role, f0) and S60 (B's RB role, f5).  Anchor one spot on an O host cell (no
stub), BFS a stub (O host material) to the other; O must not touch E, the record or E's power cells."""
import sys, os, time, pickle, collections
T0 = time.time()
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from pe import OCC, H, DE, REC, gyz, add, nbs, NB6, ENG, ENGN, HOST, ALLH, DW
XO = -2
DWO = [0, 1, 2, 3, 3, 3, 4]      # mmmwwm
SPO = {'S11': [((6, 3, 3), 'O'), ((6, 2, 2), 'O')], 'S60': [((7, 5, 6), 'R'), ((7, 6, 5), 'R'), ((8, 5, 5), 'R')]}
res = pickle.load(open(os.path.join(HERE, 'pe_res.pkl'), 'rb'))
I = int(sys.argv[1]); STUBMAX = int(sys.argv[2]) if len(sys.argv) > 2 else 3
st, g, anchor, sp, kind, h, hc, n, D, (sp2, k2) = res[I]
W = lambda p: (p[0] - D[0], p[1] - D[1], p[2] - D[2])
recw = [{W(gyz(g, p)) for p in REC[r]} for r in range(6)]
recn = [s | {q for p in s for q in nbs(p)} for s in recw]
# E-side power cells (world, slot 0): anchor tgt and the other spot
eps = [W(gyz(g, sp)), W(gyz(g, sp2))]
epw = [{(p[0] + DW[r], p[1], p[2]) for p in eps} for r in range(6)]
HS = set(H['B10']) | set(H['B11'])
def o_raw(r):
    e = (r - 2) % 6; e3 = (e + 3) % 6; sh = (-4 if r < 2 else 0) + (4 if e + 3 >= 6 else 0) + XO
    return e3, sh
ORAW = []
for r in range(6):
    e3, sh = o_raw(r)
    ORAW.append(([(p[0] + sh, p[1], p[2]) for p in OCC[e3]], [(p[0] + DE[e3] + sh, p[1], p[2]) for p in HS], sh, e3))
Eall = [ENG[r] | ALLH[r] for r in range(6)]
EallN = [s | {q for p in s for q in nbs(p)} for s in Eall]
feas = {}
out = []
spots = {nm: [(W(gyz(g, p)), k) for p, k in SPO[nm]] for nm in SPO}
cands = set()
for nm in spots:
    for s0, _ in spots[nm]:
        for hc0 in HS:
            for dy in range(-5, 6):
                for dz in range(-5, 6):
                    if abs(dy) + abs(dz) <= 5: cands.add((s0[1] + hc0[1] + dy, s0[2] + hc0[2] + dz))
print('cands', len(cands))
for (Y2, Z2) in sorted(cands):
    if time.time() - T0 > 4.5: print('time cap'); break
    bad = False
    for r in range(6):
        occ, hst, _, _ = ORAW[r]
        for p in occ + hst:
            q = (p[0], Y2 - p[1], Z2 - p[2])
            if q in EallN[r] or q in recn[r] or q in epw[r]: bad = True; break
        if bad: break
    if bad: continue
    R = lambda p: (p[0], Y2 - p[1], Z2 - p[2])
    Oocc = [{R(p) for p in ORAW[r][0]} for r in range(6)]
    Ohost = [{R(p) for p in ORAW[r][1]} for r in range(6)]
    OoccN = [s | {q for p in s for q in nbs(p)} for s in Oocc]
    def okcell(q, dw):
        for r in range(6):
            w = (q[0] + dw[r], q[1], q[2])
            if w in OoccN[r] or w in Ohost[r] or w in EallN[r] or w in recw[r] or w in epw[r]: return False
        return True
    def free(q):
        if not okcell(q, DWO): return False
        return all(x not in recw[r] for r in range(6) for x in nbs((q[0] + DWO[r], q[1], q[2])))
    src = list(Ohost[0]); dist = {c: 0 for c in src}; dq = collections.deque(src)
    while dq:
        c = dq.popleft()
        if dist[c] >= STUBMAX: continue
        for q in nbs(c):
            if q in dist or not free(q): continue
            dist[q] = dist[c] + 1; dq.append(q)
    got = {}
    for nm in spots:
        for s0, k in spots[nm]:
            if not okcell(s0, DWO): continue
            dd = min([dist[c] for c in nbs(s0) if c in dist], default=None)
            if dd is not None and (nm not in got or dd < got[nm][0]): got[nm] = (dd, s0, k)
    if len(got) == 2: out.append((got['S11'][0] + got['S60'][0], Y2, Z2, got))
print('E placement', res[I][:2], 'O placements', len(out), '%.1fs' % (time.time() - T0))
out.sort(key=lambda x: x[0])
for x in out[:6]: print(x)
pickle.dump(out, open(os.path.join(HERE, f'po_{I}.pkl'), 'wb'))
