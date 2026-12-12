"""Unit L, routed: anchors by hand (unitL.py's mechanism), glue by tools/spacetime_route.py with the 2-fold tie.
A tower that carries a hopper at slot r+3 always touches the victim's pulled cell at slot r, so the towers (honey)
must differ in material from both plates (slime; X and Y then must never touch).
python unitL2.py [budget]  -> prints errors / loads, writes unitL2_sol.json"""
import sys, json, os, time
sys.path.insert(0, '../../../../../tools')
from geo import *
from spacetime_route import route
R = lambda p: (p[0], -p[1], -p[2])
MAT = json.loads(os.environ.get('ULMAT', '{"X": "S", "Y": "S", "T4": "H", "T1": "H"}'))
IMG = {'X': 'Y', 'Y': 'X', 'T4': 'T1', 'T1': 'T4'}

def img(p, s):   # state(t + 3) = R(state(t)) + 2 x, frames of cycle 0
    return (add(R(p), (-2, 0, 0)), s - 3) if s >= 3 else (add(R(p), (2, 0, 0)), s + 3)
# slot-0-frame image per body (derived from img and the words): X->Y: R(p); T4->T1: R(p)+1x; T1->T4: R(p)-1x
TIE0 = {'X': 0, 'Y': 0, 'T4': 1, 'T1': -1}
def tie(b, p): return (IMG[b], add(R(p), (TIE0[b], 0, 0)))

def base(spec):
    d = Design()
    words = {'X': mmwmmw(0), 'Y': mmwmmw(0), 'T4': tower(4), 'T1': tower(1)}
    Bs = {k: B(d, k, w, MAT[k]) for k, w in words.items()}
    for b, s, kind, cells in spec['cells']:
        for c in cells:
            Bs[b].at(s, tuple(c), kind=kind)
            q, s2 = img(tuple(c), s); Bs[IMG[b]].at(s2, q, kind=kind)
    for name, st, f, pos, victim in spec['pistons']:
        d.piston(name, st, f, tuple(pos), victim)
        q, f2 = img(tuple(pos), f)
        d.piston(name + "'", st, f2, q, IMG[victim])
    return d

SPEC = json.loads(os.environ['ULSPEC']) if os.environ.get('ULSPEC') else {
    'cells': [
        ('T4', 4, 'G', [(0, 0, 2)]), ('T4', 4, 'R', [(1, 0, 2)]),
        ('X', 4, 'G', [(-3, 1, 2), (-3, 1, -2), (-3, 0, 1), (-3, 0, -3)]),
        ('X', 4, 'R', [(0, 2, 2), (0, 1, -3)]),   # sX4 power at slot 4; sX1 power (slot 1, = +2 x at slot 4)
    ],
    'pistons': [
        ('sX4', True, 4, (0, 1, 2), 'X'), ('sY4', True, 4, (0, -1, 2), 'Y'),
        ('hX0', True, 0, (-3, 0, 3), 'Y'),     # T4-local (1, 0, 3) at slot 0; T4 RB (1, 0, 2) powers both f0 hoppers
        ('hY0', True, 0, (-3, 0, 1), 'X'),
    ],
}
BOX = json.loads(os.environ.get('ULBOX', '{"X": [[-6, 1], [-2, 3], [-4, 4]], "T4": [[-3, 2], [-2, 2], [1, 5]]}'))

if __name__ == '__main__':
    t0 = time.time()
    d = base(SPEC)
    e = d.check()
    hard = [x for x in e if x[0] != 'no_carrier']
    print('base', len(e), 'errors,', len(hard), 'hard:', hard[:8])
    if hard: sys.exit()
    # boxes are given in the slot-4 world frame; convert to slot-0 frames and add the images
    D4 = {'X': 2, 'Y': 2, 'T4': 4, 'T1': 2}
    boxes = {}
    for b, bx in BOX.items():
        (x0, x1), (y0, y1), (z0, z1) = bx
        boxes[b] = ((x0 - D4[b], x1 - D4[b]), (y0, y1), (z0, z1))
        ib = IMG[b]
        c0 = tie(b, (x0 - D4[b], y0, z0)); c1 = tie(b, (x1 - D4[b], y1, z1))
        boxes[ib] = tuple((min(c0[1][i], c1[1][i]), max(c0[1][i], c1[1][i])) for i in range(3))
    bud = float(sys.argv[1]) if len(sys.argv) > 1 else 4.0
    sol = route(d, boxes, budget=bud - (time.time() - t0), tie=tie, verbose=bool(os.environ.get('ULV')), conn=os.environ.get('ULCONN', 'lazy') if os.environ.get('ULCONN', 'lazy') == 'lazy' else True, first=bool(os.environ.get('ULFIRST')), caps=json.loads(os.environ['ULCAP']) if os.environ.get('ULCAP') else None, minload=bool(os.environ.get('ULMINLOAD')), hint=json.load(open(os.environ['ULHINT'])) if os.environ.get('ULHINT') else None, maxadd=int(os.environ['ULMAXADD']) if os.environ.get('ULMAXADD') else None)
    print('route', None if sol is None else {b: len(v) for b, v in sol.items()}, '%.1fs' % (time.time() - t0))
    if sol:
        for b, cs in sol.items():
            for c in cs: d.bodies[b].cells[c] = ('G',)
        e = d.check(); print(len(e), 'errors', e[:6]); d.report()
        json.dump({b: [list(c) for c in cs] for b, cs in sol.items()}, open(os.environ.get('ULOUT', 'unitL2_sol.json'), 'w'))
