"""The lightest layout near a flyer, found with a solver instead of a random search: exact_layout.py FLYER [--free 0,1,2 | all] [--near 2] [--pl 14] [--time 60] [--out FLYER]
Takes the segments, what they do and all kinds of pistons from `graph-construct world`, and asks CP-SAT (ortools) for a layout where no segment moves more than PL
blocks: any cell near what a free segment has now may be its glue, redstone or lightning rod, and any piston of a free segment may be of any kind and anywhere near.
It keeps the symmetry of the flyer. INFEASIBLE means that there is none within those cells. The physics are those of tools/src/construct/physics.rs."""
import argparse, collections, functools, itertools, json, random, subprocess, time
from pathlib import Path
from ortools.sat.python import cp_model
ROOT = Path(__file__).resolve().parents[1]
FAR = 13
DIRS = [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)]  # x, y, z as the simulator numbers them
SIDES = [(1, 0), (-1, 0), (0, 1), (0, -1)]
GLUE, SOLID, SLICK = 'glue', 'solid', 'slick'  # slick: glazed terracotta, that glue does not stick to and that cannot be pulled
STILL, PULSE = 'still', 'pulse'  # when redstone and rods give power, and when observers do
POWER, POINT = 'power', 'point'  # power for all around it, and for a piston in this very cell; as a kind of block: (POWER, STILL), and (POINT, STILL, 1) from behind it in x, as no piston gets power from its front
FACING = {STILL: 'Rod', PULSE: 'Observer'}
THROUGH = 'through'  # glue that a rod or an observer of another segment faces now and then: (THROUGH, when that gives power, its segment, how much further what it faces is)
# Rules that can be left out, to see which one costs the blocks (--off): what comes out of that does not fly
RULES = dict(stick='glue of two segments does not stick together', blocks='blocks of two segments may be in the same place', power='pistons need no power', quiet='power at the wrong time does no harm',
    carry='nothing has to carry the pistons', near='blocks do not get in the way of pistons', pistons='pistons do not get in the way of each other', whole='segments need not be in one piece')
BLOCKS = GLUE, SOLID, SLICK; LIVE = [(POWER, on) for on in (STILL, PULSE)] + [(POINT, on, dx) for on in (STILL, PULSE) for dx in (-1, 0, 1)]

class Track:
    def __init__(self, c, moves):
        self.c, self.on, self.sum = c, frozenset(moves), [0]
        for t in range(c): self.sum.append(self.sum[-1] + (t in self.on))
    def goes(self, t): return t % self.c in self.on
    def made(self, t): return t // self.c * self.sum[-1] + self.sum[t % self.c]

class Role:
    def __init__(self, c, d):
        self.track, self.x, self.c, self.name = Track(c, d['moves']), d['x'], c, json.dumps(d)
        self.shots = tuple(map(tuple, d['shots']))  # when it fires, each time at the same block of its victim, and how much longer than it has to it stays out
        self.fire = self.shots[0][0]; self.known = [self._since(t) for t in range(c)]
        self.any, self.by, self.wait, self.shoves = [k[0] for k in d['carry']], [frozenset(k[1]) for k in d['carry']], frozenset(d['wait']), frozenset(d['shoves'])
        self.leaves = frozenset(d.get('leaves', ()))  # these may go while it fires: of two pistons over a chunk border one fires first and the other goes along, see `race` in solve
    def at(self, t): return self.x + self.track.made(t)
    def has(self, t, s): return self.any[t] or s in self.by[t]
    def alone(self, t): return None if self.any[t] or len(self.by[t]) != 1 else next(iter(self.by[t]))
    def since(self, t): return self.known[t % self.c]
    def _since(self, t):
        n, hold = min(((t - fire) % self.c, hold) for fire, hold in self.shots)
        return n if n < 1 else 1 if n < 2 + hold else n - hold
    def last(self, t): return min((fire for fire, _ in self.shots), key=lambda fire: (t - fire) % self.c)
    def back(self): return self.fire + 2 + self.shots[0][1]

class Piston:
    def __init__(self, c, d):
        self.victim, self.sticky, self.face, self.roles, self.c, self.raw = d['victim'], d['sticky'], d['face'], [Role(c, r) for r in d['roles']], c, d
    def either(self, role, t):
        fire = role.last(t)
        before = lambda o: all(o.track.goes(fire + k) == role.track.goes(fire + k) for k in range((t - fire) % self.c))
        return (role.since(t) == 3 or role.since(t) > 3 and role.track.goes(t - 1)) and any(o.fire == role.fire and o.track.goes(t) != role.track.goes(t) and before(o) for o in self.roles)

class Alike:
    """A piston of which only one role is known, and whether another one could be meant."""
    def __init__(self, victim, sticky, other): self.victim, self.sticky, self.face, self.other = victim, sticky, -1 if sticky else 1, other
    def either(self, role, t): return self.other

class World:
    def __init__(self, w):
        self.c, self.slime = w['c'], w['slime']; self.segments = [Track(self.c, m) for m in w['segments']]; self.known, self.images, self.apart = {}, {}, False
    def piston(self, d, key):
        """Pistons with the same key take turns in their roles. The same one is the same object, so that the caches below last."""
        name = json.dumps({**d, 'column': 0}), key
        if name not in self.known: self.known[name] = Piston(self.c, d); self.known[name].key = key
        return self.known[name]
    def powers(self, z, on, t): return not self.segments[z].goes(t - 1) if on == STILL else self.segments[z].goes(t - 2)
    def feeds(self, kind, z, face, side, gap, t):
        hit = gap == 0 and not side and kind[2] != -face if kind[0] == POINT else gap == 0 if side else abs(gap) == 1 and gap != face
        if kind[0] != THROUGH: return hit and self.powers(z, kind[1], t)
        return hit and self.powers(kind[2], kind[1], t) and not self.segments[z].goes(t - 1) and kind[3] + self.segments[kind[2]].made(t) == self.segments[z].made(t)
    def wakes(self, kind, z, face, side, gap, t):
        """The same, also if what it faces is the piston itself."""
        return self.feeds(kind, z, face, side, gap, t) or kind[0] == THROUGH and not side and self.powers(kind[2], kind[1], t) and gap + kind[3] + self.segments[kind[2]].made(t) == self.segments[z].made(t)
    def contact(self, q, r):
        t, ahead = (r.back(), 2 * q.face) if q.sticky else (r.fire, q.face)
        return r.at(t) + ahead - self.segments[q.victim].made(t)
    def piston_clash(self, kind, s, q, r, side, d, t):
        since, goes, seg = r.since(t), r.track.goes(t), self.segments[s]
        gap = d + seg.made(t) - r.at(t)
        if kind not in BLOCKS:
            return (since == 2 or since > 3 and t not in r.wait) and not r.track.goes(t - 1) and self.wakes(kind, s, q.face, side, gap, t)
        go, own = seg.goes(t), s == q.victim
        alone = r.alone(t) == s
        if not side:
            pulls = q.sticky and since == 2; arm, pushes = gap == q.face, not q.sticky and since == 0
            if gap == 0 or arm and since <= 2 and not (pushes and own) or go and gap + 1 == q.face and since <= 2 and not (pulls and own) or pulls and gap == 2 * q.face and not own and kind != SLICK \
                or go and gap == -1 and since <= 3 or goes and gap == 1 and not (go and (alone or r.any[t] or own and t in r.shoves)): return True
        if not (go and ((gap == 0 if side else abs(gap) == 1) if kind == GLUE else not side and gap == -1)): return False
        if since == 0: return (q.sticky or not own) and s not in r.leaves
        if since in (1, 2): return False
        if goes and r.has(t, s): return since == 3 and not q.either(r, t)
        return not q.either(r, t)
    @functools.lru_cache(None)
    def trouble(self, kind, s, q, side, d):
        # many pistons have the same roles: only where it matters what else a piston does in the same place, all of them are looked at
        sure = [self.role_trouble(kind, s, q.victim, q.sticky, r.name, side, d) for r in q.roles]
        return True if True in sure else None in sure and any(self.piston_clash(kind, s, q, r, side, d, t) for r in q.roles for t in range(self.c))
    @functools.lru_cache(None)
    def role_trouble(self, kind, s, victim, sticky, name, side, d):
        """Is a piston with this role in trouble, whatever its other roles are? None: that depends on them."""
        r = Role(self.c, json.loads(name)); ever = lambda either: any(self.piston_clash(kind, s, Alike(victim, sticky, either), r, side, d, t) for t in range(self.c))
        return True if ever(True) else None if ever(False) else False
    @functools.lru_cache(None)
    def carried(self, kind, s, r, side, d):
        out = []
        for t in r.track.on:
            gap = d + self.segments[s].made(t) - r.at(t)
            if self.segments[s].goes(t) and (kind == GLUE and gap == 0 if side else gap == -1 or kind == GLUE and gap == 1): out.append(t)
        return out
    @functools.lru_cache(None)
    def fires(self, kind, z, q, r, side, d, shot):
        fire, hold = shot
        return all(self.feeds(kind, z, q.face, side, d + self.segments[z].made(t) - r.at(t), t) for t in [fire, *range(fire + 2, fire + 2 + hold)])
    @functools.lru_cache(None)
    def clash(self, a, s, b, f, side, d):
        """Two blocks of different segments, d: x of the second minus x of the first."""
        sticks = lambda x, i, y, j: not self.apart and x == GLUE and (y == SOLID or self.slime[i] == self.slime[j])
        for t in range(self.c):
            one, two = self.segments[s], self.segments[f]; gap, go, too = d + two.made(t) - one.made(t), one.goes(t), two.goes(t)
            touch = gap == 0 if side else abs(gap) == 1
            if not side and (gap == 0 or go and gap == 1 or too and gap == -1) or touch and (go and sticks(a, s, b, f) or too and sticks(b, f, a, s)): return True
        return False
    @functools.lru_cache(None)
    def faces(self, z, on, f, d):
        """Does what a rod or an observer of z faces ever have glue of f, d further, while it gives power?"""
        return any(self.powers(z, on, t) and d + self.segments[f].made(t) == self.segments[z].made(t) for t in range(self.c))
    @functools.lru_cache(None)
    def pistons_clash(self, q, p, d):
        def one(q, a, b, gap, t):
            n = a.since(t)
            return n <= 2 and (gap == q.face or b.track.goes(t) and gap + 1 == q.face) or q.sticky and n == 2 and gap == 2 * q.face \
                or a.track.goes(t) and gap == 1 and not (b.track.goes(t) and a.alone(t) is not None and a.alone(t) == b.alone(t))
        return any(gap == 0 or a.since(t) <= 2 and b.since(t) <= 2 and gap + p.face == q.face or one(q, a, b, gap, t) or one(p, b, a, -gap, t)
            for i, a in enumerate(q.roles) for j, b in enumerate(p.roles) if not (q.key == p.key and i == j) for t in range(self.c) for gap in [d + b.at(t) - a.at(t)])

class Turn:
    """Maps a flyer onto itself: y and z turn, x goes `ahead`, segment s takes the place of segment names[s] and does what that did `ticks` ago."""
    def __init__(self, segments, names, turn, dy, dz, ahead, ticks=0):
        self.segments, self.names, self.turn, self.dy, self.dz, self.ahead, self.ticks = segments, names, turn, dy, dz, ahead, ticks
    def lane(self, y, z): a, b, c, d = self.turn; return a * y + b * z + self.dy, c * y + d * z + self.dz
    def further(self, track): return self.ahead - track.made(self.ticks)  # x is where something is at tick 0
    def cell(self, s, at): return *self.lane(*at[:2]), at[2] + self.further(self.segments[self.names[s]])
    def facing(self, d): dx, y, z = DIRS[d]; a, b = self.lane(0, 0); y, z = self.lane(y, z); return DIRS.index((dx, y - a, z - b))
    def late(self, ticks): return sorted((t + self.ticks) % self.segments[0].c for t in ticks)

def symmetry(w, W):
    """The turns of the flyer that map it onto itself, the identity first. A segment may do the same as the one whose place it takes some ticks later."""
    own = {}
    for s, k, y, z, x in w['cells']: own.setdefault(s, {})[y, z, x] = 'Glue' if k == 'Glue' else 'other'
    c, out, first = W.segments[0].c, [], next(iter(own[0])); words = [set(m) for m in w['segments']]
    for ticks in range(c):
        can = [[n for n in own if words[n] == {(t + ticks) % c for t in words[s]} and len(own[n]) == len(own[s])] for s in range(len(own))]
        for a, b, d, e in [(1, 0, 0, 1), (0, -1, 1, 0), (-1, 0, 0, -1), (0, 1, -1, 0), (1, 0, 0, -1), (-1, 0, 0, 1), (0, 1, 1, 0), (0, -1, -1, 0)] if all(can) else ():
            for n, to in ((n, to) for n in can[0] for to in own[n]):
                y, z, x = first; turn = Turn(W.segments, {0: n}, (a, b, d, e), to[0] - a * y - b * z, to[1] - d * y - e * z, to[2] - x + W.segments[n].made(ticks), ticks)
                for s in range(len(own)):
                    for n in can[s] if s else [n]:
                        turn.names[s] = n
                        if all(own[n].get(turn.cell(s, at)) == k for at, k in own[s].items()): break
                    else: break
                else: turn.names = [turn.names[s] for s in range(len(own))]; out.append(turn)
    out.sort(key=lambda g: g.names != list(range(len(g.names)))); return out

def courses(c, m, free, until, going):
    """All ways to go m blocks in between, a move every other tick at most."""
    ticks = [t for t in range(free, until - 1) if t % c in going]
    def more(k, last):
        if k == 0: yield (); return
        for t in ticks:
            if t >= last:
                for rest in more(k - 1, t + 2): yield (t, *rest)
    return more(m, free)

def any_graph(W, free, near=None, pairs=(), hold=1):
    """All kinds of pistons for the free segments, whatever the graph: spots, plates, shares and groups as `graph-construct world` has them for one graph. Any segment may take a piston along. `pairs`: these segments may also be moved by
    two pistons over a chunk border of which either one fires first, while the other goes along with its carrier, one of those in `near` (see `race`)."""
    c = W.c; segments = W.segments; m = segments[0].sum[-1]; going = set().union(*(s.on for s in segments)); out = dict(spots=[], plates=[], shares=[], groups=[]); column = itertools.count()
    def role(fire, hold, moves, by, x=0, wait=(), leaves=()):
        carry = [[False, []] for _ in range(c)]
        for t, s in zip(moves, by): carry[t % c] = [True, []] if s is None else [False, [s]]
        return dict(moves=sorted(t % c for t in moves), shots=[[fire % c, hold]], x=x, carry=carry, wait=[w % c for w in wait], shoves=[], leaves=list(leaves))
    for v in free:
        on, track = sorted(segments[v].on), segments[v]; out['groups'].append(dict(victim=v, counts=[m]))
        def rides(sticky, fire, moves): return tuple(v if not sticky and track.made(t) - track.made(fire) - k == 0 else None for k, t in enumerate(moves))
        def share(sticky, moves, spots, pistons=1, **more):
            good = []
            for d in spots:
                q = W.piston(d, (v, 'test', d['column'])); con = W.contact(q, q.roles[0])
                if any(W.contact(q, r) != con for r in q.roles) or W.trouble(GLUE, v, q, False, con): continue
                good.append(d)
            if good:
                out['shares'].append(dict(victim=v, arrows=[0] * len(moves), pull=sticky, moves=sorted(moves), shoves=[], pistons=pistons, spots=list(range(len(out['spots']), len(out['spots']) + len(good))), **more)); out['spots'] += good; out['plates'] += [0] * len(good)
        spot = lambda sticky, roles, col: dict(victim=v, sticky=sticky, face=-1 if sticky else 1, column=col, roles=roles)
        for t, sticky in itertools.product(on, (False, True)):
            share(sticky, [t], [spot(sticky, [role(f, h, mv, rides(sticky, f, mv))], next(column)) for h in range(hold + 1) for f in [((t - 2 - h) if sticky else t) % c] for mv in courses(c, m, f + 4 + h, f + c, going)])
        for k in range(2, m + 1):  # pushers in a row by chance
            for first in on:
                hits = [first]
                while len(hits) < k: hits.append(next(t for t in range(hits[-1] + 1, hits[-1] + c + 1) if t % c in on))
                if hits[-1] - first >= c - 4: continue
                table = [[role(f, 0, (*hits[:j], *mv), (*[v] * j, *rides(False, f, mv)), wait=hits[:j]) for mv in courses(c, m - j, f + 4, first + c, going)] for j, f in enumerate(hits)]; spots = []
                for roles in itertools.product(*table):
                    roles = [dict(r) for r in roles]
                    for r in roles: r['x'] = -Track(c, r['moves']).made(first % c)
                    spots.append(spot(False, roles, next(column)))
                share(False, [t % c for t in hits], spots, k)
        if v not in pairs: continue
        for fire in sorted(going):
            carriers = [s for s in near[v] if s != v and fire in segments[s].on]
            for sticky, h, h2 in itertools.product((True, False), [0], [0]):
                hit = fire + 2 + h if sticky else fire; table = collections.defaultdict(list)
                if hit % c not in on or not sticky and h + h2: continue
                for f2 in range(fire + 2, fire + c - 3):
                    hit2 = f2 + 2 + h2 if sticky else f2
                    if hit2 % c not in on or hit2 % c == hit % c: continue
                    for win, k in itertools.product(list(courses(c, m, fire + 4 + h, fire + c, going)), range(1, m + 1)):
                        for before, after in itertools.product(list(courses(c, k - 1, fire + 2, f2, going)), list(courses(c, m - k, f2 + 4 + h2, fire + c, going))):
                            two = (fire, *before, *after)
                            for pair in itertools.combinations(carriers, 2):
                                col = next(column)
                                for s in pair:
                                    one = role(fire, h, win, rides(sticky, fire, win), leaves=[s]); d = role(f2, h2, two, (s, *rides(sticky, f2 - c, [u - c for u in two])[1:]), wait=[fire])
                                    d['x'] = Role(c, one).at(fire % c) - Track(c, d['moves']).made(fire % c); table[hit2 % c].append(spot(sticky, [one, d], col))
                for other, spots in table.items(): share(sticky, [hit % c, other], spots, 2, carriers=2)
    return out

def solve(a, rng, w, W, turns, rep, to_rep, state, free, room=None):
    """room: per free segment the cells that it may have, instead of those near what it has now."""
    began, c, off = time.time(), W.c, getattr(a, 'off', ())
    W.apart = 'stick' in off
    M = cp_model.CpModel(); hint = {}
    now = collections.defaultdict(dict)
    for s, k, y, z, x in state['cells']: now[s][y, z, x] = k
    glue, other, slick, face = {}, {}, {}, {}  # of the segments in rep: s and (y, z, x), and which way a rod or an observer faces
    taken = {at for s in now if to_rep[s].names[s] not in free for at in now[s]}
    for s in rep:
        around = set(now[s])
        if s in free and room: around |= set(room[s])
        elif s in free:
            for _ in range(a.near): around |= {(y + dy, z + dz, x + dx) for y, z, x in around for dx, dy, dz in DIRS}
            around -= taken
        for at in sorted(around):
            k = now[s].get(at)
            is_now = dict(glue=k == 'Glue', other=k not in (None, 'Glue', 'Terracotta'), slick=k == 'Terracotta')
            g, o, l = (M.new_bool_var(f'{what}{s}{at}') if s in free and (what != 'slick' or a.slick) else M.new_constant(is_now[what]) for what in is_now)
            glue[s, at], other[s, at], slick[s, at] = g, o, l
            if s in free: M.add_at_most_one(g, o, l)
            if room and s == a.pin and (at[2], *at[:2]) <= (0, 0, 0): M.add(g == (at == (0, 0, 0)))  # its glue that is furthest back is here: so nothing is asked for twice, only moved
            for v, what in zip((g, o, l), is_now): hint[v] = is_now[what]
            for g in turns[1:]:
                if g.names[s] == s and (to := g.cell(s, at)) in around and to < at:  # it has the symmetry itself
                    for table in (glue, other, slick): M.add(table[s, at] == table[s, to])
            for on, d in itertools.product((STILL, PULSE), range(6)):
                is_now = k == f'{FACING[on]}({d})'
                if s in free or is_now: v = M.new_bool_var(''); face[s, at, on, d] = v; hint[v] = is_now
            if s in free: M.add(sum(face[s, at, on, d] for on in (STILL, PULSE) for d in range(6)) <= o)
    # where there is power: at redstone and rods, and at glue of its own that a rod or an observer faces. Without glue there it is a point
    live, reached = {what: {} for what in LIVE}, collections.defaultdict(list)
    for (s, at), o in other.items():
        watches = [face[s, at, PULSE, d] for d in range(6) if (s, at, PULSE, d) in face]
        q = M.new_bool_var(''); M.add_bool_or(~o, q, *watches); M.add_implication(q, o); reached[STILL, s, at].append(q); hint[q] = hint[o] and not any(hint[v] for v in watches)
        for v in watches: M.add_bool_or(~q, ~v)
    for (s, (y, z, x), on, d), v in face.items():
        dx, dy, dz = DIRS[d]; to = (y + dy, z + dz, x + dx)
        if (s, to) not in glue: live[POINT, on, dx].setdefault((s, to), []).append(v); continue
        wire = M.new_bool_var(''); M.add(wire == glue[s, to] + slick[s, to]); hint[wire] = hint[glue[s, to]] or hint[slick[s, to]]  # both pass it on
        for what, there in ((POWER, wire), (POINT, ~wire)):
            q = M.new_bool_var(''); M.add_implication(q, v); M.add_implication(q, there); M.add_bool_or(~v, ~there, q); hint[q] = bool(hint[v] and hint[wire] == (what == POWER))
            if what == POWER: reached[on, s, to].append(q)
            else: live[POINT, on, dx].setdefault((s, to), []).append(q)
    for (on, s, at), parts in reached.items(): live[POWER, on][s, at] = parts
    for table in live.values():
        for key, parts in table.items():
            p = M.new_bool_var(''); M.add_max_equality(p, parts); table[key] = p; hint[p] = any(hint[q] for q in parts)
    # every image of these, by lane: x, kind, segment, variable
    lanes = collections.defaultdict(list)
    for kind, table in ((GLUE, glue), (SOLID, other), (SLICK, slick), *live.items()):
        for (s, at), v in table.items():
            for g in turns: y, z, x = g.cell(s, at); lanes[y, z].append((x, kind, g.names[s], v))
    def around(y, z): return [(side, *b) for side, lane in [(False, (y, z))] + [(True, (y + p, z + q)) for p, q in SIDES] for b in lanes.get(lane, ())]
    seen = set()
    known = lambda x: hint.get(x, None) if x.index >= 0 else not hint.get(~x, False)
    broken = collections.Counter()  # what the flyer itself does not do: a mistake in here, or a block that this does not know (power that others pass on)
    def one_of(why, *v):
        if not any(known(x) for x in v): broken[why] += 1
        M.add_bool_or(*v)
    def never(*v, why='clash'):
        key = tuple(sorted(x.index for x in v))
        if key not in seen and all(known(x) for x in v): broken[why] += 1
        if key not in seen: seen.add(key); M.add_bool_or(*[~x for x in v])
    for kind, table in ((GLUE, glue), (SOLID, other), (SLICK, slick)):
        for (s, (y, z, x)), v in table.items():
            for side, X, k, f, u in around(y, z):
                if k in BLOCKS and f != s and 'blocks' not in off and abs(X - x) <= FAR and W.clash(kind, s, k, f, side, X - x): never(v, u) if v.index != u.index else M.add(v == 0)
    # what a rod or an observer faces: glue of another segment passes the power on. Without --relays only where the flyer has that now
    relays = []
    for (s, (y, z, x), on, d), v in face.items():
        dx, dy, dz = DIRS[d]; lane, x, faced = (y + dy, z + dz), x + dx, []
        for X, k, f, u in lanes.get(lane, ()):
            if k not in (GLUE, SLICK) or f == s or abs(X - x) > FAR or not W.faces(s, on, f, X - x): continue
            if not (known(u) and known(v)) and not a.relays: never(v, u); continue
            faced.append(u); r = M.new_bool_var(''); M.add_implication(r, v); M.add_implication(r, u); M.add_bool_or(~v, ~u, r); hint[r] = bool(known(u) and known(v))
            relays += [((there := g.cell(f, (*lane, X))), (THROUGH, on, g.names[s], g.cell(s, (*lane, x))[2] - there[2]), g.names[f], r) for g in turns]
        if len(faced) > 1: M.add(sum(faced) <= 1).only_enforce_if(v)
    for (y, z, x), kind, f, r in relays: lanes[y, z].append((x, kind, f, r))
    # glue that takes the whole segment along: that is where the pistons get hold of it
    core = {(s, at): M.new_bool_var('') for s, at in glue if s in free}
    for key, v in core.items(): M.add_implication(v, glue[key]); hint[v] = hint[glue[key]]
    # what stays where it is: a new piston cannot be where that is in the way
    fixed, standing = collections.defaultdict(list), collections.defaultdict(list)
    for (y, z), some in lanes.items(): fixed[y, z] = [(x, kind, f) for x, kind, f, u in some if to_rep[f].names[f] not in free and known(u) and 'near' not in off]
    for q, at in state['pistons']:
        if to_rep[q['victim']].names[q['victim']] not in free: standing[tuple(at[:2])].append((at[2], W.piston(q, (q['victim'], 'now', q['column']))))
    def blocked(q, y, z, x):
        return any(abs(X - x) <= FAR and W.trouble(kind, f, q, side, X - x) for side, lane in [(False, (y, z))] + [(True, (y + p, z + o)) for p, o in SIDES] for X, kind, f in fixed.get(lane, ()) if kind in BLOCKS) \
            or any(abs(X - x) <= FAR and W.pistons_clash(q, p, X - x) for X, p in standing.get((y, z), ()))
    # pistons
    place, by_lane, pick = [], collections.defaultdict(list), collections.defaultdict(list)
    def put(v, q, at, plate, key, was):
        place.append((v, q, at, plate, key)); hint[v] = was
    current = collections.defaultdict(list)
    for d, at in state['pistons']: current[d['victim']].append((W.piston(d, (d['victim'], 'now', d['column'])), tuple(at)))
    forced = []
    shape = lambda q: (q.sticky, sorted((tuple(sorted(r.track.on)), r.shots) for r in q.roles))
    first = lambda q, at: (*at[:2], at[2] + min(q.roles, key=lambda r: r.fire).x)  # the same piston may be written with another role first
    for v in rep:
        if v not in free:
            for q, at in current[v]:
                x = at[2] + W.contact(q, q.roles[0]); plate = 0
                while now[v].get((*at[:2], x + plate)) != 'Glue': plate += 1
                put(M.new_constant(1), q, at, plate, q.key, True)
            continue
        # a stroke that shoves moves two segments: what they weigh together is not counted here
        shares = [(i, sh) for i, sh in enumerate(w['shares']) if sh['victim'] == v and (a.fewest or not sh['shoves'])]; chosen = {i: M.new_bool_var(f'share{i}') for i, _ in shares}
        for t in W.segments[v].on: M.add_exactly_one(chosen[i] for i, sh in shares if t in sh['moves'])
        forced += [chosen[i] for i, sh in shares if sh.get('carriers')]
        counts = next(g['counts'] for g in w['groups'] if g['victim'] == v)
        for arrow, count in enumerate(counts): M.add(sum(sh['arrows'].count(arrow) * chosen[i] for i, sh in shares) == count)
        spare, there = list(current[v]), [first(*one) for one in current[v]]
        columns_of = {}
        for i, sh in shares:
            columns = collections.defaultdict(list)
            for k in sh['spots']: columns[w['spots'][k]['column']].append(k)
            uses = [M.new_bool_var('') for _ in columns]; M.add(sum(uses) == chosen[i]); columns_of[i] = uses
            for use, ks in zip(uses, columns.values()):
                mine, each = [], collections.defaultdict(list)
                for k in ks:
                    q = W.piston(w['spots'][k], (v, i, w['spots'][k]['column'])); con = W.contact(q, q.roles[0]); plate = w['plates'][k]
                    for (s, (y, z, x)), g in glue.items():
                        if s != v: continue
                        at = (y, z, x - plate - con)
                        if any((v, (y, z, x - 1 - j)) not in other for j in range(plate)): continue
                        if not room and min(sum(abs(i - j) for i, j in zip(first(q, at), p)) for p in there) > a.shift: continue
                        if blocked(q, *at): continue
                        var = M.new_bool_var(''); mine.append(var); each[q.roles[0].leaves].append(var); was = False
                        for one in spare:
                            if first(*one) == first(q, at) and shape(one[0]) == shape(q) and now[v].get((y, z, x)) == 'Glue' and all((y, z, x - 1 - j) in now[v] for j in range(plate)): was = True; spare.remove(one); break
                        put(var, q, at, plate, q.key, was)
                hint[use] = any(hint[u] for u in mine)
                for some in each.values(): M.add(sum(some) == sh['pistons'] // len(each) * use)
                if len(each) < sh.get('carriers', 1): M.add(use == 0)
        for i, sh in shares: hint[chosen[i]] = any(hint[u] for u in columns_of[i])
        for q, at in spare: print('segment', v, 'has a piston that the plan does not know', at, shape(q), 'contact', W.contact(q, q.roles[0]), [(k, x) for (y, z, x), k in now[v].items() if (y, z) == at[:2]])
    if getattr(a, 'pairs', False) == 'must': M.add_bool_or(*forced, *([] if forced else [M.new_constant(0)]))
    # a part of the question: for each SEGMENT NUMBER in turn, the next of the places where a pusher of that segment can be that has one is this one, counted from the last one that was named. After all of them
    # comes the part in which no other place has one. All parts together are the whole question
    order, start = {}, collections.Counter()
    for v, i in zip(*[iter(getattr(a, 'case', None) or ())] * 2):
        if v not in order:
            spots = collections.defaultdict(list)
            for u, q, at, _, _ in place:
                if q.victim == v and not q.sticky: spots[at].append(u)
            order[v] = [spots[at] for at in sorted(spots, key=lambda at: (-len(spots[at]), at))]
        rest = order[v][start[v]:]
        if i > len(rest): print('no such case, there are', len(rest) + 1); return state, None, 'NO CASE'
        M.add(sum(u for some in rest[:i] for u in some) == 0)
        if i < len(rest): M.add(sum(rest[i]) >= 1)
        start[v] += i + 1
    riders = {}
    for v, q, (y, z, x), plate, key in place:
        base = x + W.contact(q, q.roles[0]); near = [b for b in around(y, z) if abs(b[1] - x) <= FAR]
        if q.victim in free:
            M.add_implication(v, core[q.victim, (y, z, base + plate)])
            for j in range(plate): M.add_implication(v, other[q.victim, (y, z, base + j)])
        for side, X, kind, s, u in near:
            if ('near' if kind in BLOCKS else 'quiet') not in off and W.trouble(kind, s, q, side, X - x): never(v, u, why=f'trouble {kind}')
        for j, r in enumerate(q.roles):
            can = collections.defaultdict(list)
            for side, X, kind, s, u in near:
                if kind not in BLOCKS: continue
                for t in W.carried(kind, s, r, side, X - x): can[t].append((s, u))
            for t in r.track.on:
                if r.any[t]:  # what goes along in front of it has to be what takes it along
                    ahead = [(s, u) for side, X, kind, s, u in near if not side and kind in BLOCKS and W.segments[s].goes(t) and X - x + W.segments[s].made(t) - r.at(t) == 1]
                    for (s, u), (f, o) in itertools.product(ahead, can[t]):
                        if s != f: M.add_bool_or(~v, ~u, ~o)
                if 'carry' not in off: one_of(f'carry {q.victim} {t}', ~v, *[u for _, u in can[t]])
                by = q.raw['roles'][j]['carry'][t][1]
                for s, u in can[t]:
                    if getattr(a, 'same', False) and by and s not in by: never(v, u, why='carried by another segment'); continue
                    who = (q.roles[0].leaves, j) if q.roles[0].leaves else r.shots  # of a pair it matters which one it is, see below
                    y_ = riders.setdefault((q.victim, q.sticky, who, s, t), None)
                    if y_ is None: y_ = riders[q.victim, q.sticky, who, s, t] = M.new_bool_var('')
                    M.add_bool_or(~v, ~u, y_)
                    if hint[v] and hint[u]: hint[y_] = True
            for shot in r.shots if 'power' not in off else (): one_of(f'power {q.victim} {q.sticky} {shot[0]}', ~v, *[u for side, X, kind, s, u in near if kind not in BLOCKS and W.fires(kind, s, q, r, side, X - x, shot)])
        for g in turns: by_lane[g.lane(y, z)].append((x + g.ahead, v, q, g))
    if getattr(a, 'pairs', False): assert len(turns) == 1, 'a pair and symmetry do not go together here yet'; race(M, W, place, around, getattr(a, 'up', False))
    def image(q, g):
        """The same piston for the image of its victim. Its place, unlike that of a block, has nothing to do with what a segment did before tick 0: that goes into its roles."""
        if (q, g.names[0], g.ticks) not in W.images:
            d = json.loads(json.dumps(q.raw)); d['victim'] = g.names[q.victim]
            for r in d['roles']:
                for what in ('moves', 'wait', 'shoves'): r[what] = g.late(r[what])
                r['leaves'] = [g.names[s] for s in r.get('leaves', ())]
                r['x'] -= Track(c, r['moves']).made(g.ticks); r['shots'] = sorted([(fire + g.ticks) % c, hold] for fire, hold in r['shots'])
                r['carry'] = [[any_, [g.names[s] for s in by]] for any_, by in (r['carry'][(t - g.ticks) % c] for t in range(c))]
            W.images[q, g.names[0], g.ticks] = W.piston(d, (g.names[q.victim], *q.key[1:]))
        return W.images[q, g.names[0], g.ticks]
    for v, q, (y, z, x), plate, key in place if 'pistons' not in off else ():
        for X, u, p, g in by_lane[y, z]:
            if abs(X - x) > FAR or u.index == v.index and X == x and g.names[q.victim] == q.victim: continue
            if W.pistons_clash(q, image(p, g), X - x): never(v, u, why='pistons') if u.index != v.index else M.add(v == 0)
    # of a pair one has the first role and the other the second, or the other way round
    pairs = collections.defaultdict(lambda: collections.defaultdict(dict))
    for (v, sticky, who, s, t), y in list(riders.items()):
        if isinstance(who[0], frozenset): pairs[v, sticky, 'pair', s, t][who[0]][who[1]] = y; del riders[v, sticky, who, s, t]
    for key, ones in pairs.items():
        n = M.new_int_var(0, 2, ''); riders[key] = n; hint[n] = 0
        for a_, b_ in [(x, y) for x in ones for y in ones if x != y] or [(x, None) for x in ones]:
            for j in (0, 1): M.add(n >= ones[a_].get(j, 0) + (ones[b_].get(1 - j, 0) if b_ else 0))
    # weight
    over, sizes = [], []
    for s in rep:
        own = [v for table in (glue, other, slick) for (f, _), v in table.items() if f == s]; same = {(g.names[s], *g.late([t])): t for g in turns for t in W.segments[s].on}
        size = M.new_int_var(0, 40, ''); M.add(size == sum(own)); sizes.append(len({g.names[s] for g in turns}) * size); load = M.new_int_var(0, 60, f'load{s}'); hint[size] = sum(hint[v] for v in own)
        for t in W.segments[s].on: M.add(load >= size + sum(y for k, y in riders.items() if same.get(k[3:]) == t))
        e = M.new_int_var(0, 40, ''); M.add(e >= load - a.pl); over.append((s, load, e))
    # besides that something at random, so that rounds wander among the layouts that are as good
    pieces, few = [], getattr(a, 'pieces', False)  # where each piece of a segment starts
    if a.hard or a.fewest or getattr(a, 'total', False) or few: M.add(sum(e for s, _, e in over if s in free or not getattr(a, 'part', False)) == 0)
    aim, lazy = getattr(a, 'aim', None) or {}, getattr(a, 'lazy', False) and not few and 'whole' not in off
    for s, load, _ in over:
        if s in aim and s in free: M.add(load <= aim[s])
    if getattr(a, 'leave', 0):  # so many blocks of the free ones have to go somewhere else
        old = [glue[s, at] for s in free for at, k in now[s].items() if k == 'Glue' and (s, at) in glue]; M.add(sum(old) <= len(old) - a.leave)
    if a.fewest: M.minimize(sum(sizes))
    elif getattr(a, 'total', False): M.minimize(sum(load for _, load, _ in over))
    elif a.hard or few or aim: pass
    else: M.minimize(sum(100 * e for _, _, e in over) + sum(rng.randrange(4) * load for s, load, _ in over if s in free))
    # one piece: glue takes along all that touches it, but slick blocks, and every block pushes what is in front of it. Something flows from one block
    # of the core along those ways, and each block uses up one. Only the core brings it to the core, by glue
    # that alone the solver finds hard to reason with. What follows from it: from end to end along x, y and z together a piece of so many blocks is one shorter than that
    sizes_of = {s: sum(v for table in (glue, other, slick) for (f, _), v in table.items() if f == s) for s in free}
    for s in free if 'whole' not in off and not few else ():
        cells, ends = [at for f, at in glue if f == s], []
        for i in range(3):
            low, high = min(at[i] for at in cells), max(at[i] for at in cells); first, last = M.new_int_var(low, high, ''), M.new_int_var(low, high, ''); ends.append(last - first)
            for k in range(low, high + 1):
                there = M.new_bool_var('')
                for at in cells:
                    if at[i] == k:
                        for table in (glue, other, slick): M.add_implication(table[s, at], there)
                M.add(first <= k).only_enforce_if(there); M.add(last >= k).only_enforce_if(there)
        M.add(sum(ends) + 1 <= sizes_of[s])
    if lazy:  # flows make the question hard: first only that each block touches glue, and further below a cut for every way in which an answer falls apart. Here all glue holds together, also what is only pushed
        for (s, at), v in glue.items():
            if s not in free: continue
            M.add_implication(v, core[s, at]); by = [glue[s, to] for dx, dy, dz in DIRS if (s, to := (at[0] + dy, at[1] + dz, at[2] + dx)) in glue]; hint[core[s, at]] = hint[v]
            for table in (glue, other, slick): M.add_bool_or(~table[s, at], *by)
    for s in free if 'whole' not in off and not lazy else ():
        cells, flow = [at for f, at in glue if f == s], collections.defaultdict(list)
        used = {at: glue[s, at] + other[s, at] + slick[s, at] for at in cells}
        for at in cells:
            for dx, dy, dz in DIRS:
                to = (at[0] + dy, at[1] + dz, at[2] + dx)
                if (s, to) not in glue: continue
                way, f = M.new_bool_var(''), M.new_int_var(0, a.pl, ''); M.add(f <= a.pl * way); flow[to].append(f); flow[at].append(-f)
                M.add(used[to] == 1).only_enforce_if(way); M.add_bool_or(~way, ~core[s, to], core[s, at])
                if dx == 1: M.add(used[at] == 1).only_enforce_if(way)
                else: M.add_implication(way, glue[s, at]); M.add_implication(way, ~slick[s, to])
        root = {at: M.new_bool_var('') for at in cells}; pieces += [(s, r) for r in root.values()]
        if few: M.add_at_least_one(root.values())
        else: M.add_exactly_one(root.values())
        for at in cells:
            source = M.new_int_var(0, a.pl + 1, ''); M.add(source <= (a.pl + 1) * root[at]); M.add(used[at] == 1).only_enforce_if(root[at]) if few else M.add_implication(root[at], core[s, at]); M.add(source + sum(flow[at]) == used[at])
    # besides that some places at random, so that it does not stay where it is
    if few: M.minimize(sum(1000 * r for _, r in pieces) + sum(rng.randrange(8) * v for (s, _), v in glue.items() if s in free))
    for v, x in hint.items():
        if isinstance(v, cp_model.IntVar) : M.add_hint(v, int(x))
    if broken and not room: print('the flyer itself breaks', dict(broken))
    if a.no_hint: M.clear_hints()
    solver = cp_model.CpSolver(); solver.parameters.max_time_in_seconds = a.time; solver.parameters.num_workers = a.jobs; solver.parameters.random_seed = rng.randrange(1 << 30); solver.parameters.log_search_progress = a.verbose
    for one in a.set.split(): name, value = one.split('='); setattr(solver.parameters, name, type(getattr(solver.parameters, name))(int(value)))
    status = solver.solve(M); end = time.time() + a.time - solver.wall_time
    while lazy and status in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        cuts = apart(M, solver, free, glue)
        if not cuts: break
        if time.time() > end: status = cp_model.UNKNOWN; break
        M.clear_hints(); [M.add_hint(v, solver.value(v)) for v in hint if isinstance(v, cp_model.IntVar)]
        solver.parameters.max_time_in_seconds = max(1, end - time.time()); status = solver.solve(M)
    found = status in (cp_model.OPTIMAL, cp_model.FEASIBLE)
    loads = {s: solver.value(l) for s, l, _ in over} if found else {}
    total = sum(max(0, l - a.pl) for l in loads.values())
    if not a.quiet: print(f'{time.time() - began:.0f} s: free {free}, {len(glue)} cells, {len(place)} pistons, {len(seen)} clashes:', solver.status_name(status), 'over', total, 'at least', max(0, int(-(-(solver.best_objective_bound - 3 * 40 * len(free)) // 100))) if found and not a.hard and not a.fewest else '', list(loads.values()), f'{solver.objective_value:.0f} blocks besides the pistons, at least {solver.best_objective_bound:.0f}' if found and a.fewest else '', flush=True)
    if found and few:
        # what is too much here is not weight, but pieces
        loads = {s: a.pl + state['pieces'].get(s, 1) - 1 for s in rep} | {s: a.pl - 1 + sum(solver.value(r) for f, r in pieces if f == s) for s in free}; total = sum(l - a.pl for l in loads.values())
        if not a.quiet: print('pieces too many:', total, {s: l - a.pl for s, l in loads.items() if l > a.pl}, 'of the free ones at least', int(solver.best_objective_bound // 1000) - len(free), flush=True)
    if not found: return state, None, solver.status_name(status)
    cells, pistons, column = [], [], {}
    for g in turns:
        for (s, at), v in glue.items():
            if solver.value(v): cells.append((g.names[s], 'Glue', *g.cell(s, at)))
        for (s, at), v in other.items():
            if solver.value(v):
                on, d = next(((on, d) for on in FACING for d in range(6) if (s, at, on, d) in face and solver.value(face[s, at, on, d])), (None, None))
                cells.append((g.names[s], 'Redstone' if d is None else f'{FACING[on]}({g.facing(d)})', *g.cell(s, at)))
        for (s, at), v in slick.items():
            if solver.value(v): cells.append((g.names[s], 'Terracotta', *g.cell(s, at)))
        for v, q, at, _, _ in place:
            if solver.value(v): p = image(q, g); pistons.append(({**p.raw, 'column': column.setdefault(p.key, len(column))}, (*g.lane(*at[:2]), at[2] + g.ahead)))
    return dict(cells=cells, pistons=pistons, pieces={s: l - a.pl + 1 for s, l in loads.items()} if few else {}), total, loads

def race(M, W, place, around, up=False):
    """Pistons that fire while their carrier goes (`leaves`): whoever moves that carrier is over a chunk border, and at the same x then, so that no other border comes between. Of a pair of them each one is on the side of
    who moves the carrier of the other: whichever side goes first, one of the two fires and the other goes along. The border is between two lanes, along y or z as a flyer can be turned, and the same for all.
    `up`: for a flyer that goes up. Chunks have no end that way, so how far ahead they are does not matter."""
    lanes = sorted({at[:2] for _, _, at, _, _ in place}); border = {(axis, k): M.new_bool_var('') for axis in (0, 1) for k in range(min(l[axis] for l in lanes) + 1, max(l[axis] for l in lanes) + 1)}
    M.add_exactly_one(border.values()); between = lambda a, b: [v for (axis, k), v in border.items() if (a[axis] < k) != (b[axis] < k)]
    movers, racers = collections.defaultdict(list), collections.defaultdict(list)
    for v, q, (y, z, x), _, _ in place:
        for r in q.roles:
            for fire, hold in r.shots: movers[q.victim, (fire + 2 + hold if q.sticky else fire) % W.c].append((v, (y, z), x + r.at(fire)))
        r = q.roles[0]
        if not r.leaves: continue
        racers[q.key].append((v, (y, z), x + r.at(r.fire), r.leaves, r.fire))
        for s in r.leaves:  # nobody else may move it: of pistons that take turns by chance it can be any of them
            M.add_bool_or(~v, *{u.index: u for side, X, kind, f, u in around(y, z) if f == s and kind in BLOCKS and r.fire in W.carried(kind, s, q.roles[1], side, X - x)}.values())
    for some in racers.values():
        for v, lane, x, leaves, fire in some:
            for m, other, at in {(m.index, at): (m, other, at) for s in leaves for m, other, at in movers[s, fire]}.values(): M.add_bool_or(~v, ~m, *(between(lane, other) if up or at == x else ()))
        for (v, lane, x, leaves, _), (u, other, at, others, _) in itertools.combinations(some, 2):
            if leaves != others: M.add_bool_or(~v, ~u, *(between(lane, other) if up or at == x else ()))

def apart(M, solver, free, glue):
    """For every free segment whose glue is in pieces: from glue of a piece to glue of another there is only a way through more glue around the first piece, as a block that is no glue takes nothing along behind it. (That
    every block touches glue is asked from the start.) Returns how many such cuts it added."""
    cuts = 0
    for s in free:
        left, pieces = {at for (f, at), v in glue.items() if f == s and solver.value(v)}, []; near = lambda at: [(at[0] + dy, at[1] + dz, at[2] + dx) for dx, dy, dz in DIRS]
        while left:
            todo = [left.pop()]; piece = set(todo)
            while todo:
                for to in near(todo.pop()):
                    if to in left: left.discard(to); piece.add(to); todo.append(to)
            pieces.append(piece)
        for piece in pieces if len(pieces) > 1 else ():
            wall = sum(glue[s, at] for at in {to for at in piece for to in near(at) if (s, to) in glue} - piece)
            for u in piece:
                for v in set().union(*pieces) - piece: M.add(wall >= glue[s, u] + glue[s, v] - 1); cuts += 1
    return cuts

def in_pieces(cells):
    """How many pieces some blocks (kind, y, z, x) of a segment are: glue holds what touches it, and what is behind a block pushes it."""
    kind = {tuple(at): k for k, *at in cells}; left, count = set(kind), 0
    while left:
        count += 1; todo = [left.pop()]
        while todo:
            y, z, x = todo.pop()
            for dx, dy, dz in DIRS:
                to = (y + dy, z + dz, x + dx)
                if to in left and (dx or 'Glue' in (kind[to], kind[y, z, x])): left.discard(to); todo.append(to)
    return count

def text(state):
    """The blocks and pistons as `graph-construct arrange` reads them."""
    some = lambda these: ','.join(map(str, these)) or '-'; lines = [f"cell {s} {k.replace('(', ':').replace(')', '')} {y} {z} {x}" for s, k, y, z, x in state['cells']]
    for d, (y, z, x) in state['pistons']:
        lines.append(f"piston {d['victim']} {int(d['sticky'])} {d['face']} {d['column']} {y} {z} {x}")
        for r in d['roles']: lines.append(f"role {','.join(f'{fire}:{hold}' for fire, hold in r['shots'])} {r['x']} {some(r['moves'])} {some(r['wait'])} {some(r['shoves'])} " + ' '.join('*' if any_ else some(by) for any_, by in r['carry']))
    return '\n'.join(lines)

def write(a, state):
    """The layout as a flyer in a.out."""
    file = Path(a.out).with_suffix('.txt'); file.write_text(text(state))
    made = subprocess.run([a.exe, 'arrange', a.flyer, str(file), a.out], capture_output=True, text=True); print(made.stdout.strip())
    if made.returncode: raise SystemExit(f'the layout was found, but {a.out} could not be written: {made.stderr.strip()}')

def main():
    arg = argparse.ArgumentParser(description=__doc__); add = arg.add_argument
    add('flyer'); add('--free', default='all'); add('--near', type=int, default=2); add('--shift', type=int, default=2); add('--pl', type=int, default=14); add('--time', type=float, default=60)
    add('--exe', default=str(ROOT / 'target/release/graph-construct.exe')); add('--jobs', type=int, default=8); add('--seed', type=int, default=0); add('--out'); add('--verbose', action='store_true'); add('--hard', action='store_true', help='only looks for a flyer without a block too many: much quicker to show that there is none')
    add('--part', action='store_true', help='with --hard: only the free segments have to be light enough'); add('--fewest', action='store_true', help='the fewest blocks that stay under the push limit'); add('--total', action='store_true', help='the least load of all segments together, under the push limit')
    add('--any-graph', action='store_true', help='the free segments may get another graph: any pistons may move them, and anything may take those along. With --rounds it looks for a lighter flyer with a new graph')
    add('--same', action='store_true', help='exactly the same graph: a piston may not be carried by another segment that moves alike')
    add('--pieces', action='store_true', help='segments may be in several pieces, but as few as possible: how far this is from a flyer with that push limit. With --rounds it goes on until every segment is in one piece')
    add('--case', type=int, nargs='+', metavar='SEGMENT NUMBER', help='only a part of the question, by where the pushers of these segments are: tools/cases.py asks them all')
    add('--lazy', action='store_true', help='in one piece by cuts instead of flows: often much quicker'); add('--aim', type=lambda t: {int(x.split(':')[0]): int(x.split(':')[1]) for x in t.split(',')}, help='limits for some segments, like 3:15,4:14, instead of a goal: any layout that keeps them will do')
    add('--slick', action='store_true', help='also with glazed terracotta'); add('--relays', action='store_true', help='also with power through the glue of another segment where the flyer does not have that yet'); add('--quiet', action='store_true'); add('--no-hint', action='store_true')
    add('--off', nargs='*', default=[], choices=RULES, help='leaves out rules, to see what they cost: ' + '; '.join(f'{k}: {v}' for k, v in RULES.items()))
    add('--set', default='', help='more parameters of the solver: NAME=NUMBER ..')
    add('--rounds', type=int, default=0, help='so many rounds, each with 1 to --size segments free that touch each other, one of them too heavy; one on its own gets one more of --near'); add('--size', type=int, default=3)
    a = arg.parse_args(); rng = random.Random(a.seed)
    w = json.loads(subprocess.run([a.exe, 'world', a.flyer], capture_output=True, text=True, check=True).stdout); W = World(w); n = len(W.segments)
    turns = symmetry(w, W); rep = sorted({min(g.names[s] for g in turns) for s in range(n)}); to_rep = {s: next(g for g in turns if g.names[s] in rep) for s in range(n)}
    state = dict(cells=w['cells'], pistons=list(zip(w['pistons'], w['at'])))
    print(f'{len(turns)} turns, segments {rep}')
    if a.any_graph: w.update(any_graph(W, rep))
    home = lambda s: to_rep[s].names[s]
    links = collections.defaultdict(set)
    for q in w['pistons']:
        for r in q['roles']:
            for one in r['carry']:
                for s in one[1]: links[home(s)].add(home(q['victim'])); links[home(q['victim'])].add(home(s))
    loads, near, best, worst = {}, a.near, float('inf'), float('inf')
    if a.pieces:
        # first a layout that is light enough and falls apart, then fewer and fewer pieces
        state, total, _ = solve(argparse.Namespace(**{**vars(a), 'off': [*a.off, 'whole'], 'hard': True, 'pieces': False, 'time': 10 * a.time}), rng, w, W, turns, rep, to_rep, state, rep)
        if total is None: raise SystemExit('not even in pieces')
        state['pieces'] = {s: in_pieces([c[1:] for c in state['cells'] if c[0] == s]) for s in rep}; loads = {s: a.pl + n - 1 for s, n in state['pieces'].items()}; print('pieces to begin with:', state['pieces'])
    for k in range(max(1, a.rounds)):
        if a.rounds:
            free = {rng.choice([s for s in rep if loads.get(s, 99) > a.pl] or rep)}
            size = rng.randint(1, a.size); a.near = near + (size == 1)
            while len(free) < size: free.add(rng.choice(sorted(set().union(*(links[s] for s in free)) - free) or rep))
        else: free = rep if a.free == 'all' else {home(int(s)) for s in a.free.split(',')}
        found, total, new = solve(a, rng, w, W, turns, rep, to_rep, state, sorted(free))
        if total is None or total > best: continue
        # as heavy in all, but spread more evenly, is better too: then the flyer needs less
        even = max(new.values()); better = (total, even) < (best, worst)
        if a.out and better and not (a.pieces and total): write(a, found)
        state, best, loads, worst = found, total, new, even
        if total == 0: print('DONE'); break

if __name__ == '__main__': main()
