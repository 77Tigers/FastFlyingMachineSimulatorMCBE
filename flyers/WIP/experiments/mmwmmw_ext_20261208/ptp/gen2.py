"""Parametric push-then-pull mmwmmw rings (rider floor 4).  A geometry = list of bodies
(name, class r (rests r, r+3), material, P lane (y, z), Q lane (y, z), contact x0, core column (y, z)).
Each body gets: contacts at x0 on both lanes, pusher at x0-1 / sticky at x0+3 per run (Pa+Pb fire r+1, Qa+Qb r+4),
core column RB(x0-1) G G G RB(x0+3) in the core cell (powers both pushers / both stickies).  Then two-phase routing:
no-connectivity pads, candidates within R of them, flow connectivity with caps.
python gen2.py GEOM [R] [CAP] [MARGIN]       (GEOM = name in GEOMS)"""
import sys, os, time, collections, pickle, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / 'ptower'))
from pt1 import ROOT
from spacetime import Design, sx, nb, DIRS, add
sys.path.insert(0, str(ROOT / 'tools'))
from spacetime_route import route, candidates

def word(r): return tuple(0 if t % 3 == r else 1 for t in range(6))

GEOMS = {
    # pinwheel chain: V1's core = V0's second shared column, V2's lanes around V0's core
    'pin3': [('V0', 0, 'H', (0, 0), (1, 1), 0, (0, 1)),
             ('V1', 1, 'S', (2, 0), (1, -1), 0, (1, 0)),
             ('V2', 2, 'S', (-1, 1), (0, 2), 0, (-1, 2))],
}

def build(geom, core=True):
    d = Design()
    for name, r, mat, P, Q, x0, K in geom:
        B = d.body(name, word(r), mat)
        for L in (P, Q): B.cells[(x0,) + L] = ('G',)
        for run, f in (('P', r + 1), ('Q', r + 4)):
            f %= 6; L = P if run == 'P' else Q
            d.piston(f'{name}{run}a', False, f, (x0 + B.D[f] - 1,) + L, name)
            d.piston(f'{name}{run}b', True, f, (x0 + B.D[f] + 3,) + L, name)
        if core:
            B.cells[(x0 - 1,) + K] = ('R',); B.cells[(x0 + 3,) + K] = ('R',)
            if os.environ.get('RBS'):   # pushers' RB on the free column S = P + Q - K (glue at K@x0-1 joins K ext to the core)
                S = (P[0] + Q[0] - K[0], P[1] + Q[1] - K[1])
                B.cells[(x0 - 1,) + K] = ('G',); B.cells[(x0 - 1,) + S] = ('R',)
            if os.environ.get('CORE', 'full') == 'full':
                for dx in (0, 1, 2): B.cells[(x0 + dx,) + K] = ('G',)
    return d

def comps(d):
    out = {}
    for b, B in d.bodies.items():
        seen = set(); n = 0
        for c0 in B.cells:
            if c0 in seen: continue
            n += 1; st = [c0]; seen.add(c0)
            while st:
                c = st.pop()
                if B.cells[c][0] != 'G': continue
                for q in nb(c):
                    if q in B.cells and q not in seen: seen.add(q); st.append(q)
        out[b] = n
    return out

OWNR = int(os.environ.get('OWNR', 0))
NOSELF = bool(os.environ.get('NOSELF'))   # no candidate touches its own body's moving pistons (no self-carry riders)
def cands_near(d, b, box, geom, rad):
    """candidates() restricted to cells within rad (y/z Chebyshev) of the body's own cells or its ring neighbours' lanes."""
    from spacetime_route import _key
    names = [g[0] for g in geom]
    keys = [c for c in d.bodies[b].cells]
    if os.environ.get('RINGNB', '1') == '1':
        order = ['A0', 'A1', 'A2', 'B0', 'B1', 'B2'] if len(geom) == 6 and geom[0][0] == 'A0' else names
        i = order.index(b)
        for nbn in (order[i - 1], order[(i + 1) % len(order)]):
            g = next(x for x in geom if x[0] == nbn); keys += [(0,) + g[3], (0,) + g[4]]
    base = d.check(); basekeys = {_key(e) for e in base}
    need = {(e[2], e[1]) for e in base if e[0] == 'no_carrier'}
    body = d.bodies[b]; out = {}
    ereg = set()
    if os.environ.get('EREG'):   # E-role region: successor's lanes + core column and own free column, any distance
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

def man(a, b): return sum(abs(x - y) for x, y in zip(a, b))

def run(geom, R=2, cap=20, m=1, T0=None, tag='g', sym=None, ext=3):
    """sym = (Sy, Sz): bodies 'B*' are rot180 images of 'A*' about (Sy/2, Sz/2); candidates of A bodies are mapped."""
    T0 = T0 or time.time()
    d = build(geom)
    e = d.check(); hard = collections.Counter(x[0] for x in e if x[0] != 'no_carrier')
    print('skeleton', dict(hard), [x for x in e if x[0] not in ('no_carrier',)][:4], flush=True)
    if hard: return None
    cand = {}; tie = None
    if sym:
        im = lambda c: (c[0], sym[0] - c[1], sym[1] - c[2])
        tie = lambda b, c: (('B' if b[0] == 'A' else 'A') + b[1:], im(c))
        pm = lambda nm: ('B' if nm[0] == 'A' else 'A') + nm[1:]
    for b, B in d.bodies.items():
        if sym and b[0] == 'B': continue
        cs = list(B.cells)
        bx = tuple((min(c[i] for c in cs) - (4 if i == 0 else ext), max(c[i] for c in cs) + (4 if i == 0 else ext)) for i in range(3))
        c0 = cands_near(d, b, bx, geom, int(os.environ.get('NEAR', 3))); cand.update(c0)
        if sym:
            for (bb, c), v in c0.items(): cand[tie(bb, c)] = {(pm(nm), t) for nm, t in v}
    print('cand', len(cand), '%.1fs' % (time.time() - T0), flush=True)
    sol = route(d, {}, budget=1.0, conn=False, cand=cand, verbose=bool(os.environ.get('V')), tie=tie)
    if not sol: print('nocon infeasible', '%.1fs' % (time.time() - T0)); return None
    print('nocon', {b: len(v) for b, v in sol.items()}, len(cand), '%.1fs' % (time.time() - T0), flush=True)
    sub = {(b, c): v for (b, c), v in cand.items() if min(man(c, q) for q in list(sol[b]) + list(d.bodies[b].cells)) <= R}
    d = build(geom)
    sol2 = route(d, {}, budget=max(0.5, 4.8 - (time.time() - T0)), conn='lazy' if os.environ.get('LAZY') else True, cand=sub, caps={b: cap for b in d.bodies},
                 verbose=bool(os.environ.get('V')), hint=sol, tie=tie)
    print('route', sol2 and {k: len(v) for k, v in sol2.items()}, '%.1fs' % (time.time() - T0))
    if not sol2: return None
    print({b: len(B.cells) for b, B in d.bodies.items()}, collections.Counter(x[0] for x in d.check()), 'components', comps(d))
    L = d.loads(); print('max load', max(v[0] + v[1] for v in L.values()))
    pickle.dump(d, open(f'{tag}.pkl', 'wb'))
    return d

def grid6(p=3, a=1, b=1, core='up', xs=(0, 0, 0)):
    """2x3 grid 6-ring A0 A1 A2 / B2 B1 B0 (ring A0-A1-A2-B0-B1-B2, materials alternate), B_k = rot180 of A_k
    about the grid centre; lane pair P = cell origin + (a, b), Q = P + (1, 1); core = P + (0, 1) ('up') or P + (1, 0)."""
    pos = {'A0': (0, 1), 'A1': (1, 1), 'A2': (2, 1)}
    mats = {'A0': 'S', 'A1': 'H', 'A2': 'S', 'B0': 'H', 'B1': 'S', 'B2': 'H'}
    Sy, Sz = 3 * p - 1, 2 * p - 1
    out = []
    for n, (gy, gz) in pos.items():
        k = int(n[1]); P = (gy * p + a, gz * p + b); Q = (P[0] + 1, P[1] + 1)
        K = (P[0], P[1] + 1) if core == 'up' else (P[0] + 1, P[1])
        out.append((n, k, mats[n], P, Q, xs[k], K))
        im = lambda c: (Sy - c[0], Sz - c[1])
        out.append(('B' + n[1], k, mats['B' + n[1]], im(P), im(Q), xs[k], im(K)))
    return out
SYMS = {}
for p in (3, 4, 5):
    for core in ('up', 'right'):
        GEOMS[f'g6_{p}_{core}'] = grid6(p=p, core=core); SYMS[f'g6_{p}_{core}'] = (3 * p - 1, 2 * p - 1)

if __name__ == '__main__':
    g = sys.argv[1]; R = int(sys.argv[2]) if len(sys.argv) > 2 else 2
    cap = int(sys.argv[3]) if len(sys.argv) > 3 else 20; m = int(sys.argv[4]) if len(sys.argv) > 4 else 1
    run(GEOMS[g], R, cap, m, tag=g, sym=SYMS.get(g), ext=int(os.environ.get('EXT', 3)))
