"""Unit L with separate power towers (idea 05:50): P1 (word of T1) carries the observers that fire T4's fire-4
stickies at slot 4 (P1 pulses 4, 5, 0, 1; offset vs T4 unique at 4), its image P4 (word of T4) fires T1's stickies.
The plates keep only their four contacts; T4 / T1 stay 3-cell towers.  Six bodies, four tower inputs.
python unitL4.py [budget]   env ULMAT4 (materials of P1/P4, default H), ULBOX4 (P4 box, slot-4 frame), others as unitL2."""
import sys, json, os, time
import unitL2 as U
from unitL2 import R, img, Design, B, mmwmmw, tower, route, add
MAT = dict(U.MAT); MAT.update({'P1': os.environ.get('ULMAT4', 'H'), 'P4': os.environ.get('ULMAT4', 'H')})
IMG = {'X': 'Y', 'Y': 'X', 'T4': 'T1', 'T1': 'T4', 'P4': 'P1', 'P1': 'P4'}
TIE0 = {'X': 0, 'Y': 0, 'T4': 1, 'T1': -1, 'P4': 1, 'P1': -1}
def tie(b, p): return (IMG[b], add(R(p), (TIE0[b], 0, 0)))
MIR = {0: 0, 1: 1, 2: 3, 3: 2, 4: 5, 5: 4}
WORDS = {'X': mmwmmw(0), 'Y': mmwmmw(0), 'T4': tower(4), 'T1': tower(1), 'P4': tower(4), 'P1': tower(1)}
def base(spec):
    d = Design()
    Bs = {k: B(d, k, w, MAT[k]) for k, w in WORDS.items()}
    for b, s, kind, cells in spec['cells']:
        ik = kind if isinstance(kind, str) else ('O', MIR[kind[1]])
        kind = kind if isinstance(kind, str) else ('O', kind[1])
        for c in cells:
            Bs[b].at(s, tuple(c), kind=kind)
            q, s2 = img(tuple(c), s); Bs[IMG[b]].at(s2, q, kind=ik)
    for name, st, f, pos, victim in spec['pistons']:
        d.piston(name, st, f, tuple(pos), victim)
        q, f2 = img(tuple(pos), f)
        d.piston(name + "'", st, f2, q, IMG[victim])
    return d
SPEC = json.loads(os.environ['ULSPEC']) if os.environ.get('ULSPEC') else {
    'cells': [
        ('T4', 4, 'G', [(0, 0, 2)]), ('T4', 4, 'R', [(1, 0, 2)]),
        ('X', 4, 'G', [(-3, 1, 2), (-3, 1, -2), (-3, 0, 1), (-3, 0, -3)]),
        ('P4', 1, ('O', 3), [(-2, 2, -2)]), ('P4', 1, ('O', 2), [(-2, -2, -2)]),
    ],
    'pistons': U.SPEC['pistons'],
}
BOX = {"X": [[-6, 1], [-2, 3], [-4, 4]], "T4": [[-3, 2], [-2, 2], [1, 5]], "P4": [[-1, 4], [-4, 4], [-5, 0]]}
BOX.update(json.loads(os.environ.get('ULBOX4', '{}')))
D4 = {'X': 2, 'Y': 2, 'T4': 4, 'T1': 2, 'P4': 4, 'P1': 2}
def boxes_of(BOX):
    boxes = {}
    for b, bx in BOX.items():
        (x0, x1), (y0, y1), (z0, z1) = bx
        boxes[b] = ((x0 - D4[b], x1 - D4[b]), (y0, y1), (z0, z1))
        c0 = tie(b, (x0 - D4[b], y0, z0)); c1 = tie(b, (x1 - D4[b], y1, z1))
        boxes[IMG[b]] = tuple((min(c0[1][i], c1[1][i]), max(c0[1][i], c1[1][i])) for i in range(3))
    return boxes
if __name__ == '__main__':
    t0 = time.time()
    d = base(SPEC); e = d.check()
    hard = [x for x in e if x[0] != 'no_carrier']
    print('base', len(e), 'errors,', len(hard), 'hard:', hard[:8])
    if hard: sys.exit()
    bud = float(sys.argv[1]) if len(sys.argv) > 1 else 4.0
    sol = route(d, boxes_of(BOX), budget=bud - (time.time() - t0), tie=tie, verbose=bool(os.environ.get('ULV')), conn=True,
                minload=bool(os.environ.get('ULMINLOAD')), hint=json.load(open(os.environ['ULHINT'])) if os.environ.get('ULHINT') else None,
                maxadd=int(os.environ['ULMAXADD']) if os.environ.get('ULMAXADD') else None)
    print('route', None if sol is None else {b: len(v) for b, v in sol.items()}, '%.1fs' % (time.time() - t0))
    if sol:
        for b, cs in sol.items():
            for c in cs: d.bodies[b].cells[c] = ('G',)
        e = d.check(); print(len(e), 'errors', e[:6]); d.report()
        json.dump({b: [list(c) for c in cs] for b, cs in sol.items()}, open(os.environ.get('ULOUT', 'unitL4_sol.json'), 'w'))
