"""Power towers for the PL22 record: take the RB / observer off record bodies and look for one-cell power sources on
separate bodies with any 4-move word (front towers).  Slot model only (tools/spacetime.py), every run < 5 s.
python pt1.py DROP          DROP = cells to remove, e.g. A:R,A:O,B:R  (R = the body's RB, O = its observer)
Prints the power errors after the drop, then every one-cell tower (word, kind, slot-0 cell) that removes all of them
without adding any error."""
import sys, os, time, itertools, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[5]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'tools'))
from flyer_to_spacetime import design_from_flyer
from spacetime import DIRS, add, nb, sx

REC = ROOT / 'flyers/bank/pl22/pull_twice_mmwmmw.flyer'
WORDS = [w for w in itertools.product((0, 1), repeat=6) if sum(w) == 4]


def ws(w): return ''.join('m' if x else 'w' for x in w)


def base(drop):
    d, _ = design_from_flyer(REC, 6)
    gone = []
    for tok in drop:
        b, k = tok.split(':')
        for c, kind in list(d.bodies[b].cells.items()):
            if kind[0] == k: del d.bodies[b].cells[c]; gone.append((b, c, kind))
    return d, gone


def try_tower(d, w, kind, cell, mat='H'):
    t = d.body('T', w, mat); t.cells[cell] = kind
    e = d.check(); del d.bodies['T']
    return e


if __name__ == '__main__':
    T0 = time.time()
    drop = sys.argv[1].split(',')
    d, gone = base(drop)
    print('dropped', gone)
    e0 = d.check(); print('errors after drop', len(e0)); [print(' ', x) for x in e0]
    need = sorted({(x[2], x[1]) for x in e0 if x[0] == 'power' and x[3] == 'off'})
    byname = {p.name: p for p in d.instantiate()}
    hits = []
    for w in WORDS:
        D = [sum(w[:t]) for t in range(7)]
        cands = set()
        for pn, f in need:
            p = byname[pn]; pos = p.P[f]; front = sx(pos, p.face)
            for q in nb(pos):
                if q == front: continue
                c0 = sx(q, -D[f])
                cands.add((('R',), c0))
                for di, dd in enumerate(DIRS):
                    # observer at o facing di outputs into o + DIRS[di]; we need that to be the piston
                    o = add(pos, tuple(-x for x in dd))
                    cands.add((('O', di), sx(o, -D[f])))
        for kind, c0 in cands:
            for mat in ('H', 'S'):
                e = try_tower(d, w, kind, c0, mat)
                if len(e) < len(e0):
                    hits.append((len(e), ws(w), kind, c0, mat, [x for x in e][:3]))
        if time.time() - T0 > 4.3: print('time cap at word', ws(w)); break
    hits.sort(key=lambda h: h[0])
    for h in hits[:25]: print(h)
    print('%.1fs' % (time.time() - T0))
