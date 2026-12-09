"""2-fold symmetric 6-ring of pull-twice mmwmmw bodies (the PL22 record's lifecycle, mmwpull/sched.py).
Ring X0..X5 ordered by wait slot (X_{i+1} waits one slot after X_i), X_{i+3} = R(X_i), R = rot180 about the
x-parallel line (y = Y/2, z = Z/2), same time (same class).  Every body V: template (mmwpull/gen.py: c1, c2, (0,1,0),
(1,1,0), C, H, C'), own observer hard-powering H, pistons A, B (stickies, lanes ahead), P, Q (pushers behind);
RB(s) for A / B ride X = previous body; P, Q foreign carries go to Z = next body, A, B to X.
Python API: ring(places, Y, Z, oopt, mats) -> Design (template level).  CLI: python build6.py scan  (axis scan with
the record's links for X0..X2)."""
import sys, os, time, itertools, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[5]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'tools'))
sys.path.insert(0, str(ROOT / 'flyers/WIP/experiments/speed_range_b_20260930/mmwpull'))
from spacetime import Design, add, sx, nb, DIRS
import importlib.util
_sp = importlib.util.spec_from_file_location('mmsched', ROOT / 'flyers/WIP/experiments/speed_range_b_20260930/mmwpull/sched.py')
SC = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(SC)
REL, FIRE, STICKY = SC.REL, SC.FIRE, SC.STICKY
SYMS = [lambda u, v: (u, v), lambda u, v: (-u, v), lambda u, v: (u, -v), lambda u, v: (-u, -v),
        lambda u, v: (v, u), lambda u, v: (-v, u), lambda u, v: (v, -u), lambda u, v: (-v, -u)]
TEMPLATE = [(0, 0, 0), (0, 1, 1), (0, 1, 0), (1, 1, 0), (2, 1, 0), (-1, 1, 0), (-2, 1, 0)]
OOPTS = [((-1, 2, 0), (-1, 0)), ((-1, 1, -1), (0, 1))]
LANES = dict(A=(0, 0), P=(0, 0), B=(1, 1), Q=(1, 1))


def word(w):
    return tuple(0 if t % 3 == w % 3 else 1 for t in range(6))


class Ring:
    def __init__(self, places, Y, Z, waits, mats, oopt, n=6):
        """places: [(sym, (x0,y0,z0))] for X0..X{n/2-1}; images by R."""
        self.n = n; self.h = n // 2 if n == 6 else n; self.Y, self.Z = Y, Z
        self.places, self.waits, self.mats, self.oopt = places, waits, mats, oopt
        self.d = Design()
        for i in range(n):
            self.d.body(f'X{i}', word(waits[i % self.h] if i < self.h else waits[i - self.h]), mats[i % self.h])

    def R(self, p): return (p[0], self.Y - p[1], self.Z - p[2])

    def wpos(self, i, lx, u, v):
        si, (x0, y0, z0) = self.places[i % self.h]
        a, c = SYMS[si](u, v)
        p = (x0 + lx, y0 + a, z0 + c)
        return p if i < self.h else self.R(p)

    def wait(self, i): return self.waits[i % self.h]

    def setup(self):
        d = self.d
        for i in range(self.n):
            name = f'X{i}'; B = d.bodies[name]; w = self.wait(i)
            for c in TEMPLATE: B.cells[self.wpos(i, *c)] = ('G',)
            (lx, u, v), (du, dv) = OOPTS[self.oopt[i % self.h]]
            p0 = self.wpos(i, lx, u, v); q0 = self.wpos(i, lx, u + du, v + dv)
            B.cells[p0] = ('O', DIRS.index(tuple(b - a for a, b in zip(p0, q0))))
            for k in 'ABPQ':
                f = (w + FIRE[k]) % 6
                base = self.wpos(i, 0, *LANES[k])
                px = REL[k][(f - w) % 6] + B.D[f]
                d.piston(f'{k}{i}', STICKY[k], f, sx(base, px), name)
        return d

    def place_rbs(self, choose=None):
        """one RB on X = previous body for V's A (fires w) and B (fires w+3); first clean option (or choose[i])."""
        d = self.d; P = {p.name: p for p in d.pistons}; got = []
        for i in range(self.n):
            xi = (i - 1) % self.n; X = d.bodies[f'X{xi}']; w = self.wait(i)
            A, Bp = P[f'A{i}'], P[f'B{i}']
            ca = {sx(q, -X.D[A.f]) for q in nb(A.P[A.f]) if q != sx(A.P[A.f], -1)}
            cb = {sx(q, -X.D[Bp.f]) for q in nb(Bp.P[Bp.f]) if q != sx(Bp.P[Bp.f], -1)}
            got.append((sorted(ca & cb), sorted(ca), sorted(cb)))
        return got


def add_rbs(rg, rng=None):
    """place RBs body by body: shared single RB first, else a pair; keep the first that adds no error except
    no_carrier and leaves the body's A / B powered.  Returns list of placed (body, cell) or None."""
    d = rg.d; opts = rg.place_rbs(); placed = []
    def bad():
        return [x for x in d.check() if x[0] not in ('no_carrier', 'power')]
    for i, (both, ca, cb) in enumerate(opts):
        X = d.bodies[f'X{(i - 1) % rg.n}']
        combos = [[c] for c in both] + [[a, b] for a in ca for b in cb if a != b]
        if rng: rng.shuffle(combos)
        ok = False
        for cm in combos:
            if any(c in X.cells for c in cm): continue
            for c in cm: X.cells[c] = ('R',)
            e = bad()
            pw = [x for x in d.check() if x[0] == 'power' and x[2] in (f'A{i}', f'B{i}')]
            if not e and not pw: placed.append((X.name, cm)); ok = True; break
            for c in cm: del X.cells[c]
        if not ok: return None
    return placed


def record_places():
    # mmwpull best/pull_pl22.place.json: b0 (waits 2,5; A) sym 0 (0,0,0); b1 (waits 0,3; C) sym 1 (0,-2,-1);
    # b2 (waits 1,4; B) sym 4 (-2,-1,2); mats S, H, S.  Ring order by wait: X0 = b1, X1 = b2, X2 = b0.
    return [(1, (0, -2, -1)), (4, (-2, -1, 2)), (0, (0, 0, 0))], [0, 1, 2], ['H', 'S', 'S'], [0, 0, 0]


if __name__ == '__main__':
    T0 = time.time()
    places, waits, mats, oopt = record_places()
    # sanity: the 3-ring (record) at template level
    ok = []
    for Y in range(-14, 15):
        for Z in range(-14, 15):
            rg = Ring(places, Y, Z, waits, mats, oopt); d = rg.setup()
            e = [x for x in d.check() if x[0] not in ('no_carrier', 'power')]
            if not e: ok.append((Y, Z))
        if time.time() - T0 > 4.5: print('time cap at Y', Y); break
    print('template-clean axes', len(ok), ok[:40], '%.1fs' % (time.time() - T0))
