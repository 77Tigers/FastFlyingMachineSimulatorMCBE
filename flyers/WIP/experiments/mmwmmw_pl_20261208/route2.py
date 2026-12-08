"""CP-SAT router v2: all-hopper rings with *chosen* piston lanes and sequential-push semantics.

Every body b (word = 6 bits, 1 = moves) is pushed in each of its moving slots by its own normal (+X) piston.  A
piston that pushes at slot f sits at body-local contact cell c - (1,0,0) in slot f; it is frozen in f and f+1 and
moves +1 in the other four slots, carried by glue of moving bodies (any face) or pushed from behind.

Rules (from SIMULATION.md; pushes of one tick run one at a time in random order and moved blocks are immovable
for the rest of the tick):
  occupancy; pusher front cell = victim glue; destinations: no item may enter a frozen piston / arm, a resting
  body, or a cell of another moving body (that body may not have moved yet); a moving piston may enter a moving
  body's cell only when no other moving body could grab it; a piston in its fire slot is movable until it fires,
  so no foreign moving glue may touch it; moving glue never touches foreign sources; glue of the same material
  never touches across bodies; power at slot start iff fire slot (RB adjacent, observer pulse after a move,
  sources in front ignored); observers never face glue at their pulse slots; bodies glue-connected, sources on
  own glue.
Loads: own items + moving pistons the body touches (upper bound; chains not counted).

Spec: dict(bodies={name: dict(word, mat, box, roles={role: (fire_slot, [candidate contact cells])},
                               rb=True, obs=True, forbid=[...])}, off=[groups])
"""
import sys, pathlib, collections, itertools
ROOT = pathlib.Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'tools'))
from spacetime import Design, Piston, DIRS, add, sx, nb
from ortools.sat.python import cp_model

LAT = (2, 3, 4, 5)
ALL6 = (0, 1, 2, 3, 4, 5)


def box_cells(box):
    (x0, x1), (y0, y1), (z0, z1) = box
    return [(x, y, z) for x in range(x0, x1 + 1) for y in range(y0, y1 + 1) for z in range(z0, z1 + 1)]


class Router2:
    def __init__(self, spec, L_max=60, obs_dirs=None):
        obs_dirs = obs_dirs or spec.get('obs_dirs', LAT)
        self.spec = spec
        self.B = spec['bodies']
        self.off = set(spec.get('off', []))
        self.obs_dirs = obs_dirs
        self.m = cp_model.CpModel()
        self.tags = {}
        self.D = {b: [sum(v['word'][:t]) for t in range(7)] for b, v in self.B.items()}
        self.build(L_max)

    def mv(self, b, t): return bool(self.B[b]['word'][t % 6])
    def abs_(self, b, c, t): return sx(c, self.D[b][t])

    def loc(self, b, a, t):
        c = sx(a, -self.D[b][t])
        return c if c in self.cells[b] else None

    # ------------------------------------------------------------------ model
    def build(self, L_max):
        m = self.m
        self.cells = {b: set(box_cells(v['box'])) - set(map(tuple, v.get('forbid', []))) for b, v in self.B.items()}
        G, R, O, IT, SRC = {}, {}, {}, {}, {}
        for b, v in self.B.items():
            for c in self.cells[b]:
                G[b, c] = m.NewBoolVar('')
                lits = [G[b, c]]
                frb = [tuple(x) for x in v.get('fixed_rb', [])]
                fob = {tuple(x): d for x, d in v.get('fixed_obs', [])}
                if 'fixed_rb' in v or 'fixed_obs' in v:
                    if c in frb:
                        R[b, c] = m.NewConstant(1); lits.append(R[b, c])
                    if c in fob:
                        O[b, c, fob[c]] = m.NewConstant(1); lits.append(O[b, c, fob[c]])
                else:
                    if v.get('rb', True):
                        R[b, c] = m.NewBoolVar(''); lits.append(R[b, c])
                    if v.get('obs', True):
                        for d in self.obs_dirs:
                            O[b, c, d] = m.NewBoolVar(''); lits.append(O[b, c, d])
                m.Add(sum(lits) <= 1)
                IT[b, c] = m.NewBoolVar(''); m.Add(IT[b, c] == sum(lits))
                sl = lits[1:]
                if sl:
                    SRC[b, c] = m.NewBoolVar(''); m.Add(SRC[b, c] == sum(sl))
        self.G, self.R, self.O, self.IT, self.SRC = G, R, O, IT, SRC
        for b, v in self.B.items():
            for c in v.get('req', []): m.Add(G[b, tuple(c)] == 1)
        # piston alternatives
        self.alts = []   # dict(p=Piston, U=var, body, role)
        for b, v in self.B.items():
            for role, spec_r in v['roles'].items():
                f, cands = spec_r[0], spec_r[1]
                kinds = spec_r[2] if len(spec_r) > 2 else ('push',)
                us = []
                for kind in kinds:
                    pc = v.get('pull_cands', {}).get(role, cands) if kind == 'pull' else cands
                    for c in pc:
                        c = tuple(c)
                        if c not in self.cells[b]: continue
                        if kind == 'push':
                            pf = (c[0] - 1 + self.D[b][f % 6], c[1], c[2])
                            p = Piston(f'{role}{b}', False, f % 6, pf, b)
                        else:   # sticky facing -x: extends at f-1 into c+1, pulls c at f
                            pf = (c[0] + 2 + self.D[b][(f - 1) % 6 + 1], c[1], c[2])   # frame of the extension slot
                            p = Piston(f'{role}{b}', True, (f - 1) % 6, pf, b)
                        u = m.NewBoolVar('')
                        m.AddImplication(u, G[b, c])          # pushed / pulled cell = victim glue
                        self.alts.append(dict(p=p, U=u, body=b, role=role, c=c, kind=kind))
                        us.append(u)
                assert us, (b, role)
                m.AddExactlyOne(us)
        for p in self.spec.get('fixed_pistons', []):
            b = p.victim
            if p.sticky:
                t = (p.f + 1) % 6; c = (p.P[t][0] - 2 - self.D[b][t], p.P[t][1], p.P[t][2])
            else:
                t = p.f; c = (p.P[t][0] + 1 - self.D[b][t], p.P[t][1], p.P[t][2])
            u = m.NewConstant(1)
            if c in self.cells[b]: m.Add(G[b, c] == 1)
            self.alts.append(dict(p=p, U=u, body=b, role=p.name, c=c, kind='pull' if p.sticky else 'push'))
        A = self.alts
        if self.spec.get('share'):     # pusher and sticky of a run share one contact cell (one lane)
            idx = {(a['body'], a['role'], a['c']): a for a in self.alts}
            for a in self.alts:
                for r1, r2 in (('Pa', 'Pb'), ('Qa', 'Qb')):
                    if a['role'] != r1: continue
                    a2 = idx.get((a['body'], r2, a['c']))
                    if a2 is None: m.Add(a['U'] == 0)
                    else: m.Add(a['U'] == a2['U'])
        self.symmetry()
        if self.spec.get('plan'): self.plan()
        if self.spec.get('plan2'): self.plan2()
        for t in range(6):
            self.slot(t)
        if 'power' not in self.off: self.power()
        conn = set(self.spec.get('connect_only', self.B)) if 'connect' not in self.off else set()
        for b in conn: self.connect(b)
        if True:
            for b in [b for b in self.B if b not in conn]:
                for c in self.cells[b]:
                    if (b, c) in self.SRC:
                        m.AddBoolOr([self.SRC[b, c].Not()] + [self.G[b, q] for q in nb(c) if q in self.cells[b]])
                r = self.B[b].get('root')
                if r is not None: m.Add(self.G[b, tuple(r)] == 1)
        for b, S, NR, rootlits in self.spec.get('rcuts', []):
            # some glue of S  =>  some glue on the boundary of the root component (or root elsewhere)
            aux = m.NewBoolVar('')
            m.AddBoolOr([self.G[b, c] for c in NR] + [l for l in self._rootlits(b, rootlits)]).OnlyEnforceIf(aux)
            for c in S: m.AddImplication(self.G[b, c], aux)
        for b, S, N in self.spec.get('cuts', []):
            Ss = set(map(tuple, S))
            extra = [a['U'] for a in self.alts if a['body'] == b and a['role'] == 'Pa' and a['c'] in Ss]                 if self.B[b].get('root') is None else []
            m.AddBoolOr([self.G[b, c].Not() for c in S] + [self.G[b, c] for c in N] + extra)
        self.loads(L_max)

    def _rootlits(self, b, cells_not_in_R):
        if self.B[b].get('root') is not None: return []
        Ss = set(map(tuple, cells_not_in_R))
        return [a['U'] for a in self.alts if a['body'] == b and a['role'] == 'Pa' and a['c'] not in Ss]

    def symmetry(self):
        """spec['sym'] = [(body_from, body_to, (Sy, Sz))]: body_to = body_from rotated 180 deg about x
        ((x, y, z) -> (x, Sy - y, Sz - z)), same word."""
        m = self.m
        flip = {0: 0, 1: 1, 2: 3, 3: 2, 4: 5, 5: 4}
        for b1, b2, (Sy, Sz) in self.spec.get('sym', []):
            T = lambda c: (c[0], Sy - c[1], Sz - c[2])
            for c in self.cells[b1]:
                c2 = T(c)
                assert c2 in self.cells[b2], (b1, b2, c)
                m.Add(self.G[b1, c] == self.G[b2, c2])
                if (b1, c) in self.R: m.Add(self.R[b1, c] == self.R[b2, c2])
                for d in self.obs_dirs:
                    if (b1, c, d) in self.O: m.Add(self.O[b1, c, d] == self.O[b2, c2, flip[d]])
            idx = {(a['body'], a['role'], a['c']): a for a in self.alts}
            for a in self.alts:
                if a['body'] != b1: continue
                a2 = idx.get((b2, a['role'], T(a['c'])))
                if a2 is None: m.Add(a['U'] == 0)
                else: m.Add(a['U'] == a2['U'])

    def plan(self):
        """carrier plan (NOTES.md): Pa/Qa diagonal pair, shared neighbours = C glue at C-local x-2 and E glue at
        E-local x-3; Pb/Qb diagonal pair, shared neighbours = E glue at -2 and own glue at -2.
        spec['plan'] = {body: (C body, E body)}"""
        m = self.m
        byrole = collections.defaultdict(list)
        for a in self.alts: byrole[a['body'], a['role']].append(a)
        for b, (Cb, Eb) in self.spec['plan'].items():
            for r1, r2, g1, g2 in (('Pa', 'Qa', (Cb, -2), (Eb, -3)), ('Pb', 'Qb', (Eb, -2), (b, -2))):
                for a1 in byrole[b, r1]:
                    ok = []
                    for a2 in byrole[b, r2]:
                        (x1, y1, z1), (x2, y2, z2) = a1['c'], a2['c']
                        if abs(y1 - y2) != 1 or abs(z1 - z2) != 1:
                            m.AddBoolOr([a1['U'].Not(), a2['U'].Not()]); continue
                        n1, n2 = (y2, z1), (y1, z2)
                        both = m.NewBoolVar('')
                        m.AddBoolAnd([a1['U'], a2['U']]).OnlyEnforceIf(both)
                        m.AddBoolOr([a1['U'].Not(), a2['U'].Not(), both])
                        o = m.NewBoolVar('')
                        for (na, nb_), lit in (((n1, n2), o), ((n2, n1), o.Not())):
                            for (bb, xx), nn in ((g1, na), (g2, nb_)):
                                c = (xx, nn[0], nn[1])
                                if c in self.cells[bb]:
                                    m.AddBoolOr([both.Not(), lit.Not(), self.G[bb, c]]).OnlyEnforceIf(self.tag('plan', 0, a1))
                                else:
                                    m.AddBoolOr([both.Not(), lit.Not()]).OnlyEnforceIf(self.tag('plan', 0, a1))

    def plan2(self):
        """carrier plan v2 (NOTES.md): every lane has C glue at C-local x-2 and E glue at E-local x-3 on some lateral
        face.  spec['plan2'] = {body: (C body, E body)}"""
        m = self.m
        for a in self.alts:
            if a['kind'] != 'push': continue
            Cb, Eb = self.spec['plan2'][a['body']]
            x, y, z = a['c']
            lat = [(y + 1, z), (y - 1, z), (y, z + 1), (y, z - 1)]
            for bb, xx in ((Cb, -2), (Eb, -3)):
                lits = [self.G[bb, (x + xx, yy, zz)] for yy, zz in lat if (x + xx, yy, zz) in self.cells[bb]]
                if bb == Eb and (x - 4, y, z) in self.cells[bb]: lits.append(self.IT[bb, (x - 4, y, z)])
                m.AddBoolOr([a['U'].Not()] + lits).OnlyEnforceIf(self.tag('plan', 0, a))

    def tag(self, g, t, a):
        k = (g, t, a['p'].name)
        if k not in self.tags: self.tags[k] = self.m.NewBoolVar(str(k))
        return self.tags[k]

    def grab(self, b, pos, t):
        out = []
        for q in nb(pos):
            c = self.loc(b, q, t)
            if c is not None: out.append(self.G[b, c])
        c = self.loc(b, sx(pos, -1), t)
        if c is not None: out.append(self.IT[b, c])
        return out

    def slot(self, t):
        m, G, IT, SRC = self.m, self.G, self.IT, self.SRC
        A = self.alts
        movers = [b for b in self.B if self.mv(b, t)]
        # fixed-ish piston items this slot: base (always), arm (slot after fire)
        pis = collections.defaultdict(list)    # abs -> [(kind, alt)]
        for a in A:
            p = a['p']
            pis[p.P[t]].append(('P', a))
            if (t - 1) % 6 == p.f: pis[sx(p.P[t], p.face)].append(('A', a))
            if p.sticky and t == p.f: pis[sx(p.P[t], -1)].append(('H', a))   # head about to extend
        # piston-piston occupancy
        for pos, lst in pis.items():
            us = list({id(a): a['U'] for _, a in lst}.values())
            if len(us) > 1: m.AddAtMostOne(us)
        # body cells per abs
        occ = collections.defaultdict(list)
        for b in self.B:
            for c in self.cells[b]:
                occ[self.abs_(b, c, t)].append((b, c))
        for pos, lst in occ.items():
            if len(lst) > 1: m.AddAtMostOne([IT[x] for x in lst])
            for _, a in pis.get(pos, []):
                for x in lst: m.AddBoolOr([a['U'].Not(), IT[x].Not()])
        frozen_at = {}
        for pos, lst in pis.items():
            for kind, a in lst:
                if kind in ('A', 'H') or a['p'].frozen(t): frozen_at.setdefault(pos, []).append((kind, a))
        # destinations of moving body items
        if 'dest' not in self.off:
            for b in movers:
                for c in self.cells[b]:
                    d = sx(self.abs_(b, c, t), 1)
                    for kind, a in frozen_at.get(d, []):
                        if kind == 'A' and a['p'].sticky and a['body'] == b: continue   # the pull itself
                        m.AddBoolOr([IT[b, c].Not(), a['U'].Not()])
                    for b2, c2 in occ.get(d, []):
                        if b2 != b: m.AddBoolOr([IT[b, c].Not(), IT[b2, c2].Not()])
        # moving pistons: carriers and destinations
        for a in A:
            p = a['p']
            if p.frozen(t): continue
            pos = p.P[t]; d = sx(pos, 1)
            lits = []
            for b in movers: lits += self.grab(b, pos, t)
            for kind, a2 in pis.get(sx(pos, -1), []):
                if kind == 'P' and not a2['p'].frozen(t) and a2 is not a: lits.append(a2['U'])
            if 'carry' not in self.off:
                m.AddBoolOr([a['U'].Not()] + lits).OnlyEnforceIf(self.tag('carry', t, a))
            if 'dest' in self.off: continue
            for kind2, a2 in frozen_at.get(d, []):
                m.AddBoolOr([a['U'].Not(), a2['U'].Not()])
            for b2, c2 in occ.get(d, []):
                if not self.mv(b2, t):
                    m.AddBoolOr([a['U'].Not(), IT[b2, c2].Not()])
                elif 'seq' not in self.off:
                    for b in movers:
                        if b == b2: continue
                        for l in self.grab(b, pos, t):
                            m.AddBoolOr([a['U'].Not(), IT[b2, c2].Not(), l.Not()]).OnlyEnforceIf(self.tag('seq', t, a))
        # unfired pistons: no foreign moving glue on any face
        if 'unfired' not in self.off:
            for a in A:
                p = a['p']
                if p.f != t: continue
                for q in nb(p.P[t]):
                    for b in movers:
                        if b == a['body'] and not p.sticky: continue
                        c = self.loc(b, q, t)
                        if c is not None: m.AddBoolOr([a['U'].Not(), G[b, c].Not()]).OnlyEnforceIf(self.tag('unfired', t, a))
        # glue contacts between bodies
        if 'drag' not in self.off:
            for pos, lst in occ.items():
                for q in nb(pos):
                    for b2, c2 in occ.get(q, []):
                        for b, c in lst:
                            if b == b2: continue
                            if self.B[b]['mat'] == self.B[b2]['mat'] and (b, c) < (b2, c2):
                                m.AddBoolOr([G[b, c].Not(), G[b2, c2].Not()])
                            if (b2, c2) in SRC and (self.mv(b, t) or 'srcstatic' not in self.off):
                                m.AddBoolOr([G[b, c].Not(), SRC[b2, c2].Not()])

    def power(self):
        m, R, O, G = self.m, self.R, self.O, self.G
        # hard power: own observer facing own glue (spec['hard'] = True)
        HP = {}
        if self.spec.get('hard'):
            for b in self.B:
                for c in self.cells[b]:
                    facing = [O[b, add(c, tuple(-x for x in DIRS[d])), d] for d in self.obs_dirs
                              if (b, add(c, tuple(-x for x in DIRS[d])), d) in O]
                    if not facing: continue
                    hp = m.NewBoolVar('')
                    f = m.NewBoolVar(''); m.AddMaxEquality(f, facing)
                    m.AddBoolAnd([G[b, c], f]).OnlyEnforceIf(hp)
                    m.AddBoolOr([G[b, c].Not(), f.Not(), hp])
                    HP[b, c] = hp
        self.HP = HP
        for a in self.alts:
            p = a['p']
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
                    for q in nb(pos):
                        if q == front: continue
                        c = self.loc(b, q, t)
                        if c is not None and (b, c) in HP: lits.append(HP[b, c])
                if t == p.f:
                    m.AddBoolOr([a['U'].Not()] + lits)
                else:
                    for l in lits: m.AddBoolOr([a['U'].Not(), l.Not()])
        for (b, c, d), o in O.items():
            for t in range(6):
                if not self.mv(b, t - 1): continue
                tgt = add(self.abs_(b, c, t), DIRS[d])
                for b2 in self.B:
                    if b2 == b and self.spec.get('hard'): continue
                    c2 = self.loc(b2, tgt, t)
                    if c2 is not None: m.AddBoolOr([o.Not(), G[b2, c2].Not()])

    def connect(self, b):
        if self.spec.get('connect_mode') == 'dist' and self.B[b].get('root') is not None: return self.connect_dist(b)
        m, G = self.m, self.G
        cells = sorted(self.cells[b]); idx = set(cells); n = len(cells)
        fixed_root = self.B[b].get('root')
        if fixed_root is not None:
            root = {c: (1 if c == tuple(fixed_root) else 0) for c in cells}
            m.Add(G[b, tuple(fixed_root)] == 1)
        else:
            root = {c: m.NewBoolVar('') for c in cells}
            m.AddExactlyOne(root.values())
        if fixed_root is None:
            for c in cells: m.AddImplication(root[c], G[b, c])
        flow = {}
        for c in cells:
            for q in nb(c):
                if q in idx:
                    flow[c, q] = m.NewIntVar(0, n, '')
                    m.Add(flow[c, q] == 0).OnlyEnforceIf(G[b, c].Not())
                    m.Add(flow[c, q] == 0).OnlyEnforceIf(G[b, q].Not())
        for c in cells:
            inf = sum(flow[q, c] for q in nb(c) if q in idx)
            outf = sum(flow[c, q] for q in nb(c) if q in idx)
            # non-root glue consumes one unit; root supplies
            if fixed_root is not None:
                if root[c]: m.Add(inf == 0)
                else: m.Add(inf - outf == 1).OnlyEnforceIf(G[b, c])
            else:
                m.Add(inf - outf == 1).OnlyEnforceIf([G[b, c], root[c].Not()])
                m.Add(inf == 0).OnlyEnforceIf(root[c])
            if (b, c) in self.SRC:
                m.AddBoolOr([self.SRC[b, c].Not()] + [G[b, q] for q in nb(c) if q in idx])

    def connect_dist(self, b, K=None):
        """connectivity by distance labels: every non-root glue cell has a glue neighbour one step closer to root."""
        m, G = self.m, self.G
        cells = sorted(self.cells[b]); idx = set(cells)
        K = K or self.spec.get('dist_K', 24)
        root = tuple(self.B[b]['root'])
        m.Add(G[b, root] == 1)
        dist = {c: m.NewIntVar(0, K, '') for c in cells}
        m.Add(dist[root] == 0)
        for c in cells:
            if c == root: continue
            m.Add(dist[c] >= 1)
            es = []
            for q in nb(c):
                if q not in idx: continue
                e = m.NewBoolVar(''); es.append(e)
                m.AddImplication(e, G[b, q])
                m.Add(dist[q] + 1 <= dist[c]).OnlyEnforceIf(e)
            m.AddBoolOr([G[b, c].Not()] + es)
        for c in cells:
            if (b, c) in self.SRC:
                m.AddBoolOr([self.SRC[b, c].Not()] + [G[b, q] for q in nb(c) if q in idx])

    def loads(self, L_max):
        m = self.m
        self.L = m.NewIntVar(0, L_max, 'L')
        self.loadvars = {}
        for b in self.B:
            ncell = sum(self.IT[b, c] for c in self.cells[b])
            for t in range(6):
                if not self.mv(b, t): continue
                riders = []
                for a in self.alts:
                    p = a['p']
                    if p.frozen(t): continue
                    near = self.grab(b, p.P[t], t)
                    if not near: continue
                    r = m.NewBoolVar('')
                    for l in near: m.AddBoolOr([l.Not(), a['U'].Not(), r])
                    riders.append(r)
                lv = m.NewIntVar(0, L_max, '')
                m.Add(lv == ncell + sum(riders))
                m.Add(lv <= self.L)
                self.loadvars[b, t] = lv
        self.ncells = sum(self.IT.values())

    # ------------------------------------------------------------------ solve / export
    def solve(self, time=60, workers=14, L_fix=None, log=False, hint=None):
        m = self.m
        if hint:
            for (b, c), v in hint.items():
                if (b, c) in self.G: m.AddHint(self.G[b, c], v)
        if L_fix is not None: m.Add(self.L <= L_fix)
        if not getattr(self, 'feasibility', False): m.Minimize(self.L * 1000 + self.ncells)
        s = cp_model.CpSolver()
        s.parameters.max_time_in_seconds = time
        s.parameters.num_workers = workers
        s.parameters.log_search_progress = log
        if self.tags and not getattr(self, 'free_tags', False):
            for v in self.tags.values(): m.Add(v == 1)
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
        for a in self.alts:
            if s.Value(a['U']): d.pistons.append(a['p'])
        return d


def word(r): return tuple(0 if t % 3 == r % 3 else 1 for t in range(6))


def hopper_roles(r, cands):
    """mmwmmw body resting at r, r+3: Pa fires r+1, Pb r+2, Qa r+4, Qb r+5; cands: role -> contact cells."""
    fire = dict(Pa=r + 1, Pb=r + 2, Qa=r + 4, Qb=r + 5)
    return {k: (fire[k] % 6, cands[k] if isinstance(cands, dict) else cands) for k in fire}
