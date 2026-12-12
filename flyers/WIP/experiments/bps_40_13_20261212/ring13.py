"""Literal 40/13 bps: a 26-body push-then-pull ring (tight links of bank/pl19/push_pull_mmwmmw_tight12), 13-tick
period, tools/ticktime.py model.  Body i runs word m.m...m.m.... from tick T_i = 2i (two strands: 26 links x 2 rt =
4 periods).  rot180-symmetric: body i+13 is body i's image (same timing, other material).  Geometry: side A (NA
bodies, tight12 side-0 orientation, step (2,1)), corner, side B (13-NA bodies, side-1 orientation), corner, images.
Lane L1 (fires at T_i, run T, T+2) is P on sides A/C and Q on B/D (as in tight12); lane L2 fires at T+6.
Contact offsets: own-frame bases b_{i+1} = b_i + t_i (t of the link), sum over the ring = 16 (closure).
API: geometry(NA), build(geom, ts, core), local(d, i, R) ..."""
import sys, pathlib, os
ROOT = pathlib.Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools'))
import ticktime as TT

T = 13; N = 26; WORD = [0, 2, 6, 8]

def r90(c, cen):
    cy2, cz2 = cen; Y, Z = 2 * c[0] - cy2, 2 * c[1] - cz2; Y, Z = -Z, Y
    return ((Y + cy2) // 2, (Z + cz2) // 2)

def geometry(NA=6, c1=None, c2=None):
    """list of 26 (P, Q, K, S, L1) ; L1 in 'PQ'.  c1 / c2: corner offsets (next side's first K - last S); default
    tight12's (0, 2) / (-2, 0), env CORNERS=y1,z1,y2,z2"""
    if c1 is None:
        v = [int(x) for x in os.environ.get('CORNERS', '0,2,-2,0').split(',')]; c1, c2 = tuple(v[:2]), tuple(v[2:])
    A0 = ((1, 1), (0, 2), (0, 1), (1, 2))                  # tight12 X0
    B0 = ((5, 7), (4, 6), (5, 6), (4, 7))                  # tight12 X3 (side 1 first body)
    stepA, stepB = (2, 1), (-1, 2)
    mv = lambda b, k, s: tuple((c[0] + k * s[0], c[1] + k * s[1]) for c in b)
    sideA = [mv(A0, k, stepA) for k in range(NA)]
    # corner as in tight12: side-1 first K = side-0 last S + (0, 2)
    lastS = sideA[-1][3]; off = (lastS[0] + c1[0] - B0[2][0], lastS[1] + c1[1] - B0[2][1])
    B1 = tuple((c[0] + off[0], c[1] + off[1]) for c in B0)
    sideB = [mv(B1, k, stepB) for k in range(13 - NA)]
    # next corner: side-2 first K = side-1 last S + (-2, 0); side 2 = rot180(side A) about centre c: K' = c - K
    lastS = sideB[-1][3]; K2 = (lastS[0] + c2[0], lastS[1] + c2[1])
    cen = (K2[0] + sideA[0][2][0], K2[1] + sideA[0][2][1])
    im = lambda c: (cen[0] - c[0], cen[1] - c[1])
    half = [x + ('P',) for x in sideA] + [x + ('Q',) for x in sideB]
    return half + [tuple(im(c) for c in x[:4]) + (x[4],) for x in half], cen

def down(tau):
    """own-word moves started in [0, tau) (tau any integer)"""
    q, r = divmod(tau, T)
    return 4 * q + sum(1 for m in WORD if m < r)

AMOVES = [4, 6, 8, 10]   # L1 run (after the long gap): arrives early, fired by the predecessor's observers
BMOVES = [4, 7, 9, 11]   # L2 run: the last carry lands at f+11, the body's own redstone block fires it at f+13
DIRV = {(1, 0): 2, (-1, 0): 3, (0, 1): 4, (0, -1): 5}       # (dy, dz) -> ticktime DIRS index

def build(geom, ts, core='obs', name=lambda i: f'X{i}', amoves=None):
    """ts: 26 link offsets t_i (body i -> i+1), sum 16.  Template (core='obs', from tools/hopper_ticks.py --near):
    contacts at x0 in P and Q joined by glue in S; L1 pusher / sticky fired by two observers of the predecessor in
    this body's core column K facing L1 (they pulse 2 rt after the predecessor's move at f-2); L2 pusher / sticky
    fired by this body's redstone blocks in the outer column of L2 (Lb + (Lb - K)), last carry at f-2."""
    assert sum(ts) == 16, sum(ts)
    d = TT.Design(T=T, cycle_dx=4)
    base = [0]
    for t in ts[:-1]: base.append(base[-1] + t)
    info = []; d.x0 = []
    for i, (P, Q, K, S, L1) in enumerate(geom):
        Ti = 2 * i; s = Ti % T
        word = [((t - s) % T) in WORD for t in range(T)]
        B = d.body(name(i), word, 'S' if i % 2 == 0 else 'H')
        Dg = lambda g, Ti=Ti: down(g - Ti) - down(-Ti)
        x0 = base[i] + down(-Ti); d.x0.append(x0)
        La, Lb = (P, Q) if L1 == 'P' else (Q, P)
        others = [c for j, g in enumerate(geom) if j != i for c in g[:3]]      # other bodies' lanes and cores
        adj = lambda c: sum(abs(c[0] - o[0]) + abs(c[1] - o[1]) <= 1 for o in others)
        Lo = min(((2 * Lb[0] - K[0], 2 * Lb[1] - K[1]), (Lb[0] - La[0] + K[0], Lb[1] - La[1] + K[1])), key=adj)
        for L in (P, Q): B.cells[(x0,) + L] = ('G',)
        if os.environ.get('SJOIN'): B.cells[(x0,) + S] = ('G',)
        B.cells[(x0 - 1,) + Lo] = ('R',); B.cells[(x0 + 3,) + Lo] = ('R',)
        for run, f, L, mvs in (('a', s, La, amoves or AMOVES), ('b', (s + 6) % T, Lb, BMOVES)):
            xf = x0 + Dg(f)
            d.piston(f'{name(i)}{run}p', False, f, (xf - 1,) + L, name(i), [(f + m) % T for m in mvs])
            d.piston(f'{name(i)}{run}s', True, f, (xf + 3,) + L, name(i), [(f + m) % T for m in mvs])
            if run == 'a': info.append((s, xf, K, La))
    for i, (s, xf, K, La) in enumerate(info):
        Z = d.bodies[name((i - 1) % len(info))]
        dirn = DIRV[(La[0] - K[0], La[1] - K[1])]
        for ax in (xf - 1, xf + 3):
            Z.cells[(ax - Z.D[s],) + K] = ('O', dirn)
    return d

if __name__ == '__main__':
    import collections
    NA = int(sys.argv[1]) if len(sys.argv) > 1 else 6
    geom, cen = geometry(NA)
    for x in geom: print(x)
