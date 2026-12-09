"""Double Unit A, 2-fold symmetric: S = (slot + 3, x + 2, y -> -y), P <-> P, Q <-> Q, T1 <-> T4, T0 <-> T3.
P = M0 (z = 0) clamped by T1 (+y) / T4 (-y); Q = M2 (z = DZ) clamped by T0 (-y) / T3 (+y).
Every tower move except four is a rigid piston on another tower (fire = host's first rest slot):
  T1 f1: pull T4@2, T0@2, T3@2     <-> T4 f4: pull T1@5, T3@5, T0@5
  T3 f3: push T1@3, pull T1@4, T0@4 <-> T0 f0: push T4@0, pull T4@1, T3@1
  hoppers: f2 pull T4@3, T0@3       <-> f5 pull T1@0, T3@0
Rigid pistons are powered by plate RBs (P for T1 / T4, Q for T3 / T0: unique relative offsets)."""
import sys, time, os
MODE = os.environ.get('D6MODE', 'd6')
from geo import Design, DIRS, add, sx, word, mmwmmw, tower
X = (1, 0, 0)
LAT = [(0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)]
SIG = {'P': 'P', 'Q': 'Q', 'T1': 'T4', 'T4': 'T1', 'T0': 'T3', 'T3': 'T0'}
WORDS = {'P': mmwmmw(0), 'Q': mmwmmw(2), 'T1': tower(1), 'T4': tower(4), 'T0': tower(0), 'T3': tower(3)}
import json as _json
MATS = {'P': 'S', 'Q': 'H', 'T1': 'H', 'T4': 'S', 'T0': 'H', 'T3': 'S'}
MATS.update(_json.loads(os.environ.get('D6MATS', '{}')))
ROD = os.environ.get('D6ROD', 'bar')
QROW = range(1, 3)
def Dw(w, s): return 4 * (s // 6) + sum(w[:s % 6])
def S(p): return (p[0] + 2, -p[1], p[2])
def Se(e): return (e[0], -e[1], e[2])

class D6S:
    def __init__(self, dz=3, mats=None):
        self.d = d = Design(); self.dz = dz
        mats = mats or MATS
        self.w = {}
        for b, s in WORDS.items():
            if MODE == 'aq' and b in ('T0', 'T3'): continue
            self.w[b] = word(s); d.body(b, self.w[b], mats[b])
        z = dz
        self.cell('P', 1, (1, 0, 0), (2, 0, 0), (3, 0, 0), (1, 1, 0), (1, -1, 0)); self.cell('P', 1, (0, 0, 0), (4, 0, 0), kind='R')
        self.piston('Ap', False, 1, (0, 1, 0), 'P'); self.piston('As', True, 1, (4, 1, 0), 'P')
        self.cell('T1', 1, *([(x, 2, 0) for x in range(0, 5)] if ROD == 'line' else [(0, 2, 0), (4, 2, 0)] + [(x, 3, 0) for x in range(5)]))
        if MODE == 'aq':
            self.cell('Q', 0, *[(x, 0, z) for x in QROW]); return
        self.cell('Q', 0, (1, 0, z), (2, 0, z), (3, 0, z), (1, 1, z), (1, -1, z)); self.cell('Q', 0, (0, 0, z), (4, 0, z), kind='R')
        self.piston('Cp', False, 0, (0, -1, z), 'Q'); self.piston('Cs', True, 0, (4, -1, z), 'Q')
        self.cell('T0', 0, *([(x, -2, z) for x in range(0, 5)] if ROD == 'line' else [(0, -2, z), (4, -2, z)] + [(x, -3, z) for x in range(5)]))
    def _cell1(self, b, s, p, kind):
        q = sx(p, -Dw(self.w[b], s)); c = self.d.bodies[b].cells
        new = ('G',) if kind == 'G' else ('R',) if kind == 'R' else ('O', kind[1])
        if q in c and c[q] != new: raise ValueError('cell kind clash')
        if kind == 'G': c[q] = ('G',)
        elif kind == 'R': c[q] = ('R',)
        else: c[q] = ('O', kind[1])
    def cell(self, b, s, *ps, kind='G'):
        for p in ps:
            self._cell1(b, s, p, kind)
            k2 = kind if kind in ('G', 'R') else ('O', DIRS.index(Se(DIRS[kind[1]])))
            self._cell1(SIG[b], s + 3, S(p), k2)
        return self
    def _p1(self, name, st, f, p, v):
        self.d.piston(name, st, f % 6, sx(p, -4 * (f // 6)), v)
    def piston(self, name, st, f, p, v):
        self._p1(name, st, f, p, v); self._p1(name + "'", st, f + 3, S(p), SIG[v])
    def mod(self, name, st, f, p, v, pw):
        """pw = (body, e): RB at p+e on body at slot f;  (body, e, 'O'): observer at p+e facing the piston."""
        self.piston(name, st, f, p, v)
        self.cell(v, f + 1, sx(p, -2)) if st else self.cell(v, f, add(p, X))
        if pw:
            q = add(p, pw[1])
            if len(pw) == 2: self.cell(pw[0], f, q, kind='R')
            else: self.cell(pw[0], f, q, kind=('O', DIRS.index(tuple(-c for c in pw[1]))))
        return self

def errs(d): return [e for e in d.check() if e[0] != 'no_carrier']
def build(mods, dz=int(os.environ.get('D6DZ', '3'))):
    A = D6S(dz)
    for m in mods: A.mod(*m)
    return A

def scan(chosen, name, st, f, v, pwb, region, dz=3, obs=False, cap=4.5):
    out = []; T = time.time()
    (x0, x1), (y0, y1), (z0, z1) = region
    for x in range(x0, x1 + 1):
        for y in range(y0, y1 + 1):
            for z in range(z0, z1 + 1):
                for e in LAT + [X, (-1, 0, 0)]:
                    if not st and e == X: continue
                    if st and e == (-1, 0, 0): continue
                    for b in pwb:
                        pw = (b, e, 'O') if obs else (b, e)
                        try: A = build(chosen + [(name, st, f, (x, y, z), v, pw)], dz)
                        except Exception as ex: continue
                        if errs(A.d): continue
                        n = sum(len(bb.cells) for bb in A.d.bodies.values())
                        out.append((n, (x, y, z), pw))
        if time.time() - T > cap: print('time cap at x', x); break
    return sorted(out)

if __name__ == '__main__':
    A = build([]); print(errs(A.d))

def gap(A0, A1):
    """sum over bodies of min distance from each new cell to the old cells (slot-0 frame)."""
    s = 0
    for b, B1 in A1.d.bodies.items():
        old = set(A0.d.bodies[b].cells)
        for c in B1.cells:
            if c in old: continue
            s += min((sum(abs(c[i] - o[i]) for i in range(3)) for o in old), default=5) - 1
    return s

def scan2(chosen, name, st, f, v, pwb, region, dz=3, obs=False, cap=4.5):
    A0 = build(chosen, dz); out = []; T = time.time()
    (x0, x1), (y0, y1), (z0, z1) = region
    for x in range(x0, x1 + 1):
        for y in range(y0, y1 + 1):
            for z in range(z0, z1 + 1):
                for e in LAT + [X, (-1, 0, 0)]:
                    if (not st and e == X) or (st and e == (-1, 0, 0)): continue
                    for b in pwb:
                        pw = (b, e, 'O') if obs else (b, e)
                        try: A = build(chosen + [(name, st, f, (x, y, z), v, pw)], dz)
                        except Exception: continue
                        if errs(A.d): continue
                        out.append((gap(A0, A), (x, y, z), pw))
        if time.time() - T > cap: print('time cap at x', x); break
    return sorted(out)

def show(res, k=12):
    print(len(res))
    for r in res[:k]: print(' ', r)

HOST = {1: 'T1', 4: 'T4', 3: 'T3', 0: 'T0'} if MODE != 'aq' else {1: 'T1', 4: 'T4'}
def hostgap(A):
    """distance from each rigid piston to its host tower's cells (both at slot 0)."""
    s = 0
    for p in A.d.pistons:
        h = HOST.get(p.f)
        if not h: continue
        hb = A.d.bodies[h]; pos = sx(p.P[0], 0)
        s += min(sum(abs(pos[i] - o[i]) for i in range(3)) for o in hb.cells) - 1
    return s

def scan3(chosen, name, st, f, v, pwb, region, dz=3, obs=False, cap=4.5):
    A0 = build(chosen, dz); h0 = hostgap(A0); out = []; T = time.time()
    (x0, x1), (y0, y1), (z0, z1) = region
    for x in range(x0, x1 + 1):
        for y in range(y0, y1 + 1):
            for z in range(z0, z1 + 1):
                for e in LAT + [X, (-1, 0, 0)]:
                    if (not st and e == X) or (st and e == (-1, 0, 0)): continue
                    for b in pwb:
                        pw = (b, e, 'O') if obs else (b, e)
                        try: A = build(chosen + [(name, st, f, (x, y, z), v, pw)], dz)
                        except Exception: continue
                        if errs(A.d): continue
                        out.append((gap(A0, A) + hostgap(A) - h0, (x, y, z), pw))
        if time.time() - T > cap: print('time cap at x', x); break
    return sorted(out)

import copy
def scan4(chosen, name, st, f, v, pwb, region, dz=3, obs=False, cap=4.5):
    A0 = build(chosen, dz); h0 = hostgap(A0); out = []; T = time.time()
    (x0, x1), (y0, y1), (z0, z1) = region
    pts = [(x, y, z) for x in range(x0, x1 + 1) for y in range(y0, y1 + 1) for z in range(z0, z1 + 1)]
    pts.sort(key=lambda p: abs(p[0] - 2) + abs(p[1]) + abs(p[2] - dz / 2))   # centre first
    for i, p in enumerate(pts):
        for e in LAT + [X, (-1, 0, 0)]:
            if (not st and e == X) or (st and e == (-1, 0, 0)): continue
            for b in pwb:
                if isinstance(b, tuple): pw = (b[0], e, 'O') if b[1] else (b[0], e)
                else: pw = (b, e, 'O') if obs else (b, e)
                A = copy.deepcopy(A0)
                try: A.mod(name, st, f, p, v, pw)
                except Exception: continue
                if errs(A.d): continue
                if f in HOST and not hostable(A, name): continue
                if f not in HOST and carriable(A, name) is None: continue
                out.append((gap(A0, A) + hostgap(A) - h0, p, pw))
        if time.time() - T > cap: print('time cap after', i, 'of', len(pts)); break
    return sorted(out)

from spacetime import nb as _nb
def hostable(A, name):
    """some glue cell of the host next to the piston (slot 0) adds no checker error."""
    d = A.d; p = [q for q in d.pistons if q.name == name][0]; h = d.bodies[HOST[p.f]]
    base = len(errs(d))
    for q in _nb(p.P[0]):
        c = q            # host frame at slot 0 = world at slot 0
        if c in h.cells:
            if h.cells[c][0] == 'G': return True
            continue
        h.cells[c] = ('G',); ok = len(errs(d)) == base; del h.cells[c]
        if ok: return True
    return False

def carriable(A, name, need_all=True, first=True):
    """for every move slot of the piston some moving body has a glue cell next to it (or behind it) that adds no
    checker error; returns {slot: [(body, cell)]} or None."""
    d = A.d; p = [q for q in d.pistons if q.name == name][0]
    base = len(errs(d)); out = {}
    for t in range(6):
        if p.frozen(t): continue
        pos = p.P[t]; opts = []
        for b, B in d.bodies.items():
            if not B.word[t]: continue
            for q in _nb(pos) + [sx(pos, -1)]:
                c = sx(q, -B.D[t])
                if c in B.cells:
                    if B.cells[c][0] == 'G': opts.append((b, c))
                    continue
                B.cells[c] = ('G',); ok = len(errs(d)) == base; del B.cells[c]
                if ok: opts.append((b, c))
                if ok and first: break
            if opts and first: break
        if not opts and need_all: return None
        out[t] = opts
    return out

def tie0(b, c):
    return SIG[b], sx(S(c), -Dw(word(WORDS[SIG[b]]), 3))
def _try_pair(d, base, b, c):
    """add glue c to b and its symmetric image together; True when no new checker error."""
    b2, c2 = tie0(b, c); B, B2 = d.bodies[b], d.bodies[b2]
    added = []
    for bb, cc in ((b, c), (b2, c2)):
        BB = d.bodies[bb]
        if cc in BB.cells:
            if BB.cells[cc][0] != 'G': [d.bodies[x].cells.pop(y) for x, y in added]; return False
            continue
        BB.cells[cc] = ('G',); added.append((bb, cc))
    ok = len(errs(d)) == base
    for x, y in added: d.bodies[x].cells.pop(y)
    return ok
def hostable(A, name):
    d = A.d; p = [q for q in d.pistons if q.name == name][0]; h = HOST[p.f]
    base = len(errs(d))
    for c in _nb(p.P[0]):
        if _try_pair(d, base, h, c): return True
    return False
def carriable(A, name, need_all=True, first=True):
    d = A.d; p = [q for q in d.pistons if q.name == name][0]
    base = len(errs(d)); out = {}
    for t in range(6):
        if p.frozen(t): continue
        pos = p.P[t]; opts = []
        for b, B in d.bodies.items():
            if not B.word[t]: continue
            for q in _nb(pos) + [sx(pos, -1)]:
                c = sx(q, -B.D[t])
                if _try_pair(d, base, b, c): opts.append((b, c))
                if opts and first: break
            if opts and first: break
        if not opts and need_all: return None
        out[t] = opts
    return out
