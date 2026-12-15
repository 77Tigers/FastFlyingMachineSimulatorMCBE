"""Connect a spacetime Design's bodies by glue paths over precomputed free cells (fast where CP-SAT connectivity
times out).

A free cell of body B is an empty position where one glue cell of B (plus its image under the symmetry `tie`, if
given) adds no checker error.  `free` computes them once per body, in x chunks so each run stays short, and caches
them next to the design.  `join` then grows each body from one piece: BFS over that body's free cells to the nearest
other piece, adds the path (and its image), re-checks the design, bans a cell that adds errors and searches again.
Single cells are checked when cached, pairs are not, so the re-check is needed; a join run usually takes < 1 s.

usage:
  python tools/spacetime_join.py free DESIGN.pkl BODY [--part I N] [--margin X YZ] [--tie MODULE:FUNC]
  python tools/spacetime_join.py join DESIGN.pkl --order B1,B2,.. [--free STEM] [--root I] [--seed S] [--out F.pkl]
                                      [--tie MODULE:FUNC] [--budget 4.5]
  python tools/spacetime_join.py prune DESIGN.pkl --keep SKELETON.pkl [--tie MODULE:FUNC]

--tie MODULE:FUNC imports FUNC(body, cell) -> (image body, image cell) from MODULE (sys.path includes the design's
folder), the same convention as spacetime_route.route(tie=).  Only bodies listed in --order are grown; with a tie,
list one body of each image pair.  Cache files: FREE_<STEM>_<BODY>.pkl in the design's folder (STEM defaults to the
design's stem).  --root I grows the first listed body from its I-th piece (largest first); --seed S shuffles the BFS
neighbour order, for variety.  prune drops added glue cells (not in SKELETON) that keep every body connected and add
no checker error.  Unpickling a Design needs the modules it was built with on sys.path (put them in the design's
folder or PYTHONPATH).
First use: the closed wmwmmm-class screw, bank/pl56/wmwmmm_screw6
(flyers/WIP/experiments/mmwmmw_ext_20261208/screw6w/)."""
import sys, os, pickle, time, random, importlib, pathlib
from collections import deque
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from spacetime import nb
from spacetime_route import _key


def pieces(B):
    """glue-connected pieces of a body; a redstone block or observer belongs to a piece it touches but never joins two"""
    cells = B.cells; left = {c for c in cells if cells[c][0] == 'G'}; out = []
    while left:
        st = [left.pop()]; c = set(st)
        while st:
            x = st.pop()
            for y in nb(x):
                if y in left: left.remove(y); c.add(y); st.append(y)
        out.append(c)
    for x in cells:
        if cells[x][0] == 'G': continue
        home = next((c for c in out if any(y in c and cells[y][0] == 'G' for y in nb(x))), None)
        if home is None: out.append({x})
        else: home.add(x)
    return sorted(out, key=len, reverse=True)


def errkeys(d): return {_key(e) for e in d.check()}


def _img(tie, b, c): return tie(b, c) if tie else (None, None)


def free_cells(d, body, box, tie=None, deadline=None, xs=None):
    """empty cells of box where glue of `body` (+ its tie image) adds no checker error; stops at deadline"""
    base = errkeys(d); B = d.bodies[body]; free = set()
    for x in (xs if xs is not None else range(box[0][0], box[0][1] + 1)):
        for y in range(box[1][0], box[1][1] + 1):
            for z in range(box[2][0], box[2][1] + 1):
                c = (x, y, z)
                if c in B.cells: continue
                m, c2 = _img(tie, body, c)
                if m is not None and (c2 in d.bodies[m].cells or (m == body and c2 == c)): continue
                B.cells[c] = ('G',)
                if m is not None: d.bodies[m].cells[c2] = ('G',)
                ok = errkeys(d) <= base
                del B.cells[c]
                if m is not None: del d.bodies[m].cells[c2]
                if ok: free.add(c)
        if deadline and time.time() > deadline: return free, x
    return free, None


def join(d, order, free, tie=None, root=0, seed=None, deadline=None):
    """grow each body in order to one piece over free[body]; returns a log of (body, result)"""
    rng = random.Random(seed)
    def nbs(x):
        v = list(nb(x))
        if seed is not None: rng.shuffle(v)
        return v
    base = errkeys(d); banned = set(); log = []; rootcell = None
    for name in order:
        B = d.bodies[name]
        while not deadline or time.time() < deadline:
            ps = pieces(B)
            if len(ps) == 1: log.append((name, 'connected')); break
            if rootcell is None and name == order[0]: rootcell = min(ps[min(root, len(ps) - 1)])
            main = next((p for p in ps if rootcell in p), ps[0]) if name == order[0] else ps[0]
            O = {c for BB in d.bodies.values() for c in BB.cells}
            other = {c for p in ps if p is not main for c in p}
            ok_cell = lambda n: n in free[name] and n not in O and n not in banned and (
                tie is None or _img(tie, name, n)[1] not in O)
            prev = {}; q = deque()
            for c in main:
                if B.cells[c][0] != 'G' and len(main) > 1: continue
                for n in nbs(c):
                    if n not in prev and ok_cell(n): prev[n] = None; q.append(n)
            hit = None
            while q:
                x = q.popleft()
                if any(y in other for y in nb(x)): hit = x; break
                for y in nbs(x):
                    if y not in prev and ok_cell(y): prev[y] = x; q.append(y)
            if hit is None: log.append((name, 'no path', len(ps))); break
            path = []; x = hit
            while x is not None: path.append(x); x = prev[x]
            good = True
            for c in reversed(path):
                m, c2 = _img(tie, name, c)
                B.cells[c] = ('G',)
                if m is not None: d.bodies[m].cells[c2] = ('G',)
                if errkeys(d) - base:
                    del B.cells[c]
                    if m is not None: del d.bodies[m].cells[c2]
                    banned.add(c); good = False; break
            if good: log.append((name, 'path', len(path)))
        else: log.append((name, 'budget'))
    return log


def prune(d, skel, tie=None, deadline=None):
    """drop added glue cells (with images) that keep every body one piece and add no checker error"""
    base = errkeys(d); dropped = 0
    for name, B in d.bodies.items():
        for c in sorted(B.cells):
            if deadline and time.time() > deadline: return dropped
            if c not in B.cells or c in skel.bodies[name].cells or B.cells[c][0] != 'G': continue
            m, c2 = _img(tie, name, c)
            v = B.cells.pop(c); v2 = d.bodies[m].cells.pop(c2) if m is not None else None
            if len(pieces(B)) == 1 and (m is None or len(pieces(d.bodies[m])) == 1) and not (errkeys(d) - base):
                dropped += 1; continue
            B.cells[c] = v
            if m is not None: d.bodies[m].cells[c2] = v2
    return dropped


def summary(d):
    L = d.loads()
    return ({n: (len(B.cells), len(pieces(B))) for n, B in d.bodies.items()},
            max(v[0] + v[1] for v in L.values()), len(d.check()))


if __name__ == '__main__':
    t0 = time.time(); a = sys.argv; cmd, src = a[1], pathlib.Path(a[2]).resolve()
    sys.path.insert(0, str(src.parent))
    opt = lambda k, n=1, dflt=None: (a[a.index(k) + 1:a.index(k) + 1 + n] if n > 1 else a[a.index(k) + 1]) if k in a else dflt
    tie = None
    if opt('--tie'):
        mod, fn = opt('--tie').split(':'); tie = getattr(importlib.import_module(mod), fn)
    d = pickle.load(open(src, 'rb'))
    if cmd == 'free':
        body = a[3]; pi, pn = map(int, opt('--part', 2, ['0', '1'])); mx, myz = map(int, opt('--margin', 2, ['4', '2']))
        out = src.parent / f'FREE_{src.stem}_{body}.pkl'
        allc = [c for B in d.bodies.values() for c in B.cells]
        box = [(min(c[i] for c in allc) - (mx if i == 0 else myz), max(c[i] for c in allc) + (mx if i == 0 else myz)) for i in range(3)]
        xs = list(range(box[0][0], box[0][1] + 1)); xs = xs[pi * len(xs) // pn:(pi + 1) * len(xs) // pn]
        old = pickle.load(open(out, 'rb'))[1] if pi > 0 and out.exists() else set()
        free, stop = free_cells(d, body, box, tie, deadline=t0 + 4.5, xs=xs)
        pickle.dump((box, old | free), open(out, 'wb'))
        print(body, 'part', pi, pn, 'x', xs[0], xs[-1], 'free', len(old | free), 'STOPPED at x %s' % stop if stop is not None else '',
              '%.1fs' % (time.time() - t0))
    elif cmd == 'join':
        order = opt('--order').split(','); stem = opt('--free', 1, src.stem)
        free = {n: pickle.load(open(src.parent / f'FREE_{stem}_{n}.pkl', 'rb'))[1] for n in order}
        log = join(d, order, free, tie, int(opt('--root', 1, 0)), int(opt('--seed')) if opt('--seed') else None,
                   deadline=t0 + float(opt('--budget', 1, 4.5)))
        out = opt('--out', 1, str(src.with_name(src.stem + '_j.pkl'))); pickle.dump(d, open(out, 'wb'))
        cells, ml, ne = summary(d)
        print(log[-6:]); print(cells, 'maxload', ml, 'errors', ne, '->', out, '%.1fs' % (time.time() - t0))
    elif cmd == 'prune':
        skel = pickle.load(open(opt('--keep'), 'rb'))
        n = prune(d, skel, tie, deadline=t0 + 4.5); pickle.dump(d, open(src, 'wb'))
        cells, ml, ne = summary(d); print('dropped', n, cells, 'maxload', ml, 'errors', ne, '%.1fs' % (time.time() - t0))
    else: print(__doc__)
