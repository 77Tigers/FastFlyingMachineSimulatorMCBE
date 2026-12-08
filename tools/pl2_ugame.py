"""Need-driven search for push-limit-2 flyers in the u-calculus (pl2_flyer_20261207, v2).

Model (sim.rs timing). Every block advances +X exactly once per period L on its *track*; an
observer may in addition make one *visit* per period (a sticky shuttle W pushes it one cell
out, -X or sideways, and pulls it back), which is the non-monotone ingredient.
  * u_b = L*x - a for the tick a at which b moves into column x (invariant along the track).
  * pistons: P (+X pusher), Q (-X sticky puller), W (sticky shuttle, facing -X or sideways).
    A piston extends at the first snapshot >= arrival + 2 where it is powered and retracts at
    the first unpowered one. Every piston p has ext/ret offsets e_p = u_p - u_B + C,
    r_p = u_p - u_B' + C' for a base block B and a constant C fixed by its power source:
      rod R (side row):      e = 2, r = u_p - u_R + L + 1,  u_R - u_p in [3, L-3]
      observer O (side row):  e = u_p - u_O + 2, r = e + 2,  u_O - u_p in [6-L, 0]
      glazed relay G fed by an observer: as the observer (G in place during the pulse)
      visit pulse of O by W:  e = (W's ext or ret, + column shift) + 2, r = e + 2
  * moves: push target k (k = 1, 2): u_b = u_p + (k+1)L - e_p; pull: u_b = u_p - L - r_p;
    glue (slime S, side row): u_b = u_S. All of these are difference constraints.
The search grows a design need by need (every block needs a mover, every piston a source),
keeping the u's as difference constraints (Floyd-Warshall; dead branches die before any
placement). Finished designs are enumerated, every snapshot of one period is checked
(occupancy, arms, unwanted power, push/pull/glue sets, visits), and survivors are run in the
real simulator (20 seeds x phases, several periods, no injections).

Usage: python tools/pl2_ugame.py L NMAX [--dim 2|3] [--grid N] [--seed Q|P|compact]
       [--no-visits] [--no-glazed] [--out DIR] [--max-sol K]
"""
import argparse
import json
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

INF = 10 ** 9
PXV, NXV = (1, 0, 0), (-1, 0, 0)
SIDES = [(0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)]
FACES6 = [PXV, NXV] + SIDES
PISTONS = "PQW"
PL = 2  # push limit (set by --pl; >2 only for sanity checks)


TORUS = 0  # > 0: y is periodic with this period (--torus, abstract check only)


def vadd(a, b):
    if TORUS:
        return (a[0] + b[0], (a[1] + b[1]) % TORUS, a[2] + b[2])
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def vsub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


class Budget(Exception):
    pass


class Design:
    __slots__ = ("kind", "row", "face", "ext", "ret", "src", "mover", "slot", "load",
                 "visit", "D")

    def __init__(self):
        self.kind, self.row, self.face = [], [], []
        self.ext, self.ret, self.src, self.mover = [], [], [], []
        self.slot, self.load, self.visit = [], [], []
        self.D = []

    def copy(self):
        d = Design.__new__(Design)
        d.kind, d.row, d.face = list(self.kind), list(self.row), list(self.face)
        d.ext, d.ret, d.src = list(self.ext), list(self.ret), list(self.src)
        d.mover = list(self.mover)
        d.slot = [dict(s) for s in self.slot]
        d.load, d.visit = list(self.load), list(self.visit)
        d.D = [list(r) for r in self.D]
        return d

    def add(self, kind, row, face=None):
        n = len(self.kind)
        self.kind.append(kind)
        self.row.append(row)
        if face is None:
            face = PXV if kind == "P" else NXV if kind == "Q" else None
        self.face.append(face)
        for lst in (self.ext, self.ret, self.src, self.mover, self.visit):
            lst.append(None)
        self.slot.append({})
        self.load.append(0)
        for r in self.D:
            r.append(INF)
        self.D.append([INF] * (n + 1))
        self.D[n][n] = 0
        return n

    def edge(self, i, j, w):
        """u_j - u_i <= w. Returns False if infeasible."""
        D = self.D
        if D[i][j] <= w:
            return True
        n = len(D)
        Di = [D[a][i] for a in range(n)]
        Dj = list(D[j])
        for a in range(n):
            dai = Di[a]
            if dai >= INF:
                continue
            base = dai + w
            Da = D[a]
            for b in range(n):
                v = base + Dj[b]
                if v < Da[b]:
                    Da[b] = v
        return all(D[a][a] >= 0 for a in range(n))

    def rng(self, i, j, lo, hi):
        """lo <= u_j - u_i <= hi."""
        return self.edge(i, j, hi) and self.edge(j, i, -lo)


def side_rows(row, rows):
    y, z = row
    return [r for r in ((y + 1, z), (y - 1, z), (y, z + 1), (y, z - 1)) if r in rows]


class Search:
    def __init__(self, L, nmax, rows, max_sol, out, log, visits=True, glazed=True, failfirst=False,
                 sym=1, radius=2):
        self.failfirst = failfirst
        self.sym, self.radius = sym, radius
        self.free_pulses = self.free_moves = 0
        self.rand, self.budget, self.restart_nodes = None, 0, 0
        self.seed_row = None
        if sym > 1:
            box = [(y, z) for y in range(-radius, radius + 1) for z in range(-radius, radius + 1)]
            if sym == 4:
                self.fund = [r for r in box if r[0] > 0 and r[1] >= 0]
            else:
                self.fund = [r for r in box if r[0] > 0 or r[0] == 0 and r[1] > 0]
            rows = [(0, 0)] + self.fund
        self.L, self.nmax, self.rows = L, nmax, rows
        self.visits, self.glazed = visits, glazed
        self.max_sol, self.out, self.log = max_sol, out, log
        self.nodes = self.finished = self.concrete = self.abstract_ok = 0
        self.seen = set()
        self.hits = []
        self.t0 = time.time()

    # ---- geometry (rows are canonical representatives under the symmetry group) ---------
    # sym = 1: plain grid. sym = 2 / 4: designs invariant under the 180 / 90 degree rotation
    # of the (y, z) plane about the centre row, all copies with equal u (one quotient block
    # stands for its whole orbit; a centre-row block is its own orbit).
    def rot(self, r, k):
        y, z = r
        for _ in range(k * (4 // self.sym) % 4):
            y, z = -z, y
        return (y, z)

    def rotv(self, v, k):
        y, z = self.rot((v[1], v[2]), k)
        return (v[0], y, z)

    def canon(self, r):
        """(canonical row, k) with rot(r, k) == canonical row."""
        if TORUS:
            return (r[0] % TORUS, r[1]), 0
        if self.sym == 1 or r == (0, 0):
            return r, 0
        for k in range(self.sym):
            q = self.rot(r, k)
            if q in self.fund:
                return q, k
        raise ValueError(r)

    def real_nbrs(self, row):
        y, z = row
        out = []
        for dy, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            q = (y + dy, z + dz)
            if TORUS:
                if any(z + dz == r[1] for r in self.rows):
                    out.append((q, ((y + dy) % TORUS, z + dz), 0))
            elif self.sym == 1:
                if q in self.rows:
                    out.append((q, q, 0))
            else:
                if max(abs(q[0]), abs(q[1])) <= self.radius:
                    c, k = self.canon(q)
                    out.append((q, c, k))
        return out

    def sides(self, row):
        out = []
        for q, c, k in self.real_nbrs(row):
            if c not in out:
                out.append(c)
        return out

    def glue_sides(self, row):
        if self.sym > 1 and row == (0, 0):
            return []
        cs = [c for q, c, k in self.real_nbrs(row)]
        return [c for c in dict.fromkeys(cs) if cs.count(c) == 1 and c != (0, 0)
                or self.sym == 1 and c in cs]

    def face_from(self, r, target):
        """Faces (in r's canonical frame) of an observer in row r facing a copy of target."""
        if self.sym > 1 and r == (0, 0):
            return []
        out = []
        for q, c, k in self.real_nbrs(r):
            if c == target:
                f = (0, q[0] - r[0], q[1] - r[1])
                if f not in out:
                    out.append(f)
        return out

    # ---- power -------------------------------------------------------------------------
    def set_pulse(self, d, p, base, C, src):
        """p fired by a 2-tick pulse at e = u_p - u_base + C."""
        L = self.L
        if not d.rng(p, base, C - L + 4, C - 2):
            return False
        d.ext[p] = (base, C)
        d.ret[p] = (base, C + 2)
        d.src[p] = src
        return True

    def power_options(self, d, p, nested=False):
        L = self.L
        row = d.row[p]
        nb = self.sides(row)
        n = len(d.kind)
        room = self.nmax - n
        # rods
        for s in range(n):
            if d.kind[s] == "R" and d.row[s] in nb and d.visit[s] is None:
                e = d.copy()
                if e.rng(p, s, 3, L - 3):
                    e.ext[p], e.ret[p], e.src[p] = (p, 2), (s, L + 1), ("R", s)
                    yield e
        if room >= 1:
            for r in nb:
                e = d.copy()
                s = e.add("R", r)
                if e.rng(p, s, 3, L - 3):
                    e.ext[p], e.ret[p], e.src[p] = (p, 2), (s, L + 1), ("R", s)
                    yield e

        def faces_to(s, target_row):
            f = d.face[s]
            return f is not None and f[0] == 0 and                 self.canon((d.row[s][0] + f[1], d.row[s][1] + f[2]))[0] == target_row

        # observers on their track move
        for s in range(n):
            if d.kind[s] == "O" and d.row[s] in nb and faces_to(s, row):
                e = d.copy()
                if self.set_pulse(e, p, s, 2, ("O", s)):
                    yield e
        if room >= 1:
            for r in nb:
                for fc in self.face_from(r, row):
                    e = d.copy()
                    s = e.add("O", r, fc)
                    if self.set_pulse(e, p, s, 2, ("O", s)):
                        yield e
        # rod hard-powering a relay X beside p (held like a rod; released by the first to leave)
        def rodrelay(e, R_, X):
            for base, other in ((R_, X), (X, R_)):
                f = e.copy()
                if f.rng(p, base, 3, L - 3) and f.rng(p, other, 3, L - 3) and f.edge(base, other, 0):
                    f.ext[p], f.ret[p], f.src[p] = (p, 2), (base, L + 1), ("RR", R_, X)
                    yield f
        rk3 = ("G", "S", "T") if self.glazed else ("S", "T")
        for X in range(n):
            if d.kind[X] not in rk3 or d.row[X] not in nb:
                continue
            for R_ in range(n):
                if d.kind[R_] == "R" and d.face[R_] is not None and d.face[R_][0] == 0 and                         self.canon((d.row[R_][0] + d.face[R_][1],
                                    d.row[R_][1] + d.face[R_][2]))[0] == d.row[X]:
                    yield from rodrelay(d, R_, X)
            if room >= 1:
                for rr in self.sides(d.row[X]):
                    if rr == row:
                        continue
                    for fc in self.face_from(rr, d.row[X]):
                        e = d.copy()
                        R_ = e.add("R", rr, fc)
                        yield from rodrelay(e, R_, X)
        if room >= 2:
            for kind in rk3:
                for r in nb:
                    for rr in self.sides(r):
                        if rr == row:
                            continue
                        for fc in self.face_from(rr, r):
                            e = d.copy()
                            X = e.add(kind, r)
                            R_ = e.add("R", rr, fc)
                            yield from rodrelay(e, R_, X)
        # same-row rod one cell behind the piston's back (rodq_inchworm.py): held from arrival,
        # released one tick after the rod leaves; a blocked extension is retried (rod-held)
        if d.face[p] in (PXV, NXV) and d.kind[p] in "PQ":
            C = L * (1 - d.face[p][0]) + 1
            for s_ in range(n):
                if d.kind[s_] == "R" and d.row[s_] == row and d.visit[s_] is None:
                    e = d.copy()
                    if e.rng(p, s_, C - L + 2, C - 4):
                        e.ext[p], e.ret[p], e.src[p] = (p, 2), (s_, C), ("RS", s_)
                        yield e
            if room >= 1:
                e = d.copy()
                s_ = e.add("R", row)
                if e.rng(p, s_, C - L + 2, C - 4):
                    e.ext[p], e.ret[p], e.src[p] = (p, 2), (s_, C), ("RS", s_)
                    yield e
        # same-row observer at the piston's back, facing it (P: behind, Q/W: at its +X side)
        if d.face[p] in (PXV, NXV):
            C = 2 - L * d.face[p][0]
            for s in range(n):
                if d.kind[s] == "O" and d.row[s] == row and d.face[s] == d.face[p]:
                    e = d.copy()
                    if self.set_pulse(e, p, s, C, ("O", s)):
                        yield e
            if room >= 1:
                e = d.copy()
                s = e.add("O", row, d.face[p])
                if self.set_pulse(e, p, s, C, ("O", s)):
                    yield e
        # relays (glazed, slime) fed by an observer's track pulse
        rk = ("G", "S", "T") if self.glazed else ("S", "T")
        for G in range(n):
            if d.kind[G] not in rk or d.row[G] not in nb:
                continue
            for O in range(n):
                if d.kind[O] == "O" and faces_to(O, d.row[G]):
                    e = d.copy()
                    if e.rng(O, G, 0, L - 3) and self.set_pulse(e, p, O, 2, ("G", G, O)):
                        yield e
            if room >= 1:
                for ro in self.sides(d.row[G]):
                    if ro == row:
                        continue
                    for fc in self.face_from(ro, d.row[G]):
                        e = d.copy()
                        O = e.add("O", ro, fc)
                        if e.rng(O, G, 0, L - 3) and self.set_pulse(e, p, O, 2, ("G", G, O)):
                            yield e
        if room >= 2:
            for kind in rk:
                for r in nb:
                    for ro in self.sides(r):
                        if ro == row:
                            continue
                        for fc in self.face_from(ro, r):
                            e = d.copy()
                            G = e.add(kind, r)
                            O = e.add("O", ro, fc)
                            if e.rng(O, G, 0, L - 3) and self.set_pulse(e, p, O, 2, ("G", G, O)):
                                yield e
        # injected pulse (diagnostic: --free-pulses K)
        if sum(1 for x in d.src if x is not None and x[0] == "I") < self.free_pulses:
            for C in range(2, L - 3):
                e = d.copy()
                e.ext[p], e.ret[p], e.src[p] = (p, C), (p, C + 2), ("I",)
                yield e
        # visit pulses
        if self.visits and self.sym == 1 and not nested:
            yield from self.visit_options(d, p)

    def visit_geom(self, prow, phi, f, event):
        """Rows of O's home and W for a visit whose event pulse (out/back) hits p's row."""
        ev_row = (prow[0] - phi[1], prow[1] - phi[2])
        if event == "out":
            home = (ev_row[0] - f[1], ev_row[1] - f[2])
            ev_dx = -1 if f == NXV else 0       # column of the event cell minus O's column
        else:
            home = ev_row
            ev_dx = 0
        w_row = (home[0] - f[1], home[1] - f[2])
        w_dx = 1 if f == NXV else 0            # W's column minus O's column
        if TORUS:
            ev_row, home, w_row = (self.canon(r)[0] for r in (ev_row, home, w_row))
        return ev_row, home, w_row, ev_dx, w_dx

    def visit_constraints(self, d, p, O, W, f, event, ev_dx, w_dx, rod=False):
        """Tie p's pulse to W's ext/ret and keep the visit inside O's stay."""
        L = self.L
        bE, CE = d.ext[W]
        bR, CR = d.ret[W]
        # O home and stationary at W's extension, back >= 2 before O's next track move
        if not d.edge(O, bE, CE + L * w_dx - 2):      # u_bE - u_O <= CE + L*w_dx - 2
            return False
        if not d.edge(bR, O, L - 2 - CR - L * w_dx):  # u_O - u_bR <= L - 2 - CR - L*w_dx
            return False
        dx = w_dx - ev_dx                              # x_W - x_p
        if rod:
            # a visiting rod holds p from its arrival in the out cell until it is pulled home
            C = CE + L * dx + 2
            if not d.rng(p, bE, C - L + 4, C - 2):
                return False
            d.ext[p], d.ret[p], d.src[p] = (bE, C), (bR, CR + L * dx + 2), ("V", O, "rod")
            return True
        if event == "out":
            return self.set_pulse(d, p, bE, CE + L * dx + 2, ("V", O, event))
        return self.set_pulse(d, p, bR, CR + L * dx + 2, ("V", O, event))

    def visit_options(self, d, p):
        prow = d.row[p]
        n = len(d.kind)
        # reuse an existing visit
        for O in range(n):
            if d.kind[O] not in "OR" or d.visit[O] is None:
                continue
            W, f = d.visit[O]
            if W == p or d.ext[W] is None:
                continue
            isrod = d.kind[O] == "R"
            for phi, event in ([(x, "out") for x in SIDES] if isrod else
                               [(d.face[O], "out"), (d.face[O], "back")]):
                ev_row, home, w_row, ev_dx, w_dx = self.visit_geom(prow, phi, f, event)
                if home != d.row[O]:
                    continue
                e = d.copy()
                if self.visit_constraints(e, p, O, W, f, event, ev_dx, w_dx, rod=isrod):
                    yield e
        if self.nmax - n < 2:
            return
        for phi in SIDES:
            for f in [NXV] + SIDES:
                if f == phi or f == tuple(-c for c in phi):
                    continue
                for kind, event in (("O", "out"), ("O", "back"), ("R", "out")):
                    ev_row, home, w_row, ev_dx, w_dx = self.visit_geom(prow, phi, f, event)
                    if any(r not in self.rows for r in (ev_row, home, w_row)):
                        continue
                    if home == prow or w_row == prow and w_dx == ev_dx:
                        continue
                    e = d.copy()
                    O = e.add(kind, home, phi if kind == "O" else None)
                    W = e.add("W", w_row, f)
                    e.visit[O] = (W, f)
                    e.slot[W]["shuttle"] = O
                    for g in self.power_options(e, W, nested=True):
                        h = g.copy()
                        if self.visit_constraints(h, p, O, W, f, event, ev_dx, w_dx,
                                                  rod=(kind == "R")):
                            yield h

    # ---- movers ------------------------------------------------------------------------
    def glue_extra(self, d, b):
        return 1 + len(d.slot[b].get("glue", ()))

    def set_push(self, d, P, b, k):
        L = self.L
        base, C = d.ext[P]
        w = (k + 1) * L - C
        if not d.rng(base, b, w, w):
            return False
        d.slot[P]["push%d" % k] = b
        d.mover[b] = (P, "push%d" % k)
        d.load[P] += self.glue_extra(d, b)
        return d.load[P] <= PL

    def set_pull(self, d, Q, b):
        L = self.L
        base, C = d.ret[Q]
        w = -L - C
        if not d.rng(base, b, w, w):
            return False
        d.slot[Q]["pull"] = b
        d.mover[b] = (Q, "pull")
        d.load[Q] += self.glue_extra(d, b)
        return d.load[Q] <= PL

    def set_glue(self, d, S, b):
        if not d.rng(S, b, 0, 0):
            return False
        d.slot[S]["glue"] = d.slot[S].get("glue", ()) + (b,)
        d.mover[b] = (S, "glue")
        if d.mover[S] is not None:
            m = d.mover[S][0]
            d.load[m] += 1
            if d.load[m] > PL:
                return False
        return True

    def mover_options(self, d, b):
        row = d.row[b]
        n = len(d.kind)
        kb = d.kind[b]
        pushonly = kb == "G"
        for P in range(n):
            if P == b or d.row[P] != row:
                continue
            if d.kind[P] == "P":
                for k in (1, 2):
                    if d.slot[P].get("push%d" % k) is None:
                        e = d.copy()
                        if self.set_push(e, P, b, k):
                            yield e
            elif d.kind[P] == "Q" and d.slot[P].get("pull") is None and not pushonly:
                e = d.copy()
                if self.set_pull(e, P, b):
                    yield e
        if kb not in "SG" and d.visit[b] is None and d.slot[b].get("glue") is None:
            for S in range(n):
                if d.kind[S] == "S" and S != b and d.row[S] in self.glue_sides(row) \
                        and len(d.slot[S].get("glue", ())) < PL - 1:
                    e = d.copy()
                    if self.set_glue(e, S, b):
                        yield e
        if sum(1 for m in d.mover if m is not None and m[1] == "inject") < self.free_moves:
            e = d.copy()
            e.mover[b] = (-1, "inject")
            yield e
        if n >= self.nmax:
            return
        for kind in ("P",) if pushonly else ("P", "Q"):
            e = d.copy()
            P = e.add(kind, row)
            for f in self.power_options(e, P):
                if kind == "P":
                    for k in (1, 2):
                        g = f.copy()
                        if self.set_push(g, P, b, k):
                            yield g
                else:
                    g = f.copy()
                    if self.set_pull(g, P, b):
                        yield g
        if kb not in "SG" and d.visit[b] is None and d.slot[b].get("glue") is None:
            for r in self.glue_sides(row):
                e = d.copy()
                S = e.add("S", r)
                if self.set_glue(e, S, b):
                    yield e

    # ---- driver ------------------------------------------------------------------------
    def capacity_ok(self, d):
        n = len(d.kind)
        unmoved = sum(1 for m in d.mover if m is None)
        free = sum(PL - d.load[i] for i in range(n) if d.kind[i] in "PQ")
        if unmoved > free + (self.nmax - n):
            return False
        if self.free_moves or PL != 2:
            return True
        # every unmoved block with no possible mover among the existing blocks needs a new
        # block in its row (a new pusher serves two of them) or a new slime beside it
        stuck = {}
        for b in range(n):
            if d.mover[b] is not None:
                continue
            row = d.row[b]
            ok = False
            for P in range(n):
                if P == b or d.row[P] != row or d.load[P] >= PL:
                    continue
                if d.kind[P] == "P" and (d.slot[P].get("push1") is None or
                                         d.slot[P].get("push2") is None):
                    ok = True
                    break
                if d.kind[P] == "Q" and d.slot[P].get("pull") is None and d.kind[b] != "G":
                    ok = True
                    break
            if not ok and d.kind[b] not in "SG" and d.visit[b] is None:
                gs = self.glue_sides(row)
                for S in range(n):
                    if d.kind[S] == "S" and S != b and d.row[S] in gs and                             len(d.slot[S].get("glue", ())) < PL - 1:
                        ok = True
                        break
            if not ok:
                stuck[row] = stuck.get(row, 0) + 1
        need = sum((c + 1) // 2 for c in stuck.values())
        return need <= self.nmax - n

    def run(self, seed="Q"):
        if seed == "compact":
            return self.run_compact()
        if seed == "rodq":
            return self.run_rodq()
        d = Design()
        c = self.rows[len(self.rows) // 2] if self.seed_row is None else self.seed_row
        p = d.add(seed, c)
        # the seed sits in the centre row: keep one child per orbit of the row-grid symmetries
        mats = [(1, 0, 0, 1), (0, -1, 1, 0), (-1, 0, 0, -1), (0, 1, -1, 0),
                (1, 0, 0, -1), (-1, 0, 0, 1), (0, 1, 1, 0), (0, -1, -1, 0)]
        if len(set(r[1] for r in self.rows)) == 1:
            mats = mats[:1] + [(-1, 0, 0, 1)]
        if self.sym > 1 or self.seed_row is not None:
            mats = mats[:1]

        def tv(m, v):
            return None if v is None else (v[0], m[0] * v[1] + m[1] * v[2], m[2] * v[1] + m[3] * v[2])

        def key(e, m):
            out = []
            for i in range(len(e.kind)):
                r = e.row[i]
                rr = (c[0] + m[0] * (r[0] - c[0]) + m[1] * (r[1] - c[1]),
                      c[1] + m[2] * (r[0] - c[0]) + m[3] * (r[1] - c[1]))
                vis = None if e.visit[i] is None else (e.visit[i][0], tv(m, e.visit[i][1]))
                out.append((e.kind[i], rr, tv(m, e.face[i]), vis, e.src[i], e.ext[i], e.ret[i]))
            return tuple(map(repr, out)), tuple(map(tuple, e.D))

        if getattr(self, "_root", None) is not None:
            kids = list(self._root)
            if self.rand is not None:
                self.rand.shuffle(kids)
            for e in kids:
                self.dfs(e)
            return
        seen = set()
        kids = []
        if seed not in PISTONS:
            if seed == "O":
                d.face[p] = PXV
            self.log("root: non-piston seed")
            self.dfs(d)
            return
        for e in self.power_options(d, p):
            ks = [key(e, m) for m in mats]
            canon = min(ks)
            if canon in seen:
                continue
            seen.add(canon)
            kids.append(e)
        self.log(f"root children {len(kids)} (symmetry-reduced)")
        self._root = list(kids)
        if self.rand is not None:
            self.rand.shuffle(kids)
        for e in kids:
            self.dfs(e)

    def run_rodq(self):
        """Seed: inchworm [P, Q] (P pushes Q, Q pulls P) with Q held by a same-row rod R
        (rodq_inchworm.py); P gets any source."""
        L = self.L
        r = self.rows[len(self.rows) // 2]
        d = Design()
        P, Q, Rr = d.add("P", r), d.add("Q", r), d.add("R", r)
        C = 2 * L + 1
        if not d.rng(Q, Rr, C - L + 2, C - 4):
            return
        d.ext[Q], d.ret[Q], d.src[Q] = (Q, 2), (Rr, C), ("RS", Rr)
        for e in self.power_options(d, P):
            h = e.copy()
            if self.set_push(h, P, Q, 1) and self.set_pull(h, Q, P):
                self.dfs(h)

    def run_compact(self):
        """Seed: compact core {A, g2} + {g, Q}, each piston with any source."""
        r, s = (1, 1), (1, 2)
        d = Design()
        A, g = d.add("P", r), d.add("S", r)
        Q, g2 = d.add("Q", s), d.add("S", s)
        for e in self.power_options(d, A):
            for f in self.power_options(e, Q):
                h = f.copy()
                ok = self.set_glue(h, g, Q) and self.set_push(h, A, g, 1)
                ok = ok and self.set_glue(h, g2, A) and self.set_pull(h, Q, g2)
                if ok:
                    self.dfs(h)

    def dfs(self, d):
        self.nodes += 1
        if self.nodes % 200000 == 0:
            self.log(f"nodes {self.nodes} finished {self.finished} concrete {self.concrete} "
                     f"abstract_ok {self.abstract_ok} hits {len(self.hits)} "
                     f"{time.time() - self.t0:.0f}s")
        if self.budget and self.nodes - self.restart_nodes > self.budget:
            raise Budget()
        if not self.capacity_ok(d):
            return
        todo = [i for i, m in enumerate(d.mover) if m is None]
        if not todo:
            if any(d.kind[i] == "P" and d.slot[i].get("push2") is not None
                   and d.slot[i].get("push1") is None for i in range(len(d.kind))):
                return
            self.finish(d)
            return
        if self.rand is not None:
            kids = list(self.mover_options(d, self.rand.choice(todo)))
            self.rand.shuffle(kids)
            # prefer options that add few blocks (closing needs), random within a size
            kids.sort(key=lambda e: len(e.kind))
            for e in kids:
                self.dfs(e)
            return
        if not self.failfirst or len(todo) == 1:
            for e in self.mover_options(d, todo[0]):
                self.dfs(e)
            return
        # fail-first: branch on the unmoved block with the fewest mover options
        best = None
        for b in todo:
            kids = list(self.mover_options(d, b))
            if best is None or len(kids) < len(best):
                best = kids
            if not best:
                return
        for e in best:
            self.dfs(e)

    # ---- finished designs --------------------------------------------------------------
    def finish(self, d):
        key = (tuple(d.kind), tuple(d.row), tuple(d.face), tuple(d.src), tuple(d.mover),
               tuple(d.ext), tuple(d.ret))
        if key in self.seen:
            return
        self.seen.add(key)
        self.finished += 1
        if self.finished % 1000 == 0:
            self.log(f"finished {self.finished} (concrete {self.concrete}, abstract_ok "
                     f"{self.abstract_ok})")
        for u in self.solutions(d):
            self.concrete += 1
            dd, uu = self.expand(d, u)
            res = check(self.L, dd, uu)
            if res is None:
                continue
            self.abstract_ok += 1
            desc = describe(d, u)
            self.log(f"ABSTRACT OK n={len(d.kind)} (expanded {len(dd.kind)}): {desc}")
            if TORUS:
                ok, info = False, "not run (torus design: abstract check only)"
            elif self.free_pulses or self.free_moves:
                ok, info = False, "not run (design has injections: %d pulses, %d moves)" % (
                    sum(1 for x in d.src if x and x[0] == "I"),
                    sum(1 for m in d.mover if m and m[1] == "inject"))
            else:
                ok, info = real_check(self.L, dd, uu, res)
            self.log(f"   real sim: {info}")
            rec = {"L": self.L, "design": desc, "u": u, "real": info, "ok": ok,
                   "kind": d.kind, "row": d.row, "face": d.face, "src": d.src,
                   "mover": d.mover, "ext": d.ext, "ret": d.ret, "visit": d.visit}
            self.hits.append(rec)
            if self.out:
                with open(self.out / "hits.jsonl", "a") as fh:
                    fh.write(json.dumps(rec) + "\n")

    def expand(self, d, u):
        """The full design (all rotated copies) of a quotient design."""
        if self.sym == 1:
            return d, u
        n = len(d.kind)
        idx = {}
        e = Design()
        uu = []
        for i in range(n):
            for j in (range(self.sym) if d.row[i] != (0, 0) else [0]):
                idx[i, j] = e.add(d.kind[i], self.rot(d.row[i], j),
                                  None if d.face[i] is None else self.rotv(d.face[i], j))
                uu.append(u[i])

        def off(a, b):
            """k with: copy 0 of a touches copy k of b (glue partners)."""
            for q, c, k in self.real_nbrs(d.row[a]):
                if c == d.row[b]:
                    return (-k) % self.sym
            raise ValueError((a, b))

        def cp(i, j):
            return idx[i, j] if (i, j) in idx else idx[i, 0]

        for (i, j), m in idx.items():
            bE, CE = d.ext[i] if d.ext[i] is not None else (None, None)
            if bE is not None:
                e.ext[m] = (cp(bE, 0), CE)
                bR, CR = d.ret[i]
                e.ret[m] = (cp(bR, 0), CR)
            if d.src[i] is not None:
                e.src[m] = (d.src[i][0],) + tuple(cp(x, 0) for x in d.src[i][1:])
            if d.mover[i] is not None and d.mover[i][1] == "inject":
                e.mover[m] = d.mover[i]
            elif d.mover[i] is not None:
                mv, how = d.mover[i]
                e.mover[m] = (cp(mv, (j + off(i, mv)) % self.sym) if how == "glue"
                              else cp(mv, j), how)
            for key, v in d.slot[i].items():
                if key == "glue":
                    e.slot[m]["glue"] = tuple(cp(b, (j + off(i, b)) % self.sym) for b in v)
                else:
                    e.slot[m][key] = cp(v, j)
            e.load[m] = d.load[i]
        return e, uu

    def solutions(self, d):
        n = len(d.kind)
        out = []
        D = d.D

        def rec(k, u):
            if len(out) >= self.max_sol:
                return
            if k == n:
                out.append(list(u))
                return
            lo, hi = -INF, INF
            for i in range(k):
                hi = min(hi, u[i] + D[i][k])
                lo = max(lo, u[i] - D[k][i])
            lo, hi = max(lo, -8 * self.L), min(hi, 8 * self.L)
            vals = list(range(lo, hi + 1))
            # spread the enumeration: values in a fixed pseudo-random order (lexicographic
            # order would only ever vary the last few blocks within max_sol solutions)
            vals.sort(key=lambda v: (v * 2654435761 + k * 97) % 1000003)
            for v in vals:
                u.append(v)
                rec(k + 1, u)
                u.pop()
                if len(out) >= self.max_sol:
                    return

        rec(1, [0])
        return out


def describe(d, u):
    parts = []
    for i in range(len(d.kind)):
        s = f"{i}:{d.kind[i]}@{d.row[i]} u={u[i]}"
        if d.face[i] is not None and d.kind[i] in "OW":
            s += f" face={d.face[i]}"
        if d.src[i] is not None:
            s += f" src={d.src[i]}"
        if d.mover[i] is not None:
            s += f" mover={d.mover[i]}"
        parts.append(s)
    return "; ".join(parts)


# ---- exact one-period check ------------------------------------------------------------
def make_timeline(L, d, u):
    n = len(d.kind)
    pist = [i for i in range(n) if d.kind[i] in PISTONS]
    sched = {}
    for p in pist:
        bE, CE = d.ext[p]
        bR, CR = d.ret[p]
        sched[p] = (u[p] - u[bE] + CE, u[p] - u[bR] + CR)

    def col(b, t):
        return (t + u[b] - 1) // L

    def arr(b, x):
        return L * x - u[b]

    def visit_times(o, x):
        W, f = d.visit[o]
        xw = x + (1 if f == NXV else 0)
        a = arr(W, xw)
        e, r = sched[W]
        return a + e, a + r

    def cell(b, t):
        x = col(b, t)
        c = (x, d.row[b][0], d.row[b][1])
        if d.visit[b] is not None:
            v, bk = visit_times(b, x)
            if v + 1 <= t <= bk:
                c = vadd(c, d.visit[b][1])
        return c

    def moving(b, t):
        x = col(b, t)
        if t - arr(b, x) == 1:
            return True
        if d.visit[b] is not None:
            v, bk = visit_times(b, x)
            if t in (v + 1, bk + 1):
                return True
        return False

    def rel(b, t):
        return t - arr(b, col(b, t))

    def pstate(p, t):
        k = rel(p, t)
        e, r = sched[p]
        if k <= e:
            return 0
        if k == e + 1:
            return 1
        if k <= r:
            return 2
        if k == r + 1:
            return 3
        return 0

    return pist, sched, col, arr, cell, moving, rel, pstate, visit_times


def check(L, d, u):
    """Snapshot-exact check of one period. Returns {'sched', 'rodface'} or None."""
    n = len(d.kind)
    pist, sched, col, arr, cell, moving, rel, pstate, visit_times = make_timeline(L, d, u)
    for p in pist:
        e, r = sched[p]
        if not (2 <= e and r >= e + 2 and r <= L - 2):
            return None
    memo = {}

    def occ(t):
        if t in memo:
            return memo[t]
        o = {}
        bad = False
        for b in range(n):
            c = cell(b, t)
            if c in o:
                bad = True
                break
            o[c] = ("B", b)
        if not bad:
            for p in pist:
                if pstate(p, t) in (1, 2):
                    c = vadd(cell(p, t), d.face[p])
                    if c in o:
                        bad = True
                        break
                    o[c] = ("A", p)
        memo[t] = None if bad else o
        return memo[t]

    for t in range(-1, L + 1):
        if occ(t) is None:
            return None

    def adj(c1, c2):
        if TORUS:
            dy = abs(c1[1] - c2[1])
            return abs(c1[0] - c2[0]) + min(dy, TORUS - dy) + abs(c1[2] - c2[2]) == 1
        return sum(abs(a - b) for a, b in zip(c1, c2)) == 1

    rodface = {}
    for r in range(n):
        if d.kind[r] != "R":
            continue
        if d.face[r] is not None:          # rod chosen to hard-power a relay
            rodface[r] = d.face[r]
            continue
        for f in FACES6:
            ok = True
            for t in range(L):
                o = occ(t).get(vadd(cell(r, t), f))
                if o and o[0] == "B" and d.kind[o[1]] in "SGT":
                    ok = False
                    break
            if ok:
                rodface[r] = f
                break
        else:
            return None

    def events(s, t):
        """Ticks tt in (t-4, t-1] at which observer s moved."""
        out = []
        for tt in (t - 2, t - 3):
            x = col(s, tt + 1)
            if arr(s, x) == tt:
                out.append(tt)
            if d.visit[s] is not None:
                for xx in (x - 1, x, x + 1):
                    v, bk = visit_times(s, xx)
                    if tt in (v, bk):
                        out.append(tt)
        return out

    def pulse_cells(t):
        out = []
        for s in range(n):
            if d.kind[s] == "O":
                for tt in events(s, t):
                    out.append(vadd(cell(s, tt + 2), (0, d.face[s][1], d.face[s][2]))
                               if d.face[s][0] == 0 else vadd(cell(s, tt + 2), d.face[s]))
        return out

    def powered(p, t):
        c = cell(p, t)
        front = vadd(c, d.face[p])
        o = occ(t)
        for s in range(n):
            if d.kind[s] == "R" and not moving(s, t) and rel(s, t) >= 2:
                cs = cell(s, t)
                if adj(cs, c) and cs != front:
                    return True
                if d.face[s] is not None:
                    tc = vadd(cs, d.face[s])
                    x = o.get(tc)
                    if x and x[0] == "B" and d.kind[x[1]] in "SGT" and not moving(x[1], t)                             and adj(tc, c) and tc != front:
                        return True
        for pc in pulse_cells(t):
            if pc == c:
                return True
            x = o.get(pc)
            if x and x[0] == "B" and d.kind[x[1]] in "SGT" and not moving(x[1], t)                     and adj(pc, c) and pc != front:
                return True
        return False

    for p in pist:
        a = arr(p, 0)
        e, r = sched[p]
        lenient = (d.src[p] is not None and d.src[p][0] != "R")
        injected = d.src[p] is not None and d.src[p][0] == "I"
        for k in range(2, L + 1):
            if lenient and k == e + 1:
                continue
            if injected:
                if not (e <= k < r) and powered(p, a + k):
                    return None
                continue
            if (e <= k < r) != powered(p, a + k):
                return None

    def movable(b, t):
        if moving(b, t) or rel(b, t) <= 1:
            return False
        if d.kind[b] in PISTONS and pstate(b, t) != 0:
            return False
        return True

    def glue_set(S, t, exclude):
        c = cell(S, t)
        o = occ(t)
        got = []
        for f in FACES6:
            x = o.get(vadd(c, f))
            if x is None or x[0] == "A" or x[1] in exclude or d.kind[x[1]] == "G":
                continue
            if movable(x[1], t):
                got.append(x[1])
        return got

    for p in pist:
        a = arr(p, 0)
        e, r = sched[p]
        t = a + e
        o = occ(t)
        if o is None:
            return None
        c = cell(p, t)
        D = d.face[p]
        line = []
        k = 1
        cc = c
        while k <= 4:
            cc = vadd(cc, D)
            x = o.get(cc)
            if x is None:
                break
            line.append(x[1] if x[0] == "B" else -1)
            k += 1
        kp = d.kind[p]
        if line and d.src[p] is not None and d.src[p][0] in ("R", "RS", "RR") and line[0] == -1:
            # rod-held pistons stay angry and retry: accept if the blocking arm is gone at e+1
            o1 = occ(t + 1)
            if o1 is None or vadd(c, D) in o1 and o1[vadd(c, D)] != ("A", p):
                return None
            line = [x for x in line[1:]] if kp != "Q" else []
            if kp != "Q":
                return None  # keep it simple: retries only for pullers
        if kp == "Q":
            if line:
                return None
        elif kp == "W":
            if line != [d.slot[p]["shuttle"]] or not movable(line[0], t):
                return None
        else:
            want = [w for w in (d.slot[p].get("push1"), d.slot[p].get("push2")) if w is not None]
            if line != want:
                return None
            moved = set(line)
            for b in line:
                if not movable(b, t):
                    return None
                if d.kind[b] == "S":
                    gs = glue_set(b, t, {p} | set(line))
                    if sorted(gs) != sorted(d.slot[b].get("glue", ())):
                        return None
                    moved |= set(gs)
            if len(moved) > PL:
                return None
        if kp in "QW":
            t2 = a + r
            o2 = occ(t2)
            if o2 is None:
                return None
            c2 = cell(p, t2)
            x = o2.get(vadd(vadd(c2, D), D))
            got = x[1] if (x and x[0] == "B") else None
            if got is not None and (not movable(got, t2) or d.kind[got] == "G"):
                got = None
            want = d.slot[p].get("pull") if kp == "Q" else d.slot[p].get("shuttle")
            if got != want:
                return None
            if got is not None and d.kind[got] == "S":
                gs = glue_set(got, t2, {p, got})
                if sorted(gs) != sorted(d.slot[got].get("glue", ())):
                    return None
    return {"sched": sched, "rodface": rodface}


# ---- real simulator check ----------------------------------------------------------------
DIRS = {(1, 0, 0): 0, (-1, 0, 0): 1, (0, 1, 0): 2, (0, -1, 0): 3, (0, 0, 1): 4, (0, 0, -1): 5}


def build_blocks(L, d, u, res):
    from fastflyer import Block, Kind
    n = len(d.kind)
    pist, sched, col, arr, cell, moving, rel, pstate, visit_times = make_timeline(L, d, u)
    t0 = None
    for t in range(L):
        clean = True
        for b in range(n):
            if moving(b, t) or rel(b, t) <= 1:
                clean = False
            if d.kind[b] == "O" or d.visit[b] is not None:
                x = col(b, t)
                evs = [arr(b, x)]
                if d.visit[b] is not None:
                    for xx in (x - 1, x, x + 1):
                        evs += list(visit_times(b, xx))
                if any(0 <= t - ev <= 3 for ev in evs):
                    clean = False
                if d.visit[b] is not None and cell(b, t) != (col(b, t), d.row[b][0], d.row[b][1]):
                    clean = False
            if d.kind[b] in PISTONS and pstate(b, t) in (1, 3):
                clean = False
        if clean:
            t0 = t
            break
    if t0 is None:
        return None
    blocks = {}
    off = (4, 9, 9)
    for b in range(n):
        c = vadd(cell(b, t0), off)
        k = d.kind[b]
        if k in PISTONS:
            st = pstate(b, t0)
            blocks[c] = Block.piston(DIRS[d.face[b]], sticky=(k != "P"), state=st)
            if st == 2:
                blocks[vadd(c, d.face[b])] = Block(Kind.PISTON_ARM)
        elif k == "R":
            blocks[c] = Block.rod(DIRS[res["rodface"][b]])
        elif k == "O":
            blocks[c] = Block.observer(DIRS[d.face[b]])
        elif k == "S":
            blocks[c] = Block(Kind.SLIME)
        elif k == "T":
            blocks[c] = Block(Kind.SMOOTH_STONE)
        elif k == "G":
            blocks[c] = Block(Kind.GLAZED_TERRACOTTA)
    return blocks


def real_check(L, d, u, res, periods=4):
    from fastflyer import Flyer, Block, Kind
    from fastflyer.research import simulate
    blocks = build_blocks(L, d, u, res)
    if blocks is None:
        return False, "no clean snapshot"
    tmp = Path(tempfile.mkdtemp())
    good = total = 0
    for seed in (0, 1, 2, 5, 42):
        for ph in (0, 7, 8, 15):
            total += 1
            f = Flyer(phase_x=ph, phase_z=ph, rng_state=seed, push_limit=PL)
            f.set((0, 0, 0), Block(Kind.GLASS))
            for p, blk in blocks.items():
                f.set(p, blk)
            f.save(tmp / "s.flyer")
            ok = True
            for k in range(1, periods + 1):
                simulate(tmp / "s.flyer", tmp / "e.flyer", k * L)
                g = Flyer.load(tmp / "e.flyer")
                got = {p: b for p, b in g.blocks() if b.kind != Kind.GLASS}
                want = {(x + k, y, z): b for (x, y, z), b in blocks.items()}
                if got != want:
                    ok = False
                    break
            if ok:
                good += 1
    return good == total, f"{good}/{total} runs shift +1 per period for {periods} periods"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("L", type=int)
    ap.add_argument("nmax", type=int)
    ap.add_argument("--dim", type=int, default=3)
    ap.add_argument("--grid", type=int, default=3)
    ap.add_argument("--max-sol", type=int, default=400)
    ap.add_argument("--out", type=str, default=None)
    ap.add_argument("--seed", type=str, default="Q")
    ap.add_argument("--no-visits", action="store_true")
    ap.add_argument("--no-glazed", action="store_true")
    ap.add_argument("--pl", type=int, default=2)
    ap.add_argument("--sym", type=int, default=1, choices=[1, 2, 4],
                    help="search designs invariant under a 2- or 4-fold rotation about row (0,0)")
    ap.add_argument("--radius", type=int, default=2, help="row box |y|,|z| <= radius for --sym")
    ap.add_argument("--seed-row", type=str, default=None, help="y,z of the seed piston")
    ap.add_argument("--torus", type=int, default=0,
                    help="period P >= 3: rows (y mod P, z), an infinite y-periodic crystal (abstract only)")
    ap.add_argument("--restarts", type=int, default=0,
                    help="randomised DFS: this many restarts (random branch order) of --budget nodes")
    ap.add_argument("--budget", type=int, default=200000)
    ap.add_argument("--free-pulses", type=int, default=0,
                    help="diagnostic: allow K injected piston pulses (abstract check only)")
    ap.add_argument("--free-moves", type=int, default=0,
                    help="diagnostic: allow K injected block moves (abstract check only)")
    ap.add_argument("--ff", action="store_true", help="fail-first branching")
    a = ap.parse_args()
    global PL, TORUS
    PL = a.pl
    TORUS = a.torus
    g = a.grid
    rows = [(y, z) for y in range(g) for z in (range(g) if a.dim == 3 else [0])]
    if a.torus:
        rows = [(y, z) for y in range(a.torus) for z in (range(g) if a.dim == 3 else [0])]
    out = Path(a.out) if a.out else None
    if out:
        out.mkdir(parents=True, exist_ok=True)

    def log(msg):
        print(msg, flush=True)
        if out:
            with open(out / "log.txt", "a") as fh:
                fh.write(msg + "\n")

    s = Search(a.L, a.nmax, rows, a.max_sol, out, log, visits=not a.no_visits,
               glazed=not a.no_glazed, failfirst=a.ff,
               sym=a.sym, radius=a.radius)
    s.free_pulses, s.free_moves = a.free_pulses, a.free_moves
    if a.torus and not a.seed_row:
        s.seed_row = (0, g // 2 if a.dim == 3 else 0)
    if a.seed_row:
        s.seed_row = tuple(int(v) for v in a.seed_row.split(","))
    elif a.sym > 1:
        s.seed_row = (1, 0)
    log(f"L={a.L} nmax={a.nmax} dim={a.dim} grid={g} seed={a.seed} visits={not a.no_visits} "
        f"glazed={not a.no_glazed} sym={a.sym} radius={a.radius} seed_row={s.seed_row}")
    if a.restarts:
        import random
        s.budget = a.budget
        for k in range(a.restarts):
            s.rand = random.Random(k)
            s.restart_nodes = s.nodes
            try:
                s.run(a.seed)
            except Budget:
                pass
            if k % 10 == 0:
                log(f"restart {k} nodes {s.nodes} finished {s.finished} hits {len(s.hits)}")
    else:
        s.run(a.seed)
    log(f"DONE nodes {s.nodes} finished {s.finished} concrete {s.concrete} "
        f"abstract_ok {s.abstract_ok} hits {len(s.hits)} "
        f"real_ok {sum(1 for h in s.hits if h['ok'])} {time.time() - s.t0:.0f}s")


if __name__ == "__main__":
    main()
