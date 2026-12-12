"""Sheet bodies for the six-phase wmwmmm screw, 1D (x only): body R_k is one yz sheet at local x = 0, at world
x = s_k + D_k[t] at the start of slot t; every lane pierces the sheets, and a sheet may have a cell beside a lane
(touch) or a hole.  A touch is allowed unless the sheet moves in the fire slot f and that slot starts with the piston at
its level (the checker's fire-slot rule; at f + 1 the piston is extended and cannot be dragged); it then carries the piston in every slot that starts at its level and in which
both move.  Bodies in different sheets never meet in yz, so the planar obstruction (NOTES ~01:25) is gone.
Pistons: R_0's template (push or pull per move) shifted -k slots for R_k; pusher at contact - 1, sticky at +3 at f.
Screw symmetry fixes s_3..s_5 from s_0..s_2 (sigma: x + 2, t + 3).
usage: python sheet1d.py [RANGE]   -> best (max riders, touches) per template"""
import itertools, sys
W0 = 'wmwmmm'
def word(k): return [1 if W0[(t + k) % 6] == 'm' else 0 for t in range(6)]
WD = [word(k) for k in range(6)]
D = [[sum(w[:t]) for t in range(7)] for w in WD]
def ptrack(f, x_f):
    """x of a piston fired at f (frozen f, f+1) at the start of slots 0..6"""
    mv = lambda t: 0 if t % 6 in (f, (f + 1) % 6) else 1
    g = {f: x_f}
    for t in range(f + 1, 7): g[t] = g[t - 1] + mv(t - 1)
    for t in range(f - 1, -1, -1): g[t] = g[t + 1] - mv(t)
    return [g[t] for t in range(7)], [mv(t) for t in range(6)]
TEMPL = {}
for c1, c3 in itertools.product(('push', 'pull'), repeat=2):
    TEMPL[f'{c1}1-{c3}3'] = [(1, c1), (3, c3), (4, 'pull'), (5, 'pull')]
def evaluate(s, tmpl):
    pist = []
    for j in range(6):
        for t, kind in tmpl:
            f = (t - j) % 6 if kind == 'push' else (t - 1 - j) % 6
            xf = s[j] + D[j][f] + (-1 if kind == 'push' else 3)
            pist.append((j, kind, f, *ptrack(f, xf)))
    riders = [[0] * 6 for _ in range(6)]; touches = []
    for pi, (j, kind, f, xs, mv) in enumerate(pist):
        cov = set()
        for k in range(6):
            lev = [s[k] + D[k][t] for t in range(6)]
            meet = [t for t in range(6) if lev[t] == xs[t]]
            if not meet: continue
            if f in meet and WD[k][f] and not (kind == 'push' and k == j): continue   # fire-slot rule (checker): hole
            car = [t for t in meet if WD[k][t] and mv[t]]
            if not car: continue
            touches.append((pi, k, car)); cov |= set(car)
            for t in car: riders[k][t] += 1
        if cov != {t for t in range(6) if mv[t]}: return None
    return max(max(r) for r in riders), len(touches), riders, touches, pist
R = int(sys.argv[1]) if len(sys.argv) > 1 else 4
for name, tmpl in TEMPL.items():
    best = None
    for s0, s1, s2 in itertools.product(range(-R, R + 1), repeat=3):
        if s0: continue
        s = [s0, s1, s2] + [0, 0, 0]
        for k in range(3): s[k + 3] = s[k] + 2 - D[k + 3][3] + D[k][0]   # R_k+3 at t+3 = R_k at t, x + 2
        r = evaluate(s, tmpl)
        if r and (best is None or r[:2] < best[0][:2]): best = (r, s)
    if best: print(name, 'max riders', best[0][0], 'touches', best[0][1], 's', best[1], 'riders', best[0][2])
    else: print(name, 'no sheet layout')
