"""Tick-level space-time design checker (tools/spacetime.py per tick, any period, odd ones included).

Same idea and API as tools/spacetime.py (bodies of glue / redstone / observer cells, pistons facing +X / -X, check,
loads, report, to_flyer; tools/spacetime_route.py routes it), but time is the simulator tick (1 rt) and the period T
may be anything (13 for 40/13 bps).  States are "start of tick t, before any action".

Bodies: a tick word (True = a +1 move starts at that tick, never two adjacent starts).  A body that starts at t is at
its destination from t on and its blocks are *moving* during t + 1 until its mover's finish action (random order):
they supply no power at the power stage of t + 1, but may already be dragged by another mover in t + 1.
Pistons: fire (extend) at tick f.  Pusher (+X): pushes its victim at f.  Sticky (-X): extends at f, retracts and pulls
its victim at f + 2.  Arm present at the start of f + 1 and f + 2; frozen (immovable) f .. f + 3 (state 1, 2, 3; at
f and f + 3 random order makes touching unsafe).  Outside that the piston is a hopper: it moves +1 at the ticks in
`moves` (any dx starts in its free window, 2 ticks apart), each time carried by moving glue or pushed from behind.
Power (power stage at the tick start): a redstone block powers if its body did not start a move at t - 1; an
observer pulses at t if its body started at t - 2; a piston that started a move at t - 1 is skipped.  Required:
powered at f, unpowered at f + 2, unpowered whenever it is idle (state 0, not moving).

Usage: d = Design(T=13, cycle_dx=4); d.body(name, word, mat); d.piston(name, sticky, f, pos_f, victim, moves);
    errs = d.check(); d.report(); d.to_flyer(t).save(path)   (to_flyer writes moving blocks and piston states, so
    any tick of the orbit can be a start file)
"""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from fastflyer import Flyer, Block, Kind

DIRS = ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))
def add(a, b): return (a[0] + b[0], a[1] + b[1], a[2] + b[2])
def sx(a, d): return (a[0] + d, a[1], a[2])
def nb(p): return [add(p, d) for d in DIRS]


class Body:
    def __init__(self, name, word, mat):
        self.name, self.word, self.mat = name, tuple(bool(x) for x in word), mat
        self.T = len(self.word)
        assert not any(self.word[t] and self.word[(t + 1) % self.T] for t in range(self.T)), f'{name}: adjacent starts'
        self.cells = {}            # pos at tick 0 -> ('G',) | ('R',) | ('O', dir)
        self.D = [sum(self.word[:t]) for t in range(self.T + 1)]
    def st(self, t): return self.word[t % self.T]
    def pos(self, p, t): return sx(p, self.D[t])


class Piston:
    def __init__(self, name, sticky, f, pos_f, victim, moves, T, note=''):
        self.name, self.sticky, self.victim, self.note, self.T = name, sticky, victim, note, T
        self.f = f % T; self.pf = tuple(pos_f); self.face = -1 if sticky else 1
        self.mvs = {m % T for m in moves}
        for m in self.mvs:
            assert (m - self.f) % T >= 4, f'{name}: move at {m} inside its frozen window from {self.f}'
            assert (m + 1) % T not in self.mvs, f'{name}: adjacent moves'
        g = {self.f: 0}
        for t in range(self.f + 1, T + 1): g[t] = g[t - 1] + self.mv(t - 1)
        for t in range(self.f - 1, -1, -1): g[t] = g[t + 1] - self.mv(t)
        self.P = [sx(self.pf, g[t]) for t in range(T + 1)]
    def k(self, t): return (t - self.f) % self.T
    def frozen(self, t): return self.k(t) < 4
    def mv(self, t): return (t % self.T) in self.mvs
    def arm(self, t): return self.k(t) in (1, 2)


def default_moves(f, T, dx=4):
    """earliest schedule: f+4, f+6, .."""
    return [(f + 4 + 2 * i) % T for i in range(dx)]


class Design:
    def __init__(self, T=13, cycle_dx=4):
        self.T, self.dx = T, cycle_dx
        self.bodies, self.pistons = {}, []

    def body(self, name, word, mat):
        b = Body(name, word, mat); assert b.T == self.T and sum(b.word) == self.dx
        self.bodies[name] = b; return b
    def glue(self, b, *cells):
        for c in cells: self.bodies[b].cells[tuple(c)] = ('G',)
    def rb(self, b, c): self.bodies[b].cells[tuple(c)] = ('R',)
    def piston(self, name, sticky, f, pos_f, victim, moves=None, note=''):
        """pos_f: absolute position at the start of tick f (tick-0 frame of the cycle containing f)."""
        p = Piston(name, sticky, f, pos_f, victim, moves if moves is not None else default_moves(f, self.T, self.dx), self.T, note)
        assert len(p.mvs) == self.dx
        self.pistons.append(p); return p
    def instantiate(self, perms=None): return list(self.pistons)

    # ------------------------------------------------------------ state
    def state(self, P, t):
        occ, errs = {}, []
        items = []
        for b in self.bodies.values():
            for p0, kind in b.cells.items(): items.append((b.pos(p0, t), ('B', b.name, kind)))
        for p in P:
            items.append((p.P[t], ('P', p.name, p)))
            if p.arm(t): items.append((sx(p.P[t], p.face), ('A', p.name, p)))
        for pos, it in items:
            if pos in occ: errs.append(('occupied', t, pos, occ[pos][1], it[1]))
            occ[pos] = it
        return occ, errs

    def moves(self, it, t):
        if it[0] == 'B': return self.bodies[it[1]].st(t)
        if it[0] == 'P': return it[2].mv(t)
        return False
    def flagged(self, it, t):
        """moving flag at the start of t: it started a move at t - 1 (immovable, not adhesive, no power)"""
        return self.moves(it, t - 1)

    def check(self, pistons=None, quiet=False):
        P = pistons if pistons is not None else self.pistons
        errs = []
        for t in range(self.T):
            occ, e = self.state(P, t); errs += e
            mov = {pos: it for pos, it in occ.items() if self.moves(it, t)}
            ext_heads = {}
            for p in P:
                if p.k(t) == 0:
                    front = sx(p.P[t], p.face)
                    if p.sticky:
                        ext_heads[front] = p
                        if front in occ: errs.append(('head_blocked', t, p.name, front, occ[front][1]))
                    else:
                        it = occ.get(front)
                        if not it or it[0] != 'B' or it[1] != p.victim:
                            errs.append(('push_victim', t, p.name, front, it[1] if it else None))
                        elif not self.bodies[p.victim].st(t): errs.append(('victim_rests', t, p.name))
                if p.sticky and p.k(t) == 2:
                    cell = sx(p.P[t], -2); it = occ.get(cell)
                    if not it or it[0] != 'B' or it[1] != p.victim or it[2][0] != 'G':
                        errs.append(('pull_victim', t, p.name, cell, it[1] if it else None))
                    elif not self.bodies[p.victim].st(t): errs.append(('victim_rests', t, p.name))
            pull_ok = {sx(p.P[t], -1): sx(p.P[t], -2) for p in P if p.sticky and p.k(t) == 2}
            for pos, it in mov.items():
                d = sx(pos, 1); o = occ.get(d)
                if d in ext_heads: errs.append(('into_extending_head', t, it[1], d))
                if o is None: continue
                if o[0] == 'A':
                    if not (o[2].sticky and pull_ok.get(d) == pos): errs.append(('into_arm', t, it[1], d, o[1]))
                    continue
                if d not in mov: errs.append(('into_static', t, it[1], d, o[1]))
                elif o[0] == 'B' and o[1] != it[1]:
                    if it[0] == 'B' or self._grabbers(occ, mov, pos, t) - {o[1]}:
                        errs.append(('into_other_group', t, it[1], d, o[1]))
            # carriers
            for pos, it in occ.items():
                if it[0] == 'P' and self.moves(it, t):
                    ok = any((o := mov.get(q)) and o[0] == 'B' and o[2][0] == 'G' for q in nb(pos)) or sx(pos, -1) in mov
                    if not ok: errs.append(('no_carrier', t, it[1], pos))
            # drags by moving glue
            for pos, it in mov.items():
                if it[0] != 'B' or it[2][0] != 'G': continue
                mat = self.bodies[it[1]].mat
                for q in nb(pos):
                    o = occ.get(q)
                    if not o or o[1] == it[1] or o[0] == 'A': continue
                    # an item that started moving at t - 1 is immovable only until its mover's finish action in
                    # tick t (random order), so it counts as draggable here
                    if o[0] == 'B':
                        if o[2][0] == 'G':
                            if self.bodies[o[1]].mat == mat: errs.append(('glue_contact', t, it[1], o[1], q))
                        elif not self.moves(o, t): errs.append(('drags_static_source', t, it[1], o[1], q))
                        else: errs.append(('drags_moving_source', t, it[1], o[1], q))
                    elif o[0] == 'P':
                        p = o[2]
                        if p.mv(t): continue                              # carried
                        k = p.k(t)
                        if k in (1, 2): continue                          # extended: immovable
                        if self.flagged(o, t): errs.append(('touches_finishing_carry', t, it[1], o[1])); continue
                        if k == 0:
                            if p.sticky or p.victim != it[1]: errs.append(('touches_unfired_piston', t, it[1], o[1]))
                        elif k == 3: errs.append(('touches_finishing_piston', t, it[1], o[1]))
                        else: errs.append(('drags_idle_piston', t, it[1], o[1], q))
            # same-material contact at rest
            for pos, it in occ.items():
                if it[0] == 'B' and it[2][0] == 'G' and not self.moves(it, t):
                    for q in nb(pos):
                        o = occ.get(q)
                        if o and o[0] == 'B' and o[1] != it[1] and o[2][0] == 'G' and not self.moves(o, t) \
                                and self.bodies[o[1]].mat == self.bodies[it[1]].mat:
                            errs.append(('glue_contact', t, it[1], o[1], q))
            # power
            pw = self.powered(P, t, occ)
            for p in P:
                if self.flagged(('P', p.name, p), t): continue
                k = p.k(t)
                if k in (1, 3): continue
                want = k == 0
                if (p.name in pw) != want: errs.append(('power', t, p.name, 'on' if p.name in pw else 'off', pw.get(p.name)))
        seen, out = set(), []
        for e in errs:
            r = repr(e)
            if r not in seen: seen.add(r); out.append(e)
        return out

    def _grabbers(self, occ, mov, pos, t):
        g = set()
        for q in nb(pos):
            o = mov.get(q)
            if o and o[0] == 'B' and o[2][0] == 'G': g.add(o[1])
        o = mov.get(sx(pos, -1))
        if o and o[0] == 'B': g.add(o[1])
        return g

    def powered(self, P, t, occ):
        """pistons powered at the power stage of tick t: redstone blocks beside them (body not moving), observers
        pulsing (body started at t - 2) that face them, or that face a resting glue cell beside them (hard power)"""
        out, hard = {}, {}
        for b in self.bodies.values():
            if not b.st(t - 2): continue
            for p0, kind in b.cells.items():
                if kind[0] != 'O': continue
                o = b.pos(p0, t); tgt = add(o, DIRS[kind[1]]); it = occ.get(tgt)
                if it and it[0] == 'P' and sx(it[2].P[t], it[2].face) != o: out[it[1]] = f'obs:{b.name}'
                elif it and it[0] == 'B' and it[2][0] == 'G' and not self.flagged(it, t): hard[tgt] = b.name
        for p in P:
            pos = p.P[t]; front = sx(pos, p.face)
            for q in nb(pos):
                if q == front: continue
                if q in hard: out[p.name] = f'hard:{hard[q]}'
                it = occ.get(q)
                if it and it[0] == 'B' and it[2][0] == 'R' and not self.bodies[it[1]].st(t - 1): out[p.name] = f'rb:{it[1]}'
        return out

    # ------------------------------------------------------------ loads
    def loads(self, pistons=None):
        P = pistons if pistons is not None else self.pistons
        out = {}
        for t in range(self.T):
            occ, _ = self.state(P, t)
            for b in self.bodies.values():
                if not b.st(t): continue
                riders, foreign = set(), set()
                for p0, kind in b.cells.items():
                    if kind[0] != 'G': continue
                    for q in nb(b.pos(p0, t)):
                        o = occ.get(q)
                        if not o or o[1] == b.name: continue
                        if o[0] == 'P' and self.moves(o, t): riders.add(o[1])
                        if o[0] == 'B' and o[2][0] != 'G': foreign.add((o[1], q))
                cells = {b.pos(p0, t) for p0 in b.cells} | {p.P[t] for p in P if p.name in riders}
                changed = True
                while changed:
                    changed = False
                    for p in P:
                        if p.name not in riders and p.mv(t) and sx(p.P[t], -1) in cells:
                            riders.add(p.name); cells.add(p.P[t]); changed = True
                out[(b.name, t)] = (len(b.cells), len(riders), len(foreign), sorted(riders))
        return out

    def report(self, pistons=None, file=sys.stdout):
        L = self.loads(pistons); mx = 0
        for b in self.bodies.values():
            row = []
            for t in range(self.T):
                if (b.name, t) in L:
                    own, r, f, _ = L[(b.name, t)]; tot = own + r + f; mx = max(mx, tot)
                    row.append(f'{t}:{tot}({own}+{r}{"+" + str(f) if f else ""})')
            print(f'{b.name:4s} {b.mat} {"".join("m" if x else "." for x in b.word)} cells {len(b.cells):2d} | ' + ' '.join(row), file=file)
        print('max load', mx, file=file)
        return mx

    # ------------------------------------------------------------ export
    def to_flyer(self, g=0, limit=1000, rng=0):
        """the orbit's state at the start of tick g, moving blocks and piston states included"""
        T = self.T; P = self.pistons; f = Flyer(rng_state=rng, push_limit=limit)
        occ, _ = self.state(P, g)
        prev = g - 1 if g > 0 else g - 1 + T                       # tick g-1 in the same frame
        # what started moving at g - 1 and which piston moved it
        mover_of = {}                                              # body -> piston that moved it at g-1
        for p in P:
            if p.k(g - 1) == 0 and not p.sticky: mover_of[p.victim] = p
            if p.k(g - 1) == 2 and p.sticky: mover_of[p.victim] = p
        lists = {p.name: [] for p in P}
        for b in self.bodies.values():
            mv = b.st(g - 1)
            for p0, kind in b.cells.items():
                pos = b.pos(p0, g)
                if kind[0] == 'G': blk = Block(Kind.SLIME if b.mat == 'S' else Kind.HONEY, moving=mv)
                elif kind[0] == 'R': blk = Block(Kind.REDSTONE_BLOCK, moving=mv)
                else: blk = Block.observer(kind[1], powered=b.st(g - 2), moving=mv)
                f.set(pos, blk)
                if mv: lists[mover_of[b.name].name].append(pos)
        # carried pistons at g-1: carrier = a body moving at g-1 with glue next to it (positions at g-1)
        occ1, _ = self.state(P, prev) if g == 0 else self.state(P, g - 1)
        for p in P:
            k = p.k(g)
            if p.mv(g - 1):
                pp = p.P[prev] if g == 0 else p.P[g - 1]
                car = None
                for q in nb(pp):
                    o = occ1.get(q)
                    if o and o[0] == 'B' and o[2][0] == 'G' and self.bodies[o[1]].st(g - 1): car = o[1]; break
                if car is None:
                    o = occ1.get(sx(pp, -1))
                    if o and o[0] == 'B' and self.bodies[o[1]].st(g - 1): car = o[1]
                    elif o and o[0] == 'P': car = ('P', o[1])
                assert car is not None, f'{p.name}: no carrier at {g - 1}'
                lists.setdefault(('carry', car), []).append(p.P[g])
            state = {0: 0, 1: 1, 2: 2, 3: 3}.get(k, 0)
            d = 1 if p.face == -1 else 0
            f.set(p.P[g], Block.piston(d, sticky=p.sticky, state=state, moving=p.mv(g - 1)))
            if p.arm(g): f.set(sx(p.P[g], p.face), Block(Kind.PISTON_ARM))
        # attach carried pistons to their carrier's mover
        for key in [k for k in lists if isinstance(k, tuple)]:
            car = key[1]
            if isinstance(car, tuple):        # pushed by a moving piston: find that piston's carrier list later
                raise NotImplementedError('piston pushed by a piston at the start tick')
            lists[mover_of[car].name] += lists.pop(key)
        for p in P:
            if lists[p.name]: f.set_piston_blocks(p.P[g], lists[p.name])
        return f
