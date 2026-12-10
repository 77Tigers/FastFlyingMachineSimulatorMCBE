"""Tower power front: the PL19 6-ring without its six front redstone blocks (n4_27's ring, load 18) behind the
mixed_screw PL15 engine, whose rear tower bodies get a redstone block or observer (+ at most one glue finger) beside
each ring sticky at its fire slot.  A tower T_w powers f = w+2 by RB and f = w+3 by observer (unique offsets), so
the even engine (T4 / T0 / T2 pairs) covers all six fire slots.  Both machines are 2-fold symmetric about a y-z axis
(ring (y, z) -> (5-y, 2-z), engine -> (11-y, 28-z)), so the ring sits at (dy, dz) = (3, 13); free: dx and the phase
phi (ring slot r = engine slot r + phi... ring slot r <-> engine slot r + phi).
Model frame = ring slots; engine bodies enter as spacetime bodies (rotated words, cells at ring slot 0, i.e. engine
tick 2 phi, minus the translation).  Engine pistons are not in the model: new cells are checked against their
snapshot positions (eng_snap.csv) separately.
usage: [SWAP=1] python fit.py PHI DX [--fingers N]"""
import sys, csv, collections, itertools, pickle, time
sys.path.insert(0, '../../../../../tools'); sys.path.insert(0, '../../../../..')
from spacetime import Design, sx
from engine import bodies
from fastflyer import Kind
HERE = __file__.rsplit('/', 1)[0] if '/' in __file__ else '.'
ENG = '../../hill_climb_3p333/round4/mixed_screw_pl15.flyer'
NB = [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)]
DIRV = {0: (1, 0, 0), 1: (-1, 0, 0), 2: (0, 1, 0), 3: (0, -1, 0), 4: (0, 0, 1), 5: (0, 0, -1)}
add = lambda a, b: tuple(x + y for x, y in zip(a, b))
sub = lambda a, b: tuple(x - y for x, y in zip(a, b))
REAR = [0, 1, 2, 3, 4, 5]
import os
SWAP = bool(os.environ.get('SWAP'))   # SWAP=1: ring materials swapped


def engine_data():
    f, bl, comps, extra, loose = bodies(ENG)
    snap = collections.defaultdict(dict)
    for r in csv.DictReader(open('eng_snap.csv')):
        snap[int(r['tick'])][(int(r['x']), int(r['y']), int(r['z']))] = int(r['cell']) & 15
    disp = []
    for k, comp in comps:
        ds = []
        for t in range(0, 26, 2):
            ok = [s for s in range(12) if all(snap[t].get((c[0] + s, c[1], c[2])) == k.value for c in comp)]
            ds.append(ok[0])
        disp.append(ds)
    return bl, comps, extra, snap, disp


def build(phi, T, bl, comps, extra, disp, ring='../ptp/pl19_six.pkl'):
    d = pickle.load(open(ring, 'rb'))
    for b in d.bodies.values():
        for c in [c for c, v in b.cells.items() if v[0] == 'R' and c[0] == 3]: del b.cells[c]
        if SWAP: b.mat = 'H' if b.mat == 'S' else 'S'   # ring with slime and honey swapped (still alternating)
    for i, (k, comp) in enumerate(comps):
        we = ''.join('m' if disp[i][j + 1] != disp[i][j] else 'w' for j in range(6))
        wr = tuple(1 if we[(r + phi) % 6] == 'm' else 0 for r in range(6))
        B = d.body(f'E{i}', wr, 'S' if k == Kind.SLIME else 'H')
        s = disp[i][phi]
        for c in comp: B.cells[sub((c[0] + s, c[1], c[2]), T)] = ('G',)
        for p, blk in extra[i]:
            if blk.kind == Kind.REDSTONE_BLOCK: B.cells[sub((p[0] + s, p[1], p[2]), T)] = ('R',)
    return d


def engine_pistons(snap, phi, T):
    """piston / arm positions per ring slot start n = 0..5 (engine tick 2(n + phi)), in model coordinates"""
    out = {}
    for n in range(7):
        t = 2 * (n + phi)
        out[n] = {sub(p, T) for p, k in snap[t].items() if k in (9, 10)}
    return out


def finger_paths(loc, glue, taken, k):
    """all glue paths of <= k new cells from beside loc to the body's glue (shortest length only)"""
    if any(add(loc, v) in glue for v in NB): return [[]]
    frontier = [[g] for g in (add(loc, v) for v in NB) if g not in taken]
    for n in range(1, k + 1):
        done = [p for p in frontier if any(add(p[-1], v) in glue for v in NB)]
        if done: return done
        frontier = [p + [g] for p in frontier for g in (add(p[-1], v) for v in NB) if g not in taken and g not in p and g != loc]
    return []


def main(phi, dx, fingers=1, verbose=False):
    bl, comps, extra, snap, disp = engine_data()
    T = (dx, 3, 13)
    d = build(phi, T, bl, comps, extra, disp)
    base = d.check()
    hard = [e for e in base if e[0] not in ('power',)]
    pw = [e for e in base if e[0] == 'power']
    print('phi', phi, 'dx', dx, 'base errors', collections.Counter(e[0] for e in base))
    if hard:
        for e in hard[:6]: print('  ', e)
        return None
    ep = engine_pistons(snap, phi, T)
    stick = [p for p in d.pistons if p.sticky]
    sol = {}
    for p in stick:
        f = p.f; pos = p.P[f]; front = sx(pos, p.face)
        opts = []
        for q in (add(pos, v) for v in NB):
            if q == front: continue
            for i in REAR:
                E = d.bodies[f'E{i}']
                for kind in ('R', 'O'):
                    loc = (q[0] - E.D[f], q[1], q[2])
                    if loc in E.cells: continue
                    cell = ('R',) if kind == 'R' else ('O', next(k for k, v in DIRV.items() if add(q, v) == pos))
                    glue = [c for c, v in E.cells.items() if v[0] == 'G']
                    paths = finger_paths(loc, set(glue), set(E.cells), fingers)
                    for path in paths:
                        E.cells[loc] = cell
                        for g in path: E.cells[g] = ('G',)
                        e = d.check()
                        for g in path: del E.cells[g]
                        del E.cells[loc]
                        new = [x for x in e if x not in base]
                        bad = [x for x in new if not (x[0] == 'power' and x[2] == p.name)]
                        fixed = not any(x[0] == 'power' and x[2] == p.name for x in e)
                        # engine pistons: the new cells must never sit on one, and glue / RB never beside one
                        clash = False
                        for n in range(7):
                            for c in [loc] + path:
                                w = (c[0] + E.D[n] if n < 6 else c[0] + E.D[5] + E.word[5], c[1], c[2])
                                if w in ep[n] or any(add(w, v) in ep[n] for v in NB): clash = True
                        if not bad and fixed and not clash: opts.append((len(path), i, kind, loc, path))
        sol[p.name] = sorted(opts)
        if verbose: print(p.name, 'f', f, len(opts), opts[:3])
    return d, sol


if __name__ == '__main__':
    phi, dx = int(sys.argv[1]), int(sys.argv[2])
    fg = int(sys.argv[sys.argv.index('--fingers') + 1]) if '--fingers' in sys.argv else 1
    t0 = time.time()
    r = main(phi, dx, fg, verbose=True)
    print('%.1fs' % (time.time() - t0))
