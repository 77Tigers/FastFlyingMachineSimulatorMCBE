"""floor.py for every way in which a bundle can be made: floor2.py E [E ..] [--limit 14] [--split 123 1|23 ..] [--slide 3] [--helped] [--extra 0] [--time 60]
One mmmmww segment S, pushed in slots 1 to 3 (its pushers in any split into columns), pulled in slot 4, that brings the pushers of slots 1 to 3 of another one (--extra N: and N bundles more, for the front). Nothing else is there.
E = plane of its own pusher that does slot 3 minus plane of the pusher that it brings for slot 3, + 1/3 x 7, so that the E's of a loop add up to 7 per lap whatever the planes of the others are. All other pistons may be up to SLIDE planes away
from those. What it brings: one piston per slot, power that wakes them wrongly is not looked at. 'none' = no such segment within RADIUS lanes: a true lower bound, whatever the rest of the flyer looks like (for pistons carried by victim or source)."""
import argparse, itertools, random, time, types
import core as C, view as V, exact_layout as E, reaches as R
SPLITS = ['123', '1|23', '12|3', '1|2|3']
def spot(w, W, victim, slots, key, alone=False):
    """The kind of piston that takes turns in these slots of the victim."""
    on = sorted(W.segments[victim].on); first = next(t for t in on if (t - 2) % 12 not in on); order = [(first + 2 * i) % 12 for i in range(4)]; want = sorted(order[i - 1] for i in slots)
    for sh in w['shares']:
        if sh['victim'] == victim and not sh['pull'] and sorted(sh['moves']) == want:
            for k in sh['spots']:
                raw = w['spots'][k]
                if w['plates'][k] == min(w['plates'][j] for j in sh['spots']): return W.piston({**raw, 'roles': [{**r, 'carry': [[False, [x for x in by if not (alone and x == victim and len(by) > 1)]] for _, by in r['carry']]} for r in raw['roles']]}, key)
def plane(W, q, x, s, shot=None):
    """Where a piston is for segment s when it fires (in the clock of s): the x of its head's place, seen from s."""
def ask(w, W, every, s, r, e, split, a):
    own = []; n = 0
    for part in split.split('|'):
        q = spot(w, W, s, list(map(int, part)), ('own', part, a.case), a.case == 'A'); assert q, part; own += [(q, part)] * len(part)
    con0 = {id(q): W.contact(q, q.roles[0]) for q, _ in own}; pull = next(p for p in every if p[0].victim == s and p[0].sticky); out = []
    for b in range(1 + a.extra):
        for i in (1, 2, 3): q = spot(w, W, r, [1, 2, 3] if a.column else [i], ('out', b) if a.column else ('out', b, i)); assert q; out.append((q, i))
    # x of a pusher so that its contact is at plane c, and of one that s brings so that the glue beside it is at plane g (both as x at tick 0 of s)
    beside = lambda q: min(o.at(t) - W.segments[s].made(t) for o in q.roles for t in o.track.on if s in o.by[t])
    # the same e as in reaches.py: contact minus glue, both seen from s
    some = [(q, 0 + e - con0[id(q)], {s, r, 90}, (0, 0)) for q, _ in own] + [(pull[0], e - W.contact(pull[0], pull[0].roles[0]), {s}, (0, 1))] + [(q, 0 - beside(q), {s, r}, (0, 2)) for q, _ in out]
    lead = max(range(3), key=lambda i: ('3' in own[i][1], -i)); keep = 4 + 2
    lanes = [l for l in itertools.product(range(-a.radius, a.radius + 1), repeat=2) if abs(l[0]) + abs(l[1]) <= a.radius]; near = range(-a.slide, a.slide + 1)
    slides = {i: near for i in range(len(some))}; slides[lead] = slides[keep] = range(1); slides[3] = range(-max(e, 0) - 2, 3)
    if a.flat: slides = {i: range(1) for i in slides} | {3: slides[3]}
    spans = {s: (min(e, 0) - a.slide * (not a.flat) - a.margin, max(e, 0) + a.slide * (not a.flat) + a.margin)}
    def extra(M, place, glue, solid, mine):
        M.add(sum(v for k, v in place[lead].items() if k[:2] == (0, 0)) == 1); order = lambda at: sum(n * v for n, v in enumerate(at.values()))
        for i, j in itertools.combinations([i for i in range(3) if i != lead], 2):
            if own[i][1] == own[j][1]: M.add(order(place[i]) < order(place[j]))
        for b in range(1, a.extra): M.add(order(place[4 + 3 * b]) < order(place[7 + 3 * b]))
        for k, v in place[keep].items():  # turned and mirrored so that the lead of what it brings is in one eighth
            if not 0 <= k[1] <= k[0]: M.add(v == 0)
    feeds = [{-1} if a.helped else {s}] * 3 + [{-1}] * (len(some) - 3)
    b = types.SimpleNamespace(near=0, margin=0, shift=0, lanes=lanes, slides=slides, extra=extra, limit=a.limit, pl=max(a.limit, 14), aim={}, loose=False, off=[], verbose=a.verbose, time=a.time, jobs=a.jobs, deaf=set() if a.wary else set(range(4, len(some))), blocks=a.limit - 3 * (1 + a.extra) - (a.case == 'B'))  # it carries all that it brings in its slots 3 and 4
    return C.step(W, [s], [s], {s: {}}, some, feeds, b, random.Random(1), spans)
if __name__ == '__main__':
    p = argparse.ArgumentParser(); add = p.add_argument; add('e', nargs='+', type=int); add('--limit', type=int, default=14); add('--split', nargs='*', default=SPLITS); add('--cases', default='AB', help='A: nothing rides along by chance, B: something does, so a block less'); add('--wary', action='store_true', help='power at a wrong time counts for what it brings too'); add('--column', action='store_true', help='what it brings takes turns as one column'); add('--slide', type=int, default=2); add('--flat', action='store_true', help='all of a bundle in one plane'); add('--helped', action='store_true'); add('--extra', type=int, default=0); add('--time', type=float, default=60); add('--radius', type=int, default=3); add('--margin', type=int, default=1); add('--jobs', type=int, default=3); add('--verbose', action='store_true'); add('--show', action='store_true'); a = p.parse_args()
    w, W = V.world('../../../bank/pl15/loop_of_3_two_at_15.flyer'); every = V.pistons(w, W)
    for e, split, a.case in itertools.product(a.e, a.split, a.cases):
        t = time.time(); st, cells, some = ask(w, W, every, 5, 4, e, split, a); got = C.loads(W, [5], cells, some)[5] if cells else ''
        print(f'e {e}, split {split} {a.case}, at most {a.limit}{" helped" if a.helped else ""}{" flat" if a.flat else ""}{f" +{a.extra} bundles" if a.extra else ""}: {"there is one: " + str(got) + f" = {len(cells[5])} + {got - len(cells[5])}" if cells else "none" if st == "INFEASIBLE" else "?"} ({time.time() - t:.0f} s)', flush=True)
        if cells and a.show: V.show(([(s, k, *c) for s, v in cells.items() for c, k in v.items()], [(q.victim, q.sticky, l, x) for q, x, _, l in some]))
