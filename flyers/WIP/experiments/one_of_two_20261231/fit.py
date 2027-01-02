"""The lightest flyer for a timing, made of teams of pistons of any size: fit.py OUT.json CYCLE PL SECONDS JOBS BOX WORD.. [--team "MEMBER.."] [--need TEXT] [--most N]
A layout is a choice of lives (all that `graph-construct team` says can happen to some pistons, see tools/src/construct/team.rs) that together make every move once, and blocks that do in every state of these lives
exactly what they say: there is power where a piston has it, and nowhere else where that matters, whoever takes a piston along touches it, and nothing is ever in the way. A single piston is a team of one. There are no roles.
WORD: `F2:mm......` has two twins that a half turn maps onto each other, `B:....m.m.` maps onto itself. BOX: y0,y1,z0,z1,x0,x1. The turn maps lane (y, z) to (1-y, 1-z), the chunk border is between z=0 and z=1."""
import os, sys, json, math, itertools, collections, subprocess, hashlib, time, random
from pathlib import Path
ROOT = Path(__file__).resolve().parents[4]; sys.path.insert(0, str(ROOT / 'tools'))
import exact_layout as E
from ortools.sat.python import cp_model
from concurrent.futures import ThreadPoolExecutor
EXE = str(ROOT / 'target/release/gc-team.exe'); HERE = Path(__file__).resolve().parent
REST, FIRED, OUT, BACK = range(4)
OFF = os.environ.get('OFF', '').split()  # rules left out, to see which one costs what: line mirror over pistons near touch power, or a move that need not be made like 2@4

class Life:
    """What can happen to a team: `steps` are (tick, all members before it, all members after it), and `who` who the members are: (half or None, sticky, victim)."""
    def __init__(self, c, who, steps, touch, over, border, power):
        self.c, self.who, self.steps, self.touch, self.over, self.border, self.power = c, who, steps, touch, over, border, power
        self.made = frozenset((who[i][2], t) for t, a, b in steps for i in range(len(who)) if b[i][3] and not a[i][3])
        self.key = min(self.written(p) for p in itertools.permutations(range(len(who)))) if len(who) < 5 else self.written(range(len(who)))
        # what each member goes through, for all that has to do with one of them only
        self.one = [frozenset((t, a[i], b[i]) for t, a, b in steps) for i in range(len(who))]
        self.like = [next(j for j in range(i + 1) if (who[j], self.one[j], touch[j]) == (who[i], self.one[i], touch[i])) for i in range(len(who))]
        self.weigh = {}
        for t, a, b in steps:
            n = collections.Counter(b[i][2] for i in range(len(who)) if b[i][2] is not None and b[i][0] > a[i][0])
            for s, k in n.items(): self.weigh[s, t] = max(self.weigh.get((s, t), 0), k)
    def written(self, p):
        name = lambda a: tuple(tuple(a[i]) for i in p)
        return repr((tuple(self.who[i] for i in p), sorted(((t, name(a), name(b)) for t, a, b in self.steps), key=repr), tuple(sorted(map(str, self.touch[i])) for i in p), sorted(self.over), self.border))
    def image(self, twins):
        turn = lambda q: (*q[:2], None if q[2] is None else twins[q[2]], *q[3:])
        return Life(self.c, [(None if h is None else not h, k, twins[v]) for h, k, v in self.who], [(t, tuple(map(turn, a)), tuple(map(turn, b))) for t, a, b in self.steps],
                    [frozenset((twins[s], x, yes) for s, x, yes in one) for one in self.touch], frozenset((twins[s], t, not half, x) for s, t, half, x in self.over), self.border, None)

def ask(c, words, twins, members, most, jobs=2, timeout=600, first=None, up=False):
    """The lives of a team, from the shared tool (kept in out/lives, by what was asked and by which version of the tool)."""
    args = ['team', *words, '--twins', ','.join(map(str, twins)), *[x for m in members for x in ('--member', m)], '--most', str(most), '--lives', *(['--first', str(first)] if first is not None else []), *(['--up'] if up else [])]
    name = hashlib.sha1((json.dumps(args) + str(Path(EXE).stat().st_mtime)).encode()).hexdigest()[:16]; kept = HERE / 'out/lives' / (name + '.jsonl'); kept.parent.mkdir(parents=True, exist_ok=True)
    if not kept.exists():
        r = subprocess.run([EXE, *args, '--jobs', str(jobs)], capture_output=True, text=True, timeout=timeout); assert r.returncode == 0, r.stderr
        kept.write_text(r.stdout)
    out = {}; m = [x.split(':') for x in members]; names = [list(map(int, x[3].split('+'))) for x in m]
    for line in kept.read_text().splitlines():
        d = json.loads(line); yes = lambda a: a[-1] is not None
        over = {(a[1], a[2]): a[3] for a in d['answers'] if a[0] == 'over' and yes(a)}; border = next((a[2] for a in d['answers'] if a[0] == 'border' and yes(a)), None)
        halves = bool(over) or border is not None or len({x[0] for x in m}) > 1
        who = [(x[0] == 'R' if halves else None, x[1] == 'pull', n[0]) for x, n in zip(m, names)]
        state = [(t, tuple(map(tuple, team)), nexts) for t, team, nexts in d['lives']]
        steps = [(t, team, tuple((q[0] + words[0].count('m') * (state[j][0] < t), *q[1:]) for q in state[j][1])) for t, team, nexts in state for j in nexts]
        touch = [frozenset((names[i][n], x, answer is not None) for what, cl, n, x, answer in (a for a in d['answers'] if a[0] == 'carry') if cl == int(m[i][2])) | {(s, None, False) for s in names[i]} for i in range(len(m))]  # (s, None, False): all touches of s that matter are here
        both = frozenset((s, t, (code & 1 == 1) != (first != s), code >> 1) for (first, t), code in over.items() for s in {first, twins[first]})
        one = Life(c, who, steps, touch, both, border, None); one.about = {k: d[k] for k in ('races', 'spare', 'states', 'weight')}; out.setdefault(one.key, one)
    return list(out.values())

class Fit:
    """What a block does to a member of a life: d is how far it is ahead of the block of the victim that the piston acts on, both where they are before tick 0 of the same cycle."""
    def __init__(self, tracks): self.tracks, self.c = tracks, tracks[0].c; self.known = {}
    def look(self, life, i, kind, s, side, d):
        key = life.key, i, kind, s, side, d
        if key not in self.known: self.known[key] = self._look(life, i, kind, s, side, d)
        return self.known[key]
    def _look(self, life, i, kind, s, side, d):
        """(is it in the way, the states in which it gives power that is needed, the touches that are needed)"""
        half, sticky, v = life.who[i]; face = -1 if sticky else 1; seg = self.tracks[s]; own = s == v; power, touch = set(), set(); says = {x: yes for f, x, yes in life.touch[i] if f == s}
        for t, a, b in life.one[i]:
            gap = d + seg.made(t) - a[0]
            if kind not in E.BLOCKS:
                if a[2] is None and a[1] in (REST, OUT) and self.feeds(kind, s, face, side, gap, t):
                    if a[5]: power.add((t, a))
                    else: return True, (), ()  # it would stay out, or fire
                continue
            go, goes, fire, pull = seg.goes(t), b[0] > a[0], b[1] == FIRED, a[1] == OUT and b[1] == BACK; out = fire or a[1] in (FIRED, OUT); by = b[2] == s
            if not side:
                pushes, arm = fire and not sticky, gap == face
                if gap == 0 or arm and out and not (pushes and own) or go and gap + 1 == face and out and not (pull and own) or pull and sticky and gap == 2 * face and not own and kind != E.SLICK \
                    or go and gap == -1 and (out or a[1] == BACK) or goes and gap == 1 and not (go and by): return True, (), ()
            if go and self.meets(kind, side, gap):
                place = a[0] - seg.made(t)
                if place in says:
                    if not says[place]: return True, (), ()
                    touch.add((s, place))
                elif a[1] in (REST, BACK) and None not in says: return True, (), ()  # it would take the piston along
        return False, frozenset(power), frozenset(touch)
    @staticmethod
    def meets(kind, side, gap): return (gap == 0 if side else abs(gap) == 1) if kind == E.GLUE else not side and gap == -1
    def feeds(self, kind, z, face, side, gap, t):
        hit = gap == 0 and not side and kind[2] != -face if kind[0] == E.POINT else gap == 0 if side else abs(gap) == 1 and gap != face
        return hit and (not self.tracks[z].goes(t - 1) if kind[1] == E.STILL else self.tracks[z].goes(t - 2))
    def pistons(self, one, i, two, j, d):
        """Two pistons in one lane, the second one so much further (as `d` above); of the same team they are never where they are not together."""
        key = one.key, i, two.key, j, d, one is two
        if key not in self.known:
            if one is two and i != j: pairs = {(t, a[i], b[i], a[j], b[j]) for t, a, b in one.steps}
            else:
                at = collections.defaultdict(set)
                for t, a, b in two.one[j]: at[t].add((a, b))
                pairs = ((t, a, b, *o) for t, a, b in one.one[i] for o in at[t])
            f, g = (-1 if x.who[k][1] else 1 for x, k in ((one, i), (two, j)))
            out = lambda a, b: b[1] == FIRED or a[1] in (FIRED, OUT)
            def bad(face, a, b, p, q, gap):
                go = b[0] > a[0]; other = q[0] > p[0]
                return out(a, b) and (gap == face or other and gap + 1 == face) or face < 0 and a[1] == OUT and b[1] == BACK and gap == 2 * face or go and gap == 1 and not (other and b[2] == q[2])
            self.known[key] = any(gap == 0 or out(a, b) and out(p, q) and gap + g == f or bad(f, a, b, p, q, gap) or bad(g, p, q, a, b, -gap) for t, a, b, p, q in pairs for gap in [d + p[0] - a[0]])
        return self.known[key]

def solve(c, tracks, twins, slime, lives, box, pl, seconds, jobs, symmetric=True, need=None, log=False, seed=1, race=None, look=None, up=False, rooms=None):
    """race: twins do different things. At this tick, before which every round starts, the half with z < 1 goes first, and the layout is its own mirror image, so that the other order gives the mirror image of all this."""
    began = time.time(); F = Fit(tracks); W = E.World(dict(c=c, segments=[sorted(t.on) for t in tracks], slime=slime)); M = cp_model.CpModel(); n = len(tracks); y0, y1, z0, z1, x0, x1 = box
    room = list(itertools.product(range(y0, y1 + 1), range(z0, z1 + 1), range(x0, x1 + 1))); turn = lambda at: (1 - at[0], 1 - at[1], *at[2:])
    glue, other, face = {}, {}, {}; new = M.new_bool_var  # rooms: for each segment how far along the flight its blocks may be, (from, to), within the box
    rooms = [[at for at in room if not rooms or rooms[s][0] <= at[2] <= rooms[s][1]] for s in range(n)]
    for s in range(n):
        for at in rooms[s]:
            if symmetric and (twins[s], turn(at)) in glue:
                o = twins[s], turn(at); glue[s, at], other[s, at] = glue[o], other[o]
                for on, d in itertools.product((E.STILL, E.PULSE), range(6)): face[s, at, on, d] = face[(*o, on, d if d < 2 else d ^ 1)]
                continue
            glue[s, at], other[s, at] = new(f'g{s}{at}'), new(f'o{s}{at}'); M.add_at_most_one(glue[s, at], other[s, at]); mine = []
            for on, d in itertools.product((E.STILL, E.PULSE), range(6)): face[s, at, on, d] = new(''); mine.append(face[s, at, on, d])
            M.add_at_most_one(mine); [M.add_implication(v, other[s, at]) for v in mine]
    near = lambda at: [(at[0] + dy, at[1] + dz, at[2] + dx) for dx, dy, dz in E.DIRS]
    for table in (glue, other):
        for (s, at), v in table.items(): M.add_bool_or(~v, *[glue[s, to] for to in near(at) if (s, to) in glue])
    # where there is power, as in exact_layout.py
    live = collections.defaultdict(lambda: collections.defaultdict(list))
    for (s, at), o in other.items():
        watch = [face[s, at, E.PULSE, d] for d in range(6)]; q = new(''); M.add_bool_or(~o, q, *watch); M.add_implication(q, o); [M.add_bool_or(~q, ~v) for v in watch]; live[E.POWER, E.STILL][s, at].append(q)
        for on, d in itertools.product((E.STILL, E.PULSE), range(6)):
            v = face[s, at, on, d]; dx, dy, dz = E.DIRS[d]; to = at[0] + dy, at[1] + dz, at[2] + dx
            if (s, to) not in glue: live[E.POINT, on, dx][s, to].append(v); continue
            for kind, there in (((E.POWER, on), glue[s, to]), ((E.POINT, on, dx), ~glue[s, to])):
                q = new(''); M.add_implication(q, v); M.add_implication(q, there); M.add_bool_or(~v, ~there, q); live[kind][s, to].append(q)
            for f in range(n):  # no power through glue of others
                if f == s: continue
                for x in range(x0, x1 + 1):
                    if (f, (*to[:2], x)) in glue and W.faces(s, on, f, x - to[2]): M.add_bool_or(~v, ~glue[f, (*to[:2], x)])
    lanes = collections.defaultdict(list)
    for kind, table in ((E.GLUE, glue), (E.SOLID, other)):
        for (s, at), v in table.items(): lanes[at[:2]].append((at[2], kind, s, v))
    for kind, table in live.items():
        for (s, at), some in table.items(): p = new(''); M.add_max_equality(p, some); lanes[at[:2]].append((at[2], kind, s, p))
    around = lambda y, z: [(side, *b) for side, lane in [(False, (y, z))] + [(True, (y + p, z + q)) for p, q in E.SIDES] for b in lanes.get(lane, ())]
    done = set()
    def never(*v):
        key = tuple(sorted({x.index for x in v}))
        if key not in done: done.add(key); M.add_bool_or([~x for x in {x.index: x for x in v}.values()])
    for y, z in list(lanes):
        for x, kind, s, v in lanes[y, z]:
            if kind in E.BLOCKS:
                for side, X, k, f, u in around(y, z):
                    if k in E.BLOCKS and f > s and W.clash(kind, s, k, f, side, X - x): never(v, u)
    # the lives: which there are, and where their members stand. Members that go through the same are not told apart
    names = {life.key: k for k, life in enumerate(lives)}; mirror, symmetric = symmetric, symmetric and race is None
    for life in list(lives) if symmetric else ():
        o = life.image(twins)
        if symmetric and o.key not in names: o.about = life.about; names[o.key] = len(lives); lives.append(o)
    use = [None] * len(lives); place = {}; spots = collections.defaultdict(list); apart = math.gcd(tracks[0].sum[-1], 16)
    border = [new(f'border{b}') for b in range(apart)]; M.add_exactly_one(border)
    for k, life in enumerate(lives):
        twin = names[life.image(twins).key] if symmetric else k
        use[k] = use[twin] if use[twin] is not None else new(f'life{k}')
        fixed = life.who[0][0] is not None
        for i in sorted(set(life.like)):
            half, sticky, v = life.who[i]; mine = []
            image = None  # which member of the turned life takes its place
            if symmetric:
                o = lives[twin]; me = life.image(twins); image = next(j for j in range(len(o.who)) if (o.who[j], o.one[j], o.touch[j]) == (me.who[i], me.one[i], me.touch[i])); image = o.like[image]
            for at in rooms[v]:
                if fixed and half != (at[1] >= 1): continue
                old = place.get((twin, image, turn(at))) if symmetric else None
                m = old if old is not None else new(''); place[k, i, at] = m; mine.append(m); spots[at[:2]].append((at[2], k, i, m)); M.add_implication(m, use[k]); M.add_implication(m, glue[v, at])
            M.add(sum(mine) == life.like.count(i) * use[k])
        if fixed and not up:  # the members stand where they do as seen from each other
            here = [new('') for x in range(x0, x1 + 1)]; M.add(sum(here) == use[k])
            for (j, x), i in itertools.product(enumerate(range(x0, x1 + 1)), sorted(set(life.like))):
                for y, z in itertools.product(range(y0, y1 + 1), range(z0, z1 + 1)):
                    if (k, i, (y, z, x)) in place: M.add_implication(place[k, i, (y, z, x)], here[j])
            if life.border is not None:
                for j, x in enumerate(range(x0, x1 + 1)): M.add_implication(here[j], border[(x + life.border) % apart])
            life.here = here
    if race is not None:
        # a piston and the one that has its place in the mirror image are the same when a round starts
        at_start = [{a for t, a, b in life.one[0] if t == race} for life in lives]; assert all(len(one) == 1 for one in at_start); at_start = [next(iter(one)) for one in at_start]; others = collections.defaultdict(list)
        for (k, i, at), m in place.items(): v = lives[k].who[i]; others[v[1], v[2], at_start[k], at].append(m)
        for (k, i, at), m in place.items() if 'mirror' not in OFF else (): v = lives[k].who[i]; M.add_bool_or(~m, *others[v[1], twins[v[2]], at_start[k], turn(at)])
        # the order counts at one place only: it is another coin elsewhere
        line = collections.defaultdict(lambda: new(''))
        for (k, i, at), m in place.items():
            if lives[k].over: M.add_implication(m, line[at[2] + at_start[k][0]])
        if 'line' not in OFF: M.add_at_most_one(line.values())
    # every move is made once
    for s in range(n):
        for t in tracks[s].on: (M.add_at_most_one if f'{s}@{t}' in OFF else M.add_exactly_one)([use[k] for k, life in enumerate(lives) if (s, t) in life.made])
    # who moves a segment stands where a life counts on it
    movers = collections.defaultdict(dict)
    for (k, i, at), m in place.items():
        for t, a, b in lives[k].one[i]:
            if b[3] and not a[3]: movers[lives[k].who[i][2], t][k, i, at, a[0]] = m, at[1] >= 1, at[2] + a[0]
    for k, life in enumerate(lives):
        for s, t, half, x in life.over if 'over' not in OFF else ():
            for (m, there, at), (j, X) in itertools.product(movers[s, t].values(), enumerate(range(x0, x1 + 1))):
                if up and there != half: never(use[k], m)
                elif not up and (there != half or at != X + x + tracks[s].made(t)): never(life.here[j], m)
    for (k, i, (y, z, x)), m in place.items():
        life = lives[k]; power, touch = collections.defaultdict(list), collections.defaultdict(list)
        for side, X, kind, s, u in around(y, z):
            bad, gives, touches = F.look(life, i, kind, s, side, X - x)
            if bad and 'near' in OFF: pass
            elif bad: never(m, u)
            else:
                for p in gives: power[p].append(u)
                for p in touches: touch[p].append(u)
        for t, a, b in life.one[i]:
            if a[5] and (t, a) not in power: power[t, a] = []
        for s, p, yes in life.touch[i]:
            if yes: touch[s, p]
        for some in {tuple(sorted(u.index for u in some)): some for some in (*(power.values() if 'power' not in OFF else ()), *(touch.values() if 'touch' not in OFF else ()))}.values(): M.add_bool_or(~m, *some)
    for lane in spots.values() if 'pistons' not in OFF else ():
        for (x, k, i, m), (X, l, j, u) in itertools.combinations(lane, 2):
            if k == l and i == j and lives[k].like.count(i) == 1: continue
            if k == l and i == j: # two that go through the same: any two of them
                js = [q for q in range(len(lives[k].who)) if lives[k].like[q] == i]
                if F.pistons(lives[k], js[0], lives[k], js[1], X - x): never(m, u)
            elif F.pistons(lives[k], i, lives[l], j, X - x): never(m, u)
    # weight, and one piece: from end to end along x, y and z together a piece of so many blocks is one shorter than that
    size = {}
    for s in range(n):
        own = [v for table in (glue, other) for (f, _), v in table.items() if f == s]; size[s] = sum(own)
        for t in tracks[s].on: M.add(size[s] + sum(life.weigh[s, t] * use[k] for k, life in enumerate(lives) if (s, t) in life.weigh) <= pl)
    if look: look(M, locals())
    if need: M.add(sum(need(life) * use[k] for k, life in enumerate(lives)) >= 1)
    print(f'{time.time() - began:.0f} s: {len(lives)} lives, {len(place)} places, {len(done)} clashes', flush=True)
    S = cp_model.CpSolver(); S.parameters.num_workers = jobs; S.parameters.random_seed = seed; S.parameters.log_search_progress = log; end = time.time() + seconds
    while True:
        S.parameters.max_time_in_seconds = max(1, end - time.time()); status = S.solve(M)
        if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE) or not E.apart(M, S, range(n), glue): break
    print(f'{time.time() - began:.0f} s: PL{pl}', S.status_name(status), flush=True)
    if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE): return None
    cells = [(s, 'Glue', *at) for (s, at), v in glue.items() if S.value(v)]
    for (s, at), v in other.items():
        if S.value(v): how = next((f'{E.FACING[on]}({d})' for on in E.FACING for d in range(6) if S.value(face[s, at, on, d])), 'Redstone'); cells.append((s, how, *at))
    team = [(k, i, at) for (k, i, at), m in place.items() if S.value(m)]
    return dict(c=c, pl=pl, slime=list(slime), segments=[sorted(t.on) for t in tracks], cells=cells, border=next(b for b in range(apart) if S.value(border[b])),
        lives=[dict(who=lives[k].who, about=lives[k].about, made=sorted(lives[k].made), places=[(i, *at) for q, i, at in team if q == k], like=lives[k].like, steps=[(t, a, b) for t, a, b in lives[k].steps]) for k in sorted({k for k, _, _ in team})])

def write(d, out):
    """The flyer at a tick at which nothing is on its way."""
    from fastflyer import Flyer, Block, Kind
    seg = [E.Track(d['c'], s) for s in d['segments']]
    for t in range(d['c']) if d.get('race') is None else [d['race']]:
        still = [next((a for u, a, b in life['steps'] if u == t and all(q[1] == REST and q[2] is None and not q[4] for q in a)), None) for life in d['lives']]
        if any(s.goes(t - 1) for s in seg) or None in still: continue
        blocks = {}
        for s, k, y, z, x in d['cells']:
            if k == 'Glue': b = Block(Kind.SLIME if d['slime'][s] else Kind.HONEY)
            elif k == 'Redstone': b = Block(Kind.REDSTONE_BLOCK)
            else: b = Block.rod(int(k[-2])) if k[0] == 'R' else Block.observer(int(k[-2]), powered=seg[s].goes(t - 2))
            blocks[x + seg[s].made(t), y, z] = b
        for life, state in zip(d['lives'], still):
            left = list(range(len(life['who'])))
            for i, y, z, x in life['places']:
                j = next(j for j in left if life['like'][j] == i); left.remove(j); at = x + state[j][0], y, z; assert at not in blocks
                blocks[at] = Block.piston(1 if life['who'][j][1] else 0, sticky=life['who'][j][1])
        x0, low = (min(p[i] for p in blocks) for i in (0, 1)); f = Flyer((x0 - d['border']) % 16, 0, 0, d['pl'])
        for (x, y, z), b in blocks.items(): f.set((x - x0, y - low, z + 15), b)
        f.save(out); return t, len(blocks)
    return None

def fly(d, out, ticks=1200):
    sys.path.insert(0, str(ROOT)); from fastflyer import research
    how = write(d, out)
    if not how: return 'something always moves, so there is no tick to write it at'
    need = ticks // d['c'] * len(d['segments'][0]) - 1; rows = research.samples(out, None, None, Path(out).with_suffix('.csv'), ticks, distance=need)
    return f"{out}: {how[1]} blocks, PL{d['pl']}, from tick {how[0]}: {sum(r['pass'] is True for r in rows)} of {len(rows)} fly {need} blocks in {ticks} ticks, least {min(r['distance'] for r in rows)}, failed pushes {max(r['extension_failures'] for r in rows)}"

def kinds(c, words, twins, others=2, chance=True):
    """Every team without halves: a piston on its own for any victim, with any few segments around it, and pushers of one victim that take turns by chance."""
    n = len(words); m = words[0].count('m')
    for v in range(n):
        for some in itertools.combinations([s for s in range(n) if s != v], min(others, n - 1)):
            for kind in ('pull', 'push'): yield [f"L:{kind}:0:{'+'.join(map(str, (v, *some)))}"]
            for k in range(2, m + 1) if chance else (): yield [f"L:push:0:{'+'.join(map(str, (v, *some)))}"] * k

def main():
    args = sys.argv[1:]; get = lambda name, default=None: next((args[i + 1] for i, x in enumerate(args) if x == name), default); every = lambda name: [args[i + 1] for i, x in enumerate(args) if x == name]
    cut = next((i for i, x in enumerate(args) if x.startswith('--')), len(args)); out, c, pl, seconds, jobs, box, *text = args[:cut]; c, pl, seconds, jobs = map(int, (c, pl, seconds, jobs)); words, twins = [], []
    for one in text:
        name, word = one.split(':'); assert len(word) == c
        if name.endswith('2'): twins += [len(words) + 1, len(words)]; words += [word, word]
        else: twins.append(len(words)); words.append(word)
    most = int(get('--most', 4)); began = time.time(); teams = [(m, most, False) for m in kinds(c, words, twins, int(get('--others', 2)), '--no-chance' not in args)] + [(t.split(), int(get('--team-most', most)), True) for t in every('--team')]
    if '--pairs' in args:  # a pair for every segment, on any two others
        teams += [([f'L:{kind}:0:{v}+{a}', f'R:{kind}:0:{v}+{b}'], most, True) for v in range(len(words)) for a, b in itertools.permutations([s for s in range(len(words)) if s != v], 2) for kind in ('pull', 'push')]
    with ThreadPoolExecutor(4) as pool: found = list(pool.map(lambda one: ask(c, words, twins, one[0], one[1], up=one[2] and '--up' in args), teams))
    lives = {}
    for (members, _, special), some in zip(teams, found):
        for life in some:
            if len(life.who) > 1 and not special and len(set(life.like)) > 1: continue
            life.special = special; lives.setdefault(life.key, life)
    lives = list(lives.values()); print(f'{time.time() - began:.0f} s: {len(lives)} lives', dict(collections.Counter((len(x.who), x.who[0][1], x.who[0][2], x.special) for x in lives)), flush=True)
    test = get('--need'); need = (lambda life: getattr(life, 'special', False) and (test == 'team' or eval(test, {}, dict(life.about, n=len(life.who), made=life.made)))) if test else None
    tracks = [E.Track(c, {t for t, k in enumerate(w) if k == 'm'}) for w in words]; box = tuple(map(int, box.split(',')))
    options = [g for g in itertools.product((True, False), repeat=len(words)) if g[0]]
    if get('--glue'): options = [options[int(i)] for i in get('--glue').split(',')]
    for slime in options:
        d = solve(c, tracks, twins, slime, list(lives), box, pl, seconds, jobs, '--free' not in args, need, '--log' in args, up='--up' in args)
        if d:
            Path(out).write_text(json.dumps(d)); print('glue', slime); [print('  ', x['who'], 'makes', x['made'], x['about']) for x in d['lives']]
            print(fly(d, str(Path(out).with_suffix('.flyer')))); return
if __name__ == '__main__': main()
