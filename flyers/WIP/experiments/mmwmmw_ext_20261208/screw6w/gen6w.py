"""A 6-body ring of the wmwmmm class (R_k = rot(wmwmmm, k), all six phases; slot floor 4 riders, plan.py), routed with
the ptp pipeline (../ptp/gen2.py run: no-connectivity pads, then flow connectivity with load caps).

Body template (R_0 = wmwmmm moves at 1, 3, 4, 5; R_k fires everything k slots earlier):
  lane P: push-then-pull run fired at 3 (pusher at x0-1, sticky at x0+3, contact x0): moves 3 and 4;
  lane Q: pusher fired at 1 (push at 1, R_0 rests at 0) and sticky fired at 4 (pull at 5), contact x0;
  core column K (beside both lanes): RB at x0-1 (pushers) and RB at x0+3 (stickies), G G G between (CORE=full).
Symmetry: B_k = R_{k+3} is the rot180 image of A_k = R_k in (y, z) with time shift 3; with the same template and x0
the two are exact images in body-local coordinates, so gen2's tie (same local x, image y z) applies.
usage: python gen6w.py GEOM [R] [CAP]      (GEOM in GEOMS below; env as gen2.py: NEAR, EXT, LAZY, V, CORE)"""
import sys, os, pathlib
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'ptp'))
import gen2
from spacetime import Design

W0 = 'wmwmmm'
def word(k): return tuple(1 if W0[(t + k) % 6] == 'm' else 0 for t in range(6))
FIRES = dict(P=[(3, 'a', False), (3, 'b', True)], Q=[(1, 'a', False), (4, 'b', True)])

def build(geom, core=True):
    d = Design()
    for name, k, mat, P, Q, x0, K in geom:
        B = d.body(name, word(k), mat)
        for L in (P, Q): B.cells[(x0,) + L] = ('G',)
        for run, L in (('P', P), ('Q', Q)):
            for f0, ab, sticky in FIRES[run]:
                f = (f0 - k) % 6
                x = x0 + B.D[f] + (3 if sticky else -1)
                d.piston(f'{name}{run}{ab}', sticky, f, (x,) + L, name)
        if core:
            B.cells[(x0 - 1,) + K] = ('R',)
            # the front RB powers lane P's sticky (fired 3-k) only: it sits beside P, not beside Q (the Q sticky is at
            # +3 both before and at its fire slot, so an own RB beside Q would power it a slot early)
            K2 = (2 * P[0] - K[0], 2 * P[1] - K[1]) if os.environ.get('K2', 'opp') == 'opp' else (2 * P[0] - Q[0] + K[0] - P[0], 2 * P[1] - Q[1] + K[1] - P[1])
            sym = SYMG.get(id(geom))
            if sym:   # tight layouts: K2 beside P, off every lane / core, not beside own Q; B bodies take the image
                taken = {tuple(g[j]) for g in geom for j in (3, 4, 6)}
                if name[0] == 'A':
                    opts = [(P[0] + a, P[1] + b) for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))]
                    opts = [c for c in opts if c not in taken and abs(c[0] - Q[0]) + abs(c[1] - Q[1]) > 1]
                    opts.sort(key=lambda c: (c != K2, c))
                    K2 = K2S[name] = opts[0] if opts else K2
                else:
                    a = K2S.get('A' + name[1:])
                    if a: K2 = (sym[0] - a[0], sym[1] - a[1])
            B.cells[(x0 + 3,) + K2] = ('R',)
            if os.environ.get('CORE', 'full') == 'full':
                for dx in (0, 1, 2): B.cells[(x0 + dx,) + K] = ('G',)
    # the Q sticky of R_k (fired 4-k) gets its power from an RB on its ring predecessor R_k-1, which rests in the
    # slot before (so the block is beside the sticky at the fire slot only)
    order = [g[0] for g in sorted(geom, key=lambda g: g[1])]
    sym = SYMG.get(id(geom))
    for name, k, mat, P, Q, x0, K in sorted(geom, key=lambda g: g[0]):
        pred = order[(k - 1) % 6]; Bp = d.bodies[pred]
        if sym and name[0] == 'B':
            ia = 'A' + name[1:]; pa = order[(next(g[1] for g in geom if g[0] == ia) - 1) % 6]
            loc = CHOSEN[ia]; kp = int(pa[1]); dx = DXS(kp) if pa[0] == 'A' else -DXS(kp)
            Bp.cells[(loc[0] + dx, sym[0] - loc[1], sym[1] - loc[2])] = ('R',); continue
        p = next(pi for pi in d.pistons if pi.name == f'{name}Qb'); f = p.f; pos = p.P[f]
        gp = next(g for g in geom if g[0] == pred)
        cands = [(pos[0], pos[1] + dy, pos[2] + dz) for dy, dz in ((1, 0), (-1, 0), (0, 1), (0, -1))]
        cands = [c for c in cands if (c[1], c[2]) not in (P, Q, K, tuple(gp[3]), tuple(gp[4]), tuple(gp[6]))]
        cands.sort(key=lambda c: min(abs(c[1] - L[0]) + abs(c[2] - L[1]) for L in (gp[3], gp[4], gp[6])))
        best = None
        for c in cands:
            loc = (c[0] - Bp.D[f], c[1], c[2])
            if loc in Bp.cells: continue
            Bp.cells[loc] = ('R',)
            errs = [e for e in d.check() if e[0] not in ('no_carrier',) and not (e[0] == 'power' and e[2] in (f'{name}Qb',))]
            del Bp.cells[loc]
            if best is None or len(errs) < best[0]: best = (len(errs), loc)
        Bp.cells[best[1]] = ('R',); CHOSEN[name] = best[1]
    return d
CHOSEN, SYMG, K2S = {}, {}, {}
gen2.build = build
def cands_near(d, b, box, geom, rad):
    """candidates() restricted to cells within rad (y/z Chebyshev) of the body's own cells or its ring neighbours' lanes."""
    from spacetime_route import _key
    names = [g[0] for g in geom]
    keys = [c for c in d.bodies[b].cells]
    if gen2.os.environ.get('ALLLANES'):   # every body's lanes and core, any ring distance (the screw needs +-2 and 3)
        for g in geom: keys += [(0,) + tuple(g[3]), (0,) + tuple(g[4])]
    elif gen2.os.environ.get('RINGNB', '1') == '1':
        order = [g[0] for g in sorted(geom, key=lambda g: g[1])]   # ring order = word order
        i = order.index(b)
        for nbn in (order[i - 1], order[(i + 1) % len(order)]):
            g = next(x for x in geom if x[0] == nbn); keys += [(0,) + g[3], (0,) + g[4]]
    base = d.check(); basekeys = {_key(e) for e in base}
    need = {(e[2], e[1]) for e in base if e[0] == 'no_carrier'}
    body = d.bodies[b]; out = {}
    ereg = set()
    if gen2.os.environ.get('EREG'):   # E-role region: successor's lanes + core column and own free column, any distance
        gi = [g[0] for g in geom].index(b); me = geom[gi]; nx = geom[(gi + 1) % len(geom)]
        S = (me[3][0] + me[4][0] - me[6][0], me[3][1] + me[4][1] - me[6][1])
        ereg = {tuple(nx[3]), tuple(nx[4]), tuple(nx[6]), S}
    (x0, x1), (y0, y1), (z0, z1) = box
    for x in range(x0, x1 + 1):
        for y in range(y0, y1 + 1):
            for z in range(z0, z1 + 1):
                p = (x, y, z)
                if p in body.cells: continue
                if min(max(abs(y - k[1]), abs(z - k[2])) for k in keys) > rad: continue
                if OWNR and min(abs(y - k[1]) + abs(z - k[2]) for k in body.cells) > OWNR and (y, z) not in ereg: continue
                if NOSELF and any(not pi.frozen(t) and body.word[t] and sum(abs(u - v) for u, v in zip(pi.P[t], (x + body.D[t], y, z))) == 1
                                  for pi in d.pistons if pi.victim == b for t in range(6)): continue
                body.cells[p] = ('G',); e = d.check(); del body.cells[p]
                if any(_key(q) not in basekeys for q in e): continue
                out[(b, p)] = need - {(q[2], q[1]) for q in e if q[0] == 'no_carrier'}
    return out


OWNR, NOSELF, os = gen2.OWNR, gen2.NOSELF, gen2.os
def DXS(k):
    """x shift from A_k's body frame to its image B_k's (sigma: x -> x + 2, (y, z) -> image, t -> t + 3)"""
    return sum(1 for t in range(3) if W0[(t + k) % 6] == 'm') - 2
SHIFT = 3   # B_k is A_k's image three slots later: a need (piston, t) maps to (image piston, t + 3)
def run(geom, R=2, cap=20, m=1, T0=None, tag='g', sym=None, ext=3):
    """sym = (Sy, Sz): bodies 'B*' are rot180 images of 'A*' about (Sy/2, Sz/2); candidates of A bodies are mapped."""
    T0 = T0 or gen2.time.time()
    d = build(geom)
    e = d.check(); hard = gen2.collections.Counter(x[0] for x in e if x[0] != 'no_carrier')
    print('skeleton', dict(hard), [x for x in e if x[0] not in ('no_carrier',)][:4], flush=True)
    if hard: return None
    cand = {}; tie = None
    if sym:
        im = lambda c: (c[0], sym[0] - c[1], sym[1] - c[2])
        def tie(b, c):
            k = int(b[1]); dx = DXS(k) if b[0] == 'A' else -DXS(k)
            return (('B' if b[0] == 'A' else 'A') + b[1:], (c[0] + dx,) + im(c)[1:])
        pm = lambda nm: ('B' if nm[0] == 'A' else 'A') + nm[1:]
    cfile = gen2.pathlib.Path(f'{tag}_cand.pkl')
    CB = gen2.os.environ.get('CANDBODY')   # build the candidate cache one body per run (each run < 5 s)
    if cfile.exists():
        cand = gen2.pickle.load(open(cfile, 'rb')); T0 = gen2.time.time()   # cached: the routing run gets its own 5 s
    for b, B in ([] if cfile.exists() and not CB else d.bodies.items()):
        if sym and b[0] == 'B': continue
        if CB and b != CB: continue
        cs = list(B.cells)
        cs = cs if not gen2.os.environ.get('GBOX') else [c for BB in d.bodies.values() for c in BB.cells]
        bx = tuple((min(c[i] for c in cs) - (4 if i == 0 else ext), max(c[i] for c in cs) + (4 if i == 0 else ext)) for i in range(3))
        c0 = cands_near(d, b, bx, geom, int(gen2.os.environ.get('NEAR', 3))); cand.update(c0)
        if sym:
            for (bb, c), v in c0.items(): cand[tie(bb, c)] = {(pm(nm), (t + SHIFT) % 6) for nm, t in v}
    print('cand', len(cand), '%.1fs' % (gen2.time.time() - T0), flush=True)
    if not cfile.exists() or CB:
        gen2.pickle.dump(cand, open(cfile, 'wb')); print('candidates saved; run again to route'); return None
    sfile = gen2.pathlib.Path(f'{tag}_sol.pkl')
    if sfile.exists() and not gen2.os.environ.get('NOCON'):
        sol = gen2.pickle.load(open(sfile, 'rb')); T0 = gen2.time.time()   # carriers from an earlier run: connect only
    else:
        NCAP = int(gen2.os.environ.get('NCAP', 0))
        sol = gen2.route(d, {}, budget=float(gen2.os.environ.get('NBUD', 1.0)), conn=False, cand=cand, verbose=bool(gen2.os.environ.get('V')), tie=tie, minload=bool(gen2.os.environ.get('MINLOAD')), **({'maxload': NCAP} if NCAP else {}))
    if not sol: print('nocon infeasible', '%.1fs' % (gen2.time.time() - T0)); return None
    print('nocon', {b: len(v) for b, v in sol.items()}, len(cand), '%.1fs' % (gen2.time.time() - T0), flush=True)
    if gen2.os.environ.get('NOCON'):
        gen2.pickle.dump(d, open(f'{tag}_nocon.pkl', 'wb')); gen2.pickle.dump(sol, open(sfile, 'wb')); return d
    sub = {(b, c): v for (b, c), v in cand.items() if min(gen2.man(c, q) for q in list(sol[b]) + list(d.bodies[b].cells)) <= R}
    d = build(geom)
    sol2 = gen2.route(d, {}, budget=max(0.5, 4.8 - (gen2.time.time() - T0)), conn='lazy' if gen2.os.environ.get('LAZY') else True, cand=sub, caps={b: cap for b in d.bodies},
                 verbose=bool(gen2.os.environ.get('V')), hint=sol, tie=tie, minload=bool(gen2.os.environ.get('MINLOAD')),
                 **({'maxload': int(gen2.os.environ['CMAX'])} if gen2.os.environ.get('CMAX') else {}))
    print('route', sol2 and {k: len(v) for k, v in sol2.items()}, '%.1fs' % (gen2.time.time() - T0))
    if not sol2: return None
    print({b: len(B.cells) for b, B in d.bodies.items()}, gen2.collections.Counter(x[0] for x in d.check()), 'components', gen2.comps(d))
    L = d.loads(); print('max load', max(v[0] + v[1] for v in L.values()))
    gen2.pickle.dump(d, open(f'{tag}.pkl', 'wb'))
    return d



def grid6(p=3, a=1, b=1, core='up', xs=(0, 0, 0), s=1):
    """2x3 grid: A0 A1 A2 on top, their rot180 images B0 B1 B2 below (B_k = R_{k+3}); ring order A0 A1 A2 B0 B1 B2."""
    pos = {'A0': (0, 1), 'A1': (1, 1), 'A2': (2, 1)}
    mats = {'A0': 'S', 'A1': 'H', 'A2': 'S', 'B0': 'H', 'B1': 'S', 'B2': 'H'}
    Sy, Sz = 3 * p - 1, 2 * p - 1
    out = []
    for n, (gy, gz) in pos.items():
        k = int(n[1]); P = (gy * p + a, gz * p + b); Q = (P[0] + 1, P[1] + s)
        K = (P[0], P[1] + s) if core == 'up' else (P[0] + 1, P[1])
        im = lambda c: (Sy - c[0], Sz - c[1])
        out.append((n, k, mats[n], P, Q, xs[k], K))
        out.append(('B' + n[1], k + 3, mats['B' + n[1]], im(P), im(Q), xs[k] + DXS(k), im(K)))
    return out
GEOMS, SYMS = {}, {}
for p in (2, 3, 4):
    for core in ('up', 'right'):
        GEOMS[f'w6_{p}_{core}'] = grid6(p=p, core=core); SYMS[f'w6_{p}_{core}'] = (3 * p - 1, 2 * p - 1)
        for b in (0, 1):   # Q lane toward the other row
            GEOMS[f'w6d{b}_{p}_{core}'] = grid6(p=p, core=core, b=b + 1, s=-1); SYMS[f'w6d{b}_{p}_{core}'] = (3 * p - 1, 2 * p - 1)
def tight6(idx, rev=True, xs=(0, 0, 0)):
    """tight 6-ring idx of ../ptp/tightR_6.json (body i: P, Q, K, S; the successor's K touches the predecessor's S;
    bodies 3..5 = rot180 images of 0..2 about K0 + K3).  rev: body i gets word R_-i, so a body's *predecessor* in
    word order sits on its tight link (plan.py's 4-rider plans with partners {3, 4, 5} carry from predecessors)."""
    R = TIGHT[idx]
    Sy, Sz = R[0][2][0] + R[3][2][0], R[0][2][1] + R[3][2][1]
    out = []
    for i in range(3):
        P, Q, K, S = (tuple(c) for c in R[i])
        k = (-i) % 6 if rev else i
        im = lambda c: (Sy - c[0], Sz - c[1])
        out.append((f'A{k}', k, 'SH'[i % 2], P, Q, xs[i], K))
        out.append((f'B{k}', (k + 3) % 6, 'HS'[i % 2], im(P), im(Q), xs[i] + DXS(k), im(K)))
    return sorted(out), (Sy, Sz)   # A bodies first: B bodies take their K2 / power RB as images
import json
TIGHT = json.load(open(HERE.parent / 'ptp' / 'tightR_6.json'))
for i in range(200):
    for rev in (0, 1):
        GEOMS[f't6_{i}_{rev}'], SYMS[f't6_{i}_{rev}'] = tight6(i, bool(rev))
for g in GEOMS: SYMG[id(GEOMS[g])] = SYMS[g]

if __name__ == '__main__':
    g = sys.argv[1]; R = int(sys.argv[2]) if len(sys.argv) > 2 else 2
    cap = int(sys.argv[3]) if len(sys.argv) > 3 else 20
    run(GEOMS[g], R, cap, 1, tag=str(HERE / g), sym=SYMS.get(g), ext=int(os.environ.get('EXT', 3)))
