"""Space-time design checker for flyers whose pistons all face +X / -X (6-slot cycles, +4 per cycle by default; any
number of slots with Design(slots=S, cycle_dx=moves)).

A design lists bodies (glue / redstone / observer cells, a move word per slot) and pistons.  Every piston fires once per
cycle: it is frozen in its fire slot f and in f+1 and moves +1 in every other slot (so its whole trajectory follows
from its position at the start of slot f).  Sticky pistons face -X: they extend at f and pull at f+1.  Normal pistons
face +X and push at f.  A *column* is a set of normal pistons on one host body whose fire order is random (all at
home and powered when the host's moving run starts); `check` tries every order.

Checks (state = start of a slot, after the previous slot's movement settled):
  occupancy, destinations (empty or vacated by a mover, never an arm / extending head / static block),
  carriers (every moving piston touches glue of a moving body or is pushed), drags (moving glue must not touch a
  foreign RB/observer, resting or moving - pushes run one at a time, a foreign piston in its fire slot (state 0 until it fires; random order) or glue of
  the same material), sequential pushes (an item must not move into a cell of another moving group: pushes run one
  at a time and moved blocks are immovable for the rest of the tick), victims (cell in front of a firing pusher / two ahead of a pulling sticky belongs to the
  victim, which moves), power (powered at a slot start iff it is the piston's fire slot).
Loads: victim cells + own sources + touching moving pistons (+ foreign sources it touches), upper bound.

Usage: build a Design in Python (see flyers/WIP/experiments/mmwmmw_pl_20261208/ for examples), then
    errs = d.check(); d.report(); d.to_flyer(slot).save(path)
"""
import itertools, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from fastflyer import Flyer, Block, Kind

DIRS = ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))


def add(a, b): return (a[0] + b[0], a[1] + b[1], a[2] + b[2])
def sx(a, d): return (a[0] + d, a[1], a[2])
def nb(p): return [add(p, d) for d in DIRS]


class Body:
    def __init__(self, name, word, mat):
        self.name, self.word, self.mat = name, tuple(word), mat
        self.cells = {}            # pos at slot 0 -> ('G',) | ('R',) | ('O', dir)
        self.D = [sum(self.word[:t]) for t in range(len(self.word) + 1)]

    def pos(self, p, t): return sx(p, self.D[t])


class Piston:
    def __init__(self, name, sticky, f, pos_f, victim, note='', S=6):
        self.S = S
        self.name, self.sticky, self.f, self.pf, self.victim, self.note = name, sticky, f % S, pos_f, victim, note
        self.face = -1 if sticky else 1
        g = {self.f: 0}
        for t in range(self.f + 1, S + 1):
            g[t] = g[t - 1] + self.mv(t - 1)
        for t in range(self.f - 1, -1, -1):
            g[t] = g[t + 1] - self.mv(t)
        self.P = [sx(pos_f, g[t]) for t in range(S + 1)]

    def frozen(self, t): return t % self.S in (self.f, (self.f + 1) % self.S)
    def mv(self, t): return 0 if self.frozen(t) else 1


class Design:
    def __init__(self, cycle_dx=4, slots=6):
        self.bodies, self.pistons, self.columns = {}, [], []
        self.dx, self.S = cycle_dx, slots

    # ------------------------------------------------------------ building
    def body(self, name, word, mat):
        b = Body(name, word, mat); self.bodies[name] = b; return b

    def glue(self, b, *cells):
        for c in cells: self.bodies[b].cells[tuple(c)] = ('G',)

    def rb(self, b, c): self.bodies[b].cells[tuple(c)] = ('R',)
    def obs(self, b, c, d): self.bodies[b].cells[tuple(c)] = ('O', d)

    def piston(self, name, sticky, f, pos_f, victim, note=''):
        """pos_f: absolute position at the start of slot f (slot-0 frame of the same cycle)."""
        p = Piston(name, sticky, f, tuple(pos_f), victim, note, self.S); self.pistons.append(p); return p

    def column(self, name, host, homes):
        """normal pistons on `host`, homes = positions at the start of the host's first move slot (all at home)."""
        h = self.bodies[host]
        S = self.S
        run = [t for t in range(S) if h.word[t] and not h.word[(t - 1) % S]]
        assert len(run) == 1, 'column host needs one moving run'
        s0 = run[0]
        slots = [(s0 + k) % S for k in range(len(homes))]
        assert all(h.word[s] for s in slots)
        self.columns.append(dict(name=name, host=host, homes=[tuple(x) for x in homes], s0=s0, slots=slots))

    def instantiate(self, perms=None):
        """pistons for one fire order per column (perms[i] = tuple: member k fires at slots[perm[k]])."""
        out = list(self.pistons)
        for i, c in enumerate(self.columns):
            perm = perms[i] if perms else tuple(range(len(c['homes'])))
            h = self.bodies[c['host']]
            for k, home in enumerate(c['homes']):
                s = c['slots'][perm[k]]
                # home given at slot s0 start; at slot s the host has moved (s - s0) mod 6 times since then
                ds = (s - c['s0']) % self.S
                pf = sx(home, ds)
                # express in the slot-0 frame of the cycle containing s: if s < s0 the frame is one cycle later
                if s < c['s0']:
                    pf = sx(pf, -self.dx)
                out.append(Piston(f"{c['name']}{k}", False, s, pf, c['host'], note='col', S=self.S))
        return out

    # ------------------------------------------------------------ state
    def state(self, pistons, t):
        occ, items = {}, []
        for b in self.bodies.values():
            for p0, kind in b.cells.items():
                items.append((b.pos(p0, t), ('B', b.name, kind)))
        for p in pistons:
            items.append((p.P[t], ('P', p.name, p)))
            if (t - 1) % self.S == p.f:
                items.append((sx(p.P[t], p.face), ('A', p.name, p)))
        errs = []
        for pos, it in items:
            if pos in occ:
                errs.append(('occupied', t, pos, occ[pos][1], it[1]))
            occ[pos] = it
        return occ, errs

    def moves(self, it, t):
        if it[0] == 'B': return bool(self.bodies[it[1]].word[t])
        if it[0] == 'P': return not it[2].frozen(t)
        return False

    def check(self, pistons=None, quiet=False):
        P = pistons if pistons is not None else self.instantiate()
        errs = []
        byname = {p.name: p for p in P}
        for t in range(self.S):
            occ, e = self.state(P, t); errs += e
            mov = {pos: it for pos, it in occ.items() if self.moves(it, t)}
            ext_heads = {}
            push_front = {}
            for p in P:
                if p.f == t:
                    front = sx(p.P[t], p.face)
                    if p.sticky:
                        ext_heads[front] = p
                        if front in occ: errs.append(('head_blocked', t, p.name, front, occ[front][1]))
                    else:
                        push_front[front] = p
                        it = occ.get(front)
                        if not it or it[0] != 'B' or it[1] != p.victim:
                            errs.append(('push_victim', t, p.name, front, it[1] if it else None))
                        elif not self.bodies[p.victim].word[t]:
                            errs.append(('victim_rests', t, p.name))
                if p.sticky and (t - 1) % self.S == p.f:
                    cell = sx(p.P[t], -2)
                    it = occ.get(cell)
                    if not it or it[0] != 'B' or it[1] != p.victim or it[2][0] != 'G':
                        errs.append(('pull_victim', t, p.name, cell, it[1] if it else None))
                    elif not self.bodies[p.victim].word[t]:
                        errs.append(('victim_rests', t, p.name))
            pull_ok = {sx(p.P[t], -1): sx(p.P[t], -2) for p in P if p.sticky and (t - 1) % self.S == p.f}
            for pos, it in mov.items():
                d = sx(pos, 1)
                o = occ.get(d)
                if d in ext_heads: errs.append(('into_extending_head', t, it[1], d))
                if d in push_front and push_front[d] is not None and it[1] != push_front[d].victim and not (it[0] == 'P' and it[1] == push_front[d].name):
                    pass
                if o is None: continue
                if o[0] == 'A':
                    if not (o[2].sticky and pull_ok.get(d) == pos):
                        errs.append(('into_arm', t, it[1], d, o[1]))
                    continue
                if d not in mov:
                    errs.append(('into_static', t, it[1], d, o[1]))
                elif o[0] == 'B' and o[1] != it[1]:
                    # pushes are sequential: entering another group's cell pushes that group when it has not moved yet
                    if it[0] == 'B' or self._grabbers(occ, mov, pos, t) - {o[1]}:
                        errs.append(('into_other_group', t, it[1], d, o[1]))
            # carriers and drags
            for pos, it in occ.items():
                if it[0] == 'P' and self.moves(it, t):
                    ok = False
                    for q in nb(pos):
                        o = mov.get(q)
                        if o and o[0] == 'B' and o[2][0] == 'G': ok = True
                    if sx(pos, -1) in mov: ok = True
                    if not ok: errs.append(('no_carrier', t, it[1], pos))
            for pos, it in mov.items():
                if it[0] != 'B' or it[2][0] != 'G': continue
                mat = self.bodies[it[1]].mat
                for q in nb(pos):
                    o = occ.get(q)
                    if not o or o[1] == it[1]: continue
                    if o[0] == 'B':
                        if o[2][0] == 'G':
                            if self.bodies[o[1]].mat == mat:
                                errs.append(('glue_contact', t, it[1], o[1], q))
                        elif not self.moves(o, t):
                            errs.append(('drags_static_source', t, it[1], o[1], q))
                        else:
                            # both move this slot, but pushes run one at a time: whichever group goes first takes
                            # the source along (glue sticks to RBs / observers) and drags it into its owner's cells
                            errs.append(('drags_moving_source', t, it[1], o[1], q))
                    elif o[0] == 'P' and o[2].f == t and (o[2].victim != it[1] or o[2].sticky):
                        # state 0 until it fires; pushes run in random order
                        errs.append(('touches_unfired_piston', t, it[1], o[1]))
            # same-material contact also when both rest
            for pos, it in occ.items():
                if it[0] == 'B' and it[2][0] == 'G' and not self.moves(it, t):
                    for q in nb(pos):
                        o = occ.get(q)
                        if o and o[0] == 'B' and o[1] != it[1] and o[2][0] == 'G' and self.bodies[o[1]].mat == self.bodies[it[1]].mat and not self.moves(o, t):
                            errs.append(('glue_contact', t, it[1], o[1], q))
            # power
            pw = self.powered(P, t, occ)
            for p in P:
                want = p.f == t
                if p.note == 'col' and p.name in pw and not want and self._col_home(p, t):
                    continue
                if (p.name in pw) != want:
                    errs.append(('power', t, p.name, 'on' if p.name in pw else 'off', pw.get(p.name)))
        # dedupe
        seen, out = set(), []
        for e in errs:
            k = repr(e)
            if k not in seen: seen.add(k); out.append(e)
        return out

    def _grabbers(self, occ, mov, pos, t):
        """moving bodies whose push would take the item at pos (glue on any face, any item behind)."""
        g = set()
        for q in nb(pos):
            o = mov.get(q)
            if o and o[0] == 'B' and o[2][0] == 'G': g.add(o[1])
        o = mov.get(sx(pos, -1))
        if o and o[0] == 'B': g.add(o[1])
        return g

    def _col_home(self, p, t):
        for c in self.columns:
            if c['host'] != p.victim: continue
            h = self.bodies[c['host']]
            if not h.word[t]: continue
            for home in c['homes']:
                if p.P[t] == sx(home, h.D[t] - h.D[c['s0']]): return True
        return False

    def powered(self, P, t, occ):
        hard = {}
        out = {}
        for b in self.bodies.values():
            if not b.word[(t - 1) % self.S]: continue
            for p0, kind in b.cells.items():
                if kind[0] == 'O':
                    o = b.pos(p0, t)
                    tgt = add(o, DIRS[kind[1]])
                    it = occ.get(tgt)
                    if it and it[0] == 'P':
                        if sx(it[2].P[t], it[2].face) != o: out[it[1]] = f'obs:{b.name}'
                    elif it and it[0] == 'B' and it[2][0] == 'G':
                        hard[tgt] = b.name
        for p in P:
            pos = p.P[t]; front = sx(pos, p.face)
            for q in nb(pos):
                if q == front: continue
                it = occ.get(q)
                if it and it[0] == 'B' and it[2][0] == 'R': out[p.name] = f'rb:{it[1]}'
                if q in hard: out[p.name] = f'hard:{hard[q]}'
        return out

    def check_all(self, limit=None):
        """every column order combination (or a sample of `limit`)."""
        orders = [list(itertools.permutations(range(len(c['homes'])))) for c in self.columns]
        combos = list(itertools.product(*orders)) if orders else [()]
        if limit and len(combos) > limit:
            import random
            random.seed(1); combos = random.sample(combos, limit)
        res = {}
        for cb in combos:
            for e in self.check(self.instantiate(list(cb))):
                res.setdefault(repr(e), (e, cb))
        return [v for v in res.values()]

    # ------------------------------------------------------------ loads
    def loads(self, pistons=None):
        P = pistons if pistons is not None else self.instantiate()
        out = {}
        for t in range(self.S):
            occ, _ = self.state(P, t)
            for b in self.bodies.values():
                if not b.word[t]: continue
                own = len(b.cells)
                riders, foreign = set(), set()
                for p0, kind in b.cells.items():
                    if kind[0] != 'G': continue
                    pos = b.pos(p0, t)
                    for q in nb(pos):
                        o = occ.get(q)
                        if not o or o[1] == b.name: continue
                        if o[0] == 'P' and self.moves(o, t): riders.add(o[1])
                        if o[0] == 'B' and o[2][0] != 'G': foreign.add((o[1], q))
                # pistons pushed by the body's cells or by riders (chains)
                cells = {b.pos(p0, t) for p0 in b.cells} | {p.P[t] for p in P if p.name in riders}
                changed = True
                while changed:
                    changed = False
                    for p in P:
                        if p.name not in riders and self.moves(occ.get(p.P[t], ('', '', None)), t) and sx(p.P[t], -1) in cells:
                            riders.add(p.name); cells.add(p.P[t]); changed = True
                out[(b.name, t)] = (own, len(riders), len(foreign), sorted(riders))
        return out

    def report(self, pistons=None, file=sys.stdout):
        L = self.loads(pistons)
        mx = 0
        for b in self.bodies.values():
            row = []
            for t in range(self.S):
                if (b.name, t) in L:
                    own, r, f, names = L[(b.name, t)]
                    tot = own + r + f; mx = max(mx, tot)
                    row.append(f'{t}:{tot}({own}+{r}{"+" + str(f) if f else ""})')
            print(f'{b.name:4s} {b.mat} {"".join("m" if x else "w" for x in b.word)} cells {len(b.cells):2d} | ' + ' '.join(row), file=file)
        print('max load', mx, file=file)
        return mx

    # ------------------------------------------------------------ export
    def to_flyer(self, t0=0, perms=None, limit=1000, rng=0):
        P = self.instantiate(perms)
        f = Flyer(rng_state=rng, push_limit=limit)
        for b in self.bodies.values():
            for p0, kind in b.cells.items():
                pos = b.pos(p0, t0)
                if kind[0] == 'G': f.set(pos, Block(Kind.SLIME if b.mat == 'S' else Kind.HONEY))
                elif kind[0] == 'R': f.set(pos, Block(Kind.REDSTONE_BLOCK))
                else: f.set(pos, Block.observer(kind[1], powered=bool(b.word[(t0 - 1) % self.S])))
        for p in P:
            ext = (t0 - 1) % self.S == p.f
            d = 1 if p.face == -1 else 0
            f.set(p.P[t0], Block.piston(d, sticky=p.sticky, state=2 if ext else 0))
            if ext: f.set(sx(p.P[t0], p.face), Block(Kind.PISTON_ARM))
        return f
