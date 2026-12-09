"""6-ring of cross plates X0..X5 (class n mod 3), 2-fold: rot180 about the x axis + 3 slots maps X_n -> X_{n+3}
(materials alternate S/H, so the symmetry swaps them).  Carriers are the ring neighbours: E = X_{n-1}, C = X_{n+1}.
X0..X2 are given; X3..X5 are their images.  The router adds carrier pads (+ joins with connectivity), tied.
python r6.py SPEC.json [nocon|route] [budget]   env R6BOX = [mx, myz] margins, R6FIRST, R6MINLOAD, R6MAXADD, R6V
SPEC: {"bodies": [[cy, cz, x0, lanes], x3], lanes = [[Pa], [Pb], [Qa], [Qb]] unit (y,z) offsets}"""
import sys, os, json, time, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[5] / 'tools'))
from spacetime import Design, sx
from spacetime_route import route
from cross import victim, word
from split import plate
R = lambda p: (p[0], -p[1], -p[2])
def img(p, s): return (sx(R(p), -2), s - 3) if s >= 3 else (sx(R(p), 2), s + 3)
NAMES = ['X%d' % i for i in range(6)]
MAT = ['S', 'H', 'S', 'H', 'S', 'H']
def build(spec):
    d = Design()
    for n in range(3):
        cy, cz, x0, lanes = spec['bodies'][n]
        if spec.get('core') == 'split':
            plate(n, x0, d=d, name=NAMES[n], mat=MAT[n], off=(0, cy, cz), lanes=[tuple(l) for l in lanes])
        else:
            victim(n, x0, x0, x0, x0 + 2, d=d, name=NAMES[n], mat=MAT[n], off=(0, cy, cz), ps=0,
                   rbs=[(x0 - 1, 0, 0), (x0 + 3, 0, 0)], lanes=[tuple(l) for l in lanes])
    for n in range(3):
        a, b = NAMES[n], NAMES[n + 3]
        d.body(b, word(n), MAT[n + 3])
        for c, k in d.bodies[a].cells.items():
            d.bodies[b].cells[R(c)] = k if k[0] != 'O' else ('O', {0: 0, 1: 1, 2: 3, 3: 2, 4: 5, 5: 4}[k[1]])
    for p in list(d.pistons):
        q, f2 = img(p.pf, p.f)
        d.piston(p.name.replace(p.victim, NAMES[NAMES.index(p.victim) + 3]), p.sticky, f2, q, NAMES[NAMES.index(p.victim) + 3])
    return d
def tie(b, p):
    i = NAMES.index(b); return (NAMES[(i + 3) % 6], R(p))
def boxes(spec, m):
    out = {}
    for n in range(3):
        cy, cz, x0, lanes = spec['bodies'][n]
        out[NAMES[n]] = ((x0 - 4 - m[0], x0 + m[0]), (cy - m[1], cy + m[1]), (cz - m[1], cz + m[1]))
        bx = out[NAMES[n]]
        out[NAMES[n + 3]] = (bx[0], (-bx[1][1], -bx[1][0]), (-bx[2][1], -bx[2][0]))
    return out
if __name__ == '__main__':
    t0 = time.time()
    spec = json.load(open(sys.argv[1])); d = build(spec)
    e = d.check(); hard = [x for x in e if x[0] != 'no_carrier']
    print(len(e), 'errors;', len(hard), 'hard', hard[:10])
    if len(sys.argv) > 2 and not hard:
        m = json.loads(os.environ.get('R6BOX', '[2, 3]'))
        bx = boxes(spec, m)
        if os.environ.get('R6BOXES'):
            for k, v in json.loads(os.environ['R6BOXES']).items():
                bx[k] = v; i = NAMES.index(k); bx[NAMES[(i + 3) % 6]] = (v[0], (-v[1][1], -v[1][0]), (-v[2][1], -v[2][0]))
        cand = None
        if os.environ.get('R6PADS'):          # pad-only candidates: cells next to a moving piston while the body moves
            from spacetime import nb
            from spacetime_route import _key
            base = d.check(); bk = {_key(x) for x in base}
            need = {(x[2], x[1]) for x in base if x[0] == 'no_carrier'}
            cells = set()
            for p in d.pistons:
                for t in range(6):
                    if p.frozen(t): continue
                    for b, B in d.bodies.items():
                        if not B.word[t]: continue
                        for q in nb(p.P[t]) + [sx(p.P[t], -1)]: cells.add((b, sx(q, -B.D[t])))
            if sys.argv[2] == 'route':
                from spacetime_route import _box
                for b, bb in bx.items():
                    for c in _box(bb): cells.add((b, c))
            cand = {}
            for (b, c) in cells:
                if c in d.bodies[b].cells: continue
                b2, c2 = tie(b, c)
                if c2 in d.bodies[b2].cells: continue
                d.bodies[b].cells[c] = ('G',); d.bodies[b2].cells[c2] = ('G',)
                e = d.check()
                del d.bodies[b].cells[c]; del d.bodies[b2].cells[c2]
                if any(_key(x) not in bk for x in e): continue
                cand[(b, c)] = need - {(x[2], x[1]) for x in e if x[0] == 'no_carrier'}
            print('pad candidates', len(cand), '%.1fs' % (time.time() - t0))
            bx = {}
        sol = route(d, bx, cand=cand, budget=float(sys.argv[3]) - (time.time() - t0) - 0.3, verbose=bool(os.environ.get('R6V')), tie=tie,
                    conn=sys.argv[2] == 'route', minload=bool(os.environ.get('R6MINLOAD')), first=bool(os.environ.get('R6FIRST')),
                    maxadd=int(os.environ['R6MAXADD']) if os.environ.get('R6MAXADD') else None)
        print('route', None if sol is None else {b: len(v) for b, v in sol.items()}, '%.1fs' % (time.time() - t0))
        if sol:
            for b, cs in sol.items():
                for c in cs: d.bodies[b].cells[c] = ('G',)
            e = d.check(); print(len(e), 'errors', e[:6]); d.report()
            json.dump({b: [list(c) for c in cs] for b, cs in sol.items()}, open(os.environ.get('R6OUT', 'r6_sol.json'), 'w'))
