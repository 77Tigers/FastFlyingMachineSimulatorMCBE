"""Stub-free E clamp on a twin host: pusher and sticky each glued to an existing host glue cell (any free
neighbour), each powered by a plate RB that touches it only at the fire offset.  Writes free_HOST.pkl in the sq3
format (EC entries (h0, p, s, r, Ep, c1, c2, stub) are replaced by dicts with musts / rbs)."""
import sys, os, itertools, collections, time, pickle
t0 = time.time()
sys.path.insert(0, '.')
from gen import S, Twin, add, nb, X
host = sys.argv[1]
T = Twin(host); H0 = T.H0; fE, fO, DE, DO, DP = T.fE, T.fO, T.DE, T.DO, T.DP
H0s = set(H0); glue = [p for p in H0 if S[0][p] in (1, 2)]
FAR = -1000
OE = {t: {q: c for q, c in v.items() if q[1] > FAR // 2} for t, v in T.occ(FAR, FAR).items()}
# relative plate offset (plate frame = fE frame) vs host at slot t: DP[t]-DP[fE] - (DE[t]-DE[fE])
rel = [DP[t] - DP[fE] - (DE[t] - DE[fE]) for t in range(6)]
print('plate-host offsets', rel)
def ok_piston(q, st):
    """q = piston position at fE (world); checks over the cycle against E and host RBs."""
    for t in range(6):
        hE = {add(c, X, DE[t]): S[0][c] for c in H0}
        cells = [add(q, X, DE[t] - DE[fE])]
        if t == (fE + 1) % 6: cells.append(add(q, X, DE[t] - DE[fE] + (-1 if st else 1)))
        for c in cells:
            if c in OE[t] or c in hE: return False
            if any(OE[t].get(n) in (1, 2, 6, 7) for n in nb(c)): return False
            if any(hE.get(n) == 6 for n in nb(c)): return False
    return True
P = []; Sx = []
for g in glue:
    gf = add(g, X, DE[fE])
    for q in nb(gf):
        if q == add(gf, X, 1):   # pusher's base is at its -x side, so glue behind is fine; glue ahead of a pusher = its face
            pass
        if ok_piston(q, False) and (add(q, X, -1) != gf or os.environ.get("FRONT")) and add(q, X, 1) not in {add(c, X, DE[fE]) for c in H0}: P.append(q)
        if ok_piston(q, True) and add(q, X, 1) != gf and add(q, X, -1) not in {add(c, X, DE[fE]) for c in H0}: Sx.append(q)
P = sorted(set(P)); Sx = sorted(set(Sx))
print(len(P), 'pusher spots', P); print(len(Sx), 'sticky spots', Sx)
def plate_ok(m):
    for t in range(6):
        sh = DP[t] - DP[fE]; hE = {add(c, X, DE[t]) for c in H0}
        q = add(m, X, sh)
        if q in OE[t] or q in hE or any(n in OE[t] for n in nb(q)): return False
    return True
EC = []
for pp, ss in itertools.product(P, Sx):
    if pp == ss: continue
    c1 = add(pp, X, 1); c2 = add(ss, X, -3)
    # RB candidates: touch the piston at offset 0, not at any other offset in rel, not touching the other piston badly
    def rbs_for(pz, other):
        out = []
        for r in nb(pz):
            if r in (add(pz, X, 1), add(pz, X, -1)) and False: continue
            if r == add(pz, X, 1 if pz == pp else -1): continue     # face / arm side
            good = True
            for o in set(rel) - {0}:
                ro = add(r, X, o)
                if ro == pz or ro == other or any(n in (pz, other) for n in nb(ro)): good = False; break
            if good and plate_ok(r) and r not in (c1, c2): out.append(r)
        return out
    Rp = rbs_for(pp, ss); Rs = rbs_for(ss, pp)
    if not Rp or not Rs: continue
    if not (plate_ok(c1) and plate_ok(c2)): continue
    shared = [r for r in Rp if r in Rs]
    opts = [(r,) for r in shared] + [(a, b) for a in Rp[:3] for b in Rs[:3] if a != b]
    for rr in opts[:4]:
        EC.append(dict(Ep=[(pp, False), (ss, True)], c1=c1, c2=c2, rbs=list(rr), stub=[]))
print(len(EC), 'stub-free E clamps', '%.1fs' % (time.time() - t0))
for e in EC[:12]: print('  ', e['Ep'], 'rbs', e['rbs'])
pickle.dump(EC, open(f'free_{host}.pkl', 'wb'))
