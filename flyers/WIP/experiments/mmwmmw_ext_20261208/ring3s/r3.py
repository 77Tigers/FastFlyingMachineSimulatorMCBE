"""Strict mmwmmw back: 3-plate push-then-pull ring (A class 0, B class 1, C class 2), each plate self-symmetric
under rot180 about the x-axis line through (y, z) = (0.5, 0.5) + 3 slots (+2 x).  Each run of victim k: pusher at
contact-1 and sticky at contact+3, both fired at the run's first slot (push, then pull).  Hand anchors, router joins.
python r3.py [cand|route BUDGET]   env R3SPEC (json overrides)"""
import sys, os, json, time, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[5] / 'tools'))
from spacetime import Design, add, sx
from spacetime_route import route, candidates
R = lambda p: (p[0], 1 - p[1], 1 - p[2])
def img(p, s):   # state(t + 3) = R(state(t)) + 2 x
    return (sx(R(p), -2), s - 3) if s >= 3 else (sx(R(p), 2), s + 3)
def word(c): return tuple(0 if t % 3 == c else 1 for t in range(6))
CLS = {'A': 0, 'B': 1, 'C': 2}
SPEC = {
    'mat': {'A': 'S', 'B': 'S', 'C': 'H'},
    # victim: pusher lane [y, z, contact x] and sticky lane [y, z, pulled-cell x] (victim slot-0 frame), P run
    'lanes': {'A': [[0, 0, 0], [0, 0, 0]], 'B': [[2, 0, 0], [2, 0, 0]], 'C': [[0, 2, 0], [0, 2, 0]]},
    'cells': [],        # (body, kind, slot-0 cell[, dir]) ; images added
}
SPEC.update(json.loads(os.environ.get('R3SPEC', '{}')))
def tie(b, p): return (b, R(p))
def build(spec=SPEC):
    d = Design()
    for b, k in CLS.items(): d.body(b, word(k), spec['mat'][b])
    def put(b, kind, c, dr=None):
        for q in (tuple(c), R(tuple(c))):
            if kind == 'G': d.glue(b, q)
            elif kind == 'R': d.rb(b, q)
            else: d.obs(b, q, dr if q == tuple(c) else {0: 0, 1: 1, 2: 3, 3: 2, 4: 5, 5: 4}[dr])
    for b, lanes in spec['lanes'].items():
        k = CLS[b]; f = k + 1
        for nm, st, dx, (y, z, x0) in (('p', False, -1, lanes[0]), ('s', True, 3, lanes[1])):
            put(b, 'G', (x0, y, z))
            pos = (x0 + k + dx, y, z)
            d.piston(b + nm, st, f, pos, b)
            q, f2 = img(pos, f); d.piston(b + nm.upper(), st, f2, q, b)
    for c in spec['cells']:
        put(c[0], c[1], c[2], c[3] if len(c) > 3 else None)
    return d
if __name__ == '__main__':
    d = build(); e = d.check()
    hard = [x for x in e if x[0] != 'no_carrier']
    print(len(e), 'errors;', len(hard), 'hard:'); [print(' ', x) for x in hard[:30]]
    nc = [x for x in e if x[0] == 'no_carrier']; print('no_carrier:', [(x[2], x[1]) for x in nc])
    if len(sys.argv) > 1 and sys.argv[1] == 'cand':
        box = json.loads(os.environ.get('R3BOX', '[[-6, 6], [-2, 3], [-2, 3]]'))
        for b in CLS:
            c = candidates(d, b, box)
            byp = {}
            for (bb, p), s in c.items():
                for it in s: byp.setdefault(it, []).append(p)
            print(b, {k: sorted(v) for k, v in sorted(byp.items())})
    if len(sys.argv) > 1 and sys.argv[1] == 'route':
        t0 = time.time()
        bx = json.loads(os.environ.get('R3BOX', '[[-6, 3], [-3, 6], [-5, 6]]'))
        boxes = json.loads(os.environ['R3BOXES']) if os.environ.get('R3BOXES') else {b: bx for b in CLS}
        sol = route(d, boxes, budget=float(sys.argv[2]) - (time.time() - t0) - 0.3, tie=tie, verbose=bool(os.environ.get('R3V')),
                    conn=not os.environ.get('R3NOCONN'), minload=bool(os.environ.get('R3MINLOAD')), first=bool(os.environ.get('R3FIRST')), maxadd=int(os.environ['R3MAXADD']) if os.environ.get('R3MAXADD') else None)
        print('route', None if sol is None else {b: len(v) for b, v in sol.items()}, '%.1fs' % (time.time() - t0))
        if sol:
            for b, cs in sol.items():
                for c in cs: d.bodies[b].cells[c] = ('G',)
            e = d.check(); print(len(e), 'errors', e[:6]); d.report()
            json.dump({b: [list(c) for c in cs] for b, cs in sol.items()}, open(os.environ.get('R3OUT', 'r3_sol.json'), 'w'))
