"""Unit L with tower observers instead of plate RBs (idea 2026-12-09 ~05:50): T1 pulses at 4, 5, 0, 1 with offsets
(T1 - T4) -2, -1, 0, 0, so an observer on T1 facing T4's glue cell beside both fire-4 stickies hard-powers them at
slot 4 only; its image (observer on T4) powers T1's fire-1 stickies.  The plates lose their two RBs each.
python unitL3.py [budget]   (env: as unitL2.py; ULOBS = 'z+' (observer at (0,0,1) facing +z) or 'z-' ((0,0,3) facing -z))"""
import sys, json, os, time
import unitL2 as U
from unitL2 import R, IMG, img, tie, Design, B, mmwmmw, tower, route, MAT
MIR = {0: 0, 1: 1, 2: 3, 3: 2, 4: 5, 5: 4}     # R = (x, -y, -z) on DIRS indices

def base(spec):
    d = Design()
    words = {'X': mmwmmw(0), 'Y': mmwmmw(0), 'T4': tower(4), 'T1': tower(1)}
    Bs = {k: B(d, k, w, MAT[k]) for k, w in words.items()}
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

OBS = os.environ.get('ULOBS', 'z-')
SPEC = json.loads(os.environ['ULSPEC']) if os.environ.get('ULSPEC') else {
    'cells': [
        ('T4', 4, 'G', [(0, 0, 2)]), ('T4', 4, 'R', [(1, 0, 2)]),
        ('X', 4, 'G', [(-3, 1, 2), (-3, 1, -2), (-3, 0, 1), (-3, 0, -3)]),
        ('T1', 4, ('O', 5), [(0, 0, 3)]) if OBS == 'z-' else ('T1', 4, ('O', 4), [(0, 0, 1)]),
    ],
    'pistons': U.SPEC['pistons'],
}
BOX = json.loads(os.environ.get('ULBOX', '{"X": [[-6, 1], [-2, 3], [-4, 4]], "T4": [[-3, 2], [-2, 2], [-4, 5]]}'))

if __name__ == '__main__':
    t0 = time.time()
    d = base(SPEC)
    e = d.check()
    hard = [x for x in e if x[0] != 'no_carrier']
    print('base', len(e), 'errors,', len(hard), 'hard:', hard[:8])
    if os.environ.get('ULSHOW'): print(sorted({x[0] for x in e}), [x for x in e if x[0] == 'no_carrier'][:20])
    if hard: sys.exit()
    D4 = {'X': 2, 'Y': 2, 'T4': 4, 'T1': 2}
    boxes = {}
    for b, bx in BOX.items():
        (x0, x1), (y0, y1), (z0, z1) = bx
        boxes[b] = ((x0 - D4[b], x1 - D4[b]), (y0, y1), (z0, z1))
        ib = IMG[b]
        c0 = tie(b, (x0 - D4[b], y0, z0)); c1 = tie(b, (x1 - D4[b], y1, z1))
        boxes[ib] = tuple((min(c0[1][i], c1[1][i]), max(c0[1][i], c1[1][i])) for i in range(3))
    bud = float(sys.argv[1]) if len(sys.argv) > 1 else 4.0
    sol = route(d, boxes, budget=bud - (time.time() - t0), tie=tie, verbose=bool(os.environ.get('ULV')), conn=True,
                minload=bool(os.environ.get('ULMINLOAD')), hint=json.load(open(os.environ['ULHINT'])) if os.environ.get('ULHINT') else None,
                maxadd=int(os.environ['ULMAXADD']) if os.environ.get('ULMAXADD') else None)
    print('route', None if sol is None else {b: len(v) for b, v in sol.items()}, '%.1fs' % (time.time() - t0))
    if sol:
        for b, cs in sol.items():
            for c in cs: d.bodies[b].cells[c] = ('G',)
        e = d.check(); print(len(e), 'errors', e[:6]); d.report()
        json.dump({b: [list(c) for c in cs] for b, cs in sol.items()}, open(os.environ.get('ULOUT', 'unitL3_sol.json'), 'w'))
