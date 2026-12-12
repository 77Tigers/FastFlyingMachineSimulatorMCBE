"""CP-SAT router: given a piston skeleton (fixed pistons, column alternatives, fixed sources, required glue),
choose each body's glue / redstone / observer cells so that the space-time rules of tools/spacetime.py hold,
minimising the maximum action load.

Skeleton format (Python dict):
  bodies: name -> dict(word=(6 bits), mat='S'|'H', box=((x0,x1),(y0,y1),(z0,z1)) in body-local slot-0 coords,
                       req=[cells], forbid=[cells], rb=True/False (may place RBs), obs=True/False, fixed_rb=[cells],
                       fixed_obs=[(cell, dir)])
  pistons: list of spacetime.Piston (absolute slot-0-frame trajectories)
  columns: list of dict(host=name, lanes=[[Piston alt per fire slot] per lane])
"""
import sys, pathlib, itertools, collections
ROOT = pathlib.Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'tools'))
from spacetime import Design, Piston, DIRS, add, sx, nb
from ortools.sat.python import cp_model

LAT = (2, 3, 4, 5)  # observer facings allowed (sideways only)


def box_cells(box):
    (x0, x1), (y0, y1), (z0, z1) = box
    return [(x, y, z) for x in range(x0, x1 + 1) for y in range(y0, y1 + 1) for z in range(z0, z1 + 1)]


class Router:
    def __init__(self, sk, L_max=40, obs_dirs=LAT, pulse_free=True):
        self.sk = sk
        self.m = cp_model.CpModel()
        self.B = sk['bodies']
        self.D = {b: [sum(v['word'][:t]) for t in range(7)] for b, v in self.B.items()}
        self.P = list(sk['pistons'])
        self.cols = sk.get('columns', [])
        self.alts = []          # (piston, column index or None)
        self.lane_of = {}
        for p in self.P: self.alts.append((p, None))
        for ci, c in enumerate(self.cols):
            for li, lane in enumerate(c['lanes']):
                for p in lane:
                    self.alts.append((p, ci)); self.lane_of[id(p)] = (ci, li)
        self.obs_dirs = obs_dirs
        self.off = set(sk.get('off', []))
        self.build(L_max)

    # --------------------------------------------------------------- helpers
    def mv(self, b, t): return bool(self.B[b]['word'][t % 6])

    def abs_(self, b, c, t): return sx(c, self.D[b][t])

    def loc(self, b, a, t):
        c = sx(a, -self.D[b][t])
        return c if c in self.cells[b] else None

    def build(self, L_max):
        m = self.m
        self.cells = {b: set(box_cells(v['box'])) - set(map(tuple, v.get('forbid', []))) for b, v in self.B.items()}
        G, R, O = {}, {}, {}
        for b, v in self.B.items():
            for c in self.cells[b]:
                G[b, c] = m.NewBoolVar(f'g_{b}_{c}')
                if v.get('rb', False): R[b, c] = m.NewBoolVar(f'r_{b}_{c}')
                if v.get('obs', False):
                    for d in self.obs_dirs: O[b, c, d] = m.NewBoolVar(f'o_{b}_{c}_{d}')
            for c in v.get('req', []): m.Add(G[b, tuple(c)] == 1)
            for c in v.get('fixed_rb', []):
                c = tuple(c)
                if (b, c) not in R: R[b, c] = m.NewBoolVar(f'r_{b}_{c}')
                m.Add(R[b, c] == 1)
            for c, d in v.get('fixed_obs', []):
                c = tuple(c)
                if (b, c, d) not in O: O[b, c, d] = m.NewBoolVar(f'o_{b}_{c}_{d}')
                m.Add(O[b, c, d] == 1)
        self.G, self.R, self.O = G, R, O
        # item(b,c): any block of body b at c
        IT = {}
        for b in self.B:
            for c in self.cells[b]:
                lits = [G[b, c]] + ([R[b, c]] if (b, c) in R else []) + [O[b, c, d] for d in self.obs_dirs if (b, c, d) in O]
                if len(lits) > 1:
                    m.Add(sum(lits) <= 1)
                    it = m.NewBoolVar(f'it_{b}_{c}'); m.Add(it == sum(lits))
                else:
                    it = lits[0]
                IT[b, c] = it
        self.IT = IT
        SRC = {}
        for b in self.B:
            for c in self.cells[b]:
                lits = ([R[b, c]] if (b, c) in R else []) + [O[b, c, d] for d in self.obs_dirs if (b, c, d) in O]
                if lits:
                    s = m.NewBoolVar(f's_{b}_{c}'); m.Add(s == sum(lits)); SRC[b, c] = s
        self.SRC = SRC

        # fixed piston occupancy per slot
        for t in range(6):
            fixed = {}   # abs -> description, static?
            for p, ci in self.alts:
                key = p.name
                fixed.setdefault(p.P[t], []).append(('P', p, ci))
                if (t - 1) % 6 == p.f: fixed.setdefault(sx(p.P[t], p.face), []).append(('A', p, ci))
            heads = {sx(p.P[t], p.face): p for p, ci in self.alts if p.f == t and p.sticky}
            pullcell = {}
            for p, ci in self.alts:
                if p.sticky and (t - 1) % 6 == p.f: pullcell[sx(p.P[t], -1)] = (p, sx(p.P[t], -2))
            # (2) occupancy: body items vs fixed items, and body vs body
            occ = collections.defaultdict(list)
            for b in self.B:
                for c in self.cells[b]:
                    occ[self.abs_(b, c, t)].append(IT[b, c])
            for a, lits in occ.items():
                if a in fixed:
                    for l in lits: m.Add(l == 0)
                elif len(lits) > 1:
                    m.Add(sum(lits) <= 1)
            # heads must be empty and not entered
            for a, p in heads.items():
                for l in occ.get(a, []): m.Add(l == 0)
                for b in self.B:
                    if self.mv(b, t):
                        c = self.loc(b, sx(a, -1), t)
                        if c is not None: m.Add(IT[b, c] == 0)
            # (3) destinations of moving body items
            for b in (self.B if 'dest' not in self.off else []):
                if not self.mv(b, t): continue
                for c in self.cells[b]:
                    a = self.abs_(b, c, t); d = sx(a, 1)
                    if d in fixed:
                        bad = False
                        for kind, p, ci in fixed[d]:
                            if kind == 'A':
                                if not (p.sticky and pullcell.get(d, (None, None))[1] == a): bad = True
                            elif p.frozen(t): bad = True
                        if bad: m.Add(IT[b, c] == 0)
                    for b2 in self.B:
                        # resting: blocked; moving: pushed by whichever group fires first (sequential pushes)
                        if b2 == b or (self.mv(b2, t) and 'seq' in self.off): continue
                        c2 = self.loc(b2, d, t)
                        if c2 is not None: m.AddBoolOr([IT[b, c].Not(), IT[b2, c2].Not()])
            # moving pistons must not run into resting bodies; into a moving body only if no other group grabs them
            for p, ci in self.alts:
                if p.frozen(t): continue
                d = sx(p.P[t], 1)
                for b2 in self.B:
                    c2 = self.loc(b2, d, t)
                    if c2 is None: continue
                    if not self.mv(b2, t):
                        m.Add(IT[b2, c2] == 0); continue
                    if 'seq' in self.off: continue
                    for b in self.B:
                        if b == b2 or not self.mv(b, t): continue
                        for l in self.grab_lits(b, p.P[t], t):
                            m.AddBoolOr([IT[b2, c2].Not(), l.Not()])
            # a piston about to fire (state 0 until it fires, random order) must not touch moving foreign glue
            for p, ci in (self.alts if 'unfired' not in self.off else []):
                if p.f != t: continue
                for q in nb(p.P[t]):
                    for b in self.B:
                        if b == p.victim or not self.mv(b, t): continue
                        c = self.loc(b, q, t)
                        if c is not None: m.Add(G[b, c] == 0)
            # (5) drags / contacts
            for b in (self.B if 'drag' not in self.off else []):
                for c in self.cells[b]:
                    a = self.abs_(b, c, t)
                    for q in nb(a):
                        for b2 in self.B:
                            if b2 == b: continue
                            c2 = self.loc(b2, q, t)
                            if c2 is None: continue
                            if self.B[b2]['mat'] == self.B[b]['mat'] and b < b2:
                                m.AddBoolOr([G[b, c].Not(), G[b2, c2].Not()])
                            # glue of b touching a source of b2 (moving or not): forbidden (clean)
                            if (b2, c2) in SRC:
                                m.AddBoolOr([G[b, c].Not(), SRC[b2, c2].Not()])
            # (4) carriers
            for p, ci in self.alts:
                if p.frozen(t): continue
                pos = p.P[t]
                lits = []
                for q in nb(pos):
                    for b in self.B:
                        if not self.mv(b, t): continue
                        c = self.loc(b, q, t)
                        if c is not None: lits.append(G[b, c])
                behind = sx(pos, -1)
                fixed_push = False
                for kind, p2, ci2 in fixed.get(behind, []):
                    if kind == 'P' and not p2.frozen(t) and (ci2 is None or ci2 != ci): fixed_push = True
                for b in self.B:
                    if self.mv(b, t):
                        c = self.loc(b, behind, t)
                        if c is not None: lits.append(IT[b, c])
                if not fixed_push and 'carry' not in self.off:
                    if not lits: raise ValueError(f'no possible carrier for {p.name} at slot {t}')
                    m.AddBoolOr(lits)
        # (6) power
        if 'power' not in self.off: self.power_constraints()
        # (8) connectivity
        for b in self.B:
            if 'connect' not in self.off: self.connect(b)
        # (9) loads
        self.L = m.NewIntVar(0, L_max, 'L')
        self.loadvars = {}
        for b in self.B:
            ncell = sum(IT[b, c] for c in self.cells[b])
            for t in range(6):
                if not self.mv(b, t): continue
                riders = []
                lanes = collections.defaultdict(list)
                for p, ci in self.alts:
                    if p.frozen(t): continue
                    near = [G[b, c] for q in nb(p.P[t]) for c in [self.loc(b, q, t)] if c is not None]
                    cb = self.loc(b, sx(p.P[t], -1), t)
                    if cb is not None: near.append(IT[b, cb])
                    if not near: continue
                    r = m.NewBoolVar(f'rid_{b}_{t}_{p.name}')
                    for l in near: m.AddImplication(l, r)
                    key = self.lane_of.get(id(p), (None, p.name))
                    lanes[key].append(r)
                for key, rs in lanes.items():
                    if len(rs) == 1: riders.append(rs[0])
                    else:
                        r = m.NewBoolVar(''); m.AddMaxEquality(r, rs); riders.append(r)
                lv = m.NewIntVar(0, L_max, f'load_{b}_{t}')
                m.Add(lv == ncell + sum(riders))
                m.Add(lv <= self.L)
                self.loadvars[b, t] = lv
        self.ncells = sum(IT.values())

    def power_constraints(self):
        m = self.m
        G, R, O = self.G, self.R, self.O
        for p, ci in self.alts:
            host = self.cols[ci]['host'] if ci is not None else None
            for t in range(6):
                pos = p.P[t]; front = sx(pos, p.face)
                lits = []
                for q in nb(pos):
                    if q == front: continue
                    for b in self.B:
                        c = self.loc(b, q, t)
                        if c is not None and (b, c) in R: lits.append(R[b, c])
                for b in self.B:
                    if not self.mv(b, t - 1): continue
                    for d in self.obs_dirs:
                        o_at = add(pos, tuple(-x for x in DIRS[d]))
                        if o_at == front: continue
                        c = self.loc(b, o_at, t)
                        if c is not None and (b, c, d) in O: lits.append(O[b, c, d])
                want = p.f == t
                home_free = ci is not None and self.mv(host, t) and self.at_home(p, ci, t)
                if want:
                    if ci is None:
                        if not lits: raise ValueError(f'{p.name} cannot be powered at {t}')
                        m.AddBoolOr(lits)
                elif home_free:
                    pass
                else:
                    for l in lits: m.Add(l == 0)
        # observers must not face glue (no hard power) at their pulse slots, nor a resting piston we did not intend
        for (b, c, d), o in O.items():
            for t in range(6):
                if not self.mv(b, t - 1): continue
                tgt = add(self.abs_(b, c, t), DIRS[d])
                for b2 in self.B:
                    c2 = self.loc(b2, tgt, t)
                    if c2 is not None: m.AddBoolOr([o.Not(), G[b2, c2].Not()])

    def grab_lits(self, b, pos, t):
        """literals meaning: moving body b's push would take the piston at pos (glue on any face, item behind)."""
        out = []
        for q in nb(pos):
            c = self.loc(b, q, t)
            if c is not None: out.append(self.G[b, c])
        c = self.loc(b, sx(pos, -1), t)
        if c is not None: out.append(self.IT[b, c])
        return out

    def at_home(self, p, ci, t):
        col = self.cols[ci]; li = self.lane_of[id(p)][1]
        h = col['homes'][li]; D = self.D[col['host']]
        return p.P[t] == sx(h, D[t] - D[col['s0']])

    def connect(self, b):
        m = self.m
        cells = sorted(self.cells[b])
        req = [tuple(c) for c in self.B[b].get('req', [])]
        root = req[0] if req else None
        n = len(cells)
        idx = {c: i for i, c in enumerate(cells)}
        G = self.G
        if root is None:
            # pick any: force at least one glue
            m.AddBoolOr([G[b, c] for c in cells])
        flow = {}
        for c in cells:
            for q in nb(c):
                if q in idx:
                    flow[c, q] = m.NewIntVar(0, n, '')
                    m.Add(flow[c, q] <= n * G[b, c]); m.Add(flow[c, q] <= n * G[b, q])
        if root is not None:
            for c in cells:
                inf = sum(flow[q, c] for q in nb(c) if q in idx)
                outf = sum(flow[c, q] for q in nb(c) if q in idx)
                if c == root:
                    m.Add(inf == 0)
                else:
                    m.Add(inf - outf == G[b, c])
        # sources attached to own glue
        for c in cells:
            if (b, c) in self.SRC:
                m.AddBoolOr([self.SRC[b, c].Not()] + [G[b, q] for q in nb(c) if q in idx])

    def solve(self, time=60, workers=8, minimize_cells=True, L_fix=None, log=False):
        m = self.m
        if L_fix is not None: m.Add(self.L <= L_fix)
        m.Minimize(self.L * 1000 + (self.ncells if minimize_cells else 0))
        s = cp_model.CpSolver()
        s.parameters.max_time_in_seconds = time
        s.parameters.num_workers = workers
        s.parameters.log_search_progress = log
        st = s.Solve(m)
        self.status = s.StatusName(st)
        if st not in (cp_model.OPTIMAL, cp_model.FEASIBLE): return None
        self.sol = s
        return s.Value(self.L)

    def design(self):
        s = self.sol
        d = Design()
        for b, v in self.B.items():
            d.body(b, v['word'], v['mat'])
            for c in self.cells[b]:
                if s.Value(self.G[b, c]): d.glue(b, c)
                if (b, c) in self.R and s.Value(self.R[b, c]): d.rb(b, c)
                for dd in self.obs_dirs:
                    if (b, c, dd) in self.O and s.Value(self.O[b, c, dd]): d.obs(b, c, dd)
        for p in self.P: d.pistons.append(p)
        for c in self.cols:
            d.columns.append(c['spec'])
        return d

    def loads(self):
        return {k: self.sol.Value(v) for k, v in self.loadvars.items()}


def make_column(d_host_word, name, host, homes, dx=4):
    """column spec for the Router (lanes of alternative Pistons) and for spacetime.Design (spec)."""
    word = d_host_word
    run = [t for t in range(6) if word[t] and not word[(t - 1) % 6]]
    s0 = run[0]
    slots = [(s0 + k) % 6 for k in range(len(homes))]
    lanes = []
    for li, home in enumerate(homes):
        alts = []
        for s in slots:
            ds = (s - s0) % 6
            pf = sx(tuple(home), ds)
            if s < s0: pf = sx(pf, -dx)
            alts.append(Piston(f'{name}{li}@{s}', False, s, pf, host, note='col'))
        lanes.append(alts)
    spec = dict(name=name, host=host, homes=[tuple(h) for h in homes], s0=s0, slots=slots)
    return dict(host=host, lanes=lanes, homes=[tuple(h) for h in homes], s0=s0, spec=spec)
