"""The least that one mmmmww segment of a push loop weighs, for how far it reaches back: floor.py E [E ..] [--limit 14] [--helped] [--time 60] [--radius 3] [--free]
The segment is pushed in slots 1 to 3 and pulled in slot 4, and brings the three pushers of the next segment of the loop. E: how much further forward (planes, x at even speed; law of the loop: they add up to 7 per lap) its push contacts are than the
glue that brings those pushers. Nothing else is there: no other block, only these 7 pistons, so what comes out is a true lower bound for such a segment, for these ways the pistons take turns (one column, as in the flyers).
All rules of core.py: contacts, one piece, what rides along, power when it fires and never at a wrong moment. The pull may be anywhere along x. --helped: its pushers get their power from somebody else. Lanes: up to RADIUS away from the first pusher.
Asks for a segment of at most LIMIT and says so if there is none."""
import argparse, itertools, random, sys, time, types
import core as C, view as V, exact_layout as E, reaches as R
def ask(W, every, s, r, e, a):
    """s: the segment that is taken as the pattern, r: the one whose pushers it brings."""
    con, car = R.planes(W, every, s, r); now = con[0] - car[0]; by = round(e - now); assert abs(e - now - by) < .01, f'e can only be {now:.2f} and whole blocks more or less'
    push = [p for p in every if p[0].victim == s and not p[0].sticky]; pull = [p for p in every if p[0].victim == s and p[0].sticky]; out = [p for p in every if p[0].victim == r and not p[0].sticky and s in p[2]]
    # all of a bundle at one plane, the one with the most turns three times
    some = [(push[0][0], push[0][1] + by, push[0][2], (0, 0))] * 3 + [(*pull[0][:3], (0, 1))] + [(*out[0][:3], (0, 2))] * 3; lanes = [l for l in itertools.product(range(-a.radius, a.radius + 1), repeat=2) if abs(l[0]) + abs(l[1]) <= a.radius]
    feeds = [{-1} if a.helped else {s}] * 3 + [{-1}] * 4; m = [x + W.contact(q, q.roles[0]) for q, x, _, _ in some[:3]] + [out[0][1]]; spans = {s: (min(m) - a.margin, max(m) + a.margin)}
    def extra(M, place, glue, solid, mine):
        M.add(place[0][0, 0, some[0][1]] == 1)  # the first pusher in the middle, the others in order, and turned so that the second is in one eighth
        for l, v in ((k[:2], v) for k, v in place[1].items()):
            if not 0 <= l[1] <= l[0]: M.add(v == 0)
        for i, j in ((4, 5), (5, 6)): M.add(sum(n * v for n, v in enumerate(place[i].values())) < sum(n * v for n, v in enumerate(place[j].values())))
    b = types.SimpleNamespace(near=0, margin=0, shift=0, lanes=lanes, slides={3: range(-6, 7)}, extra=extra, limit=a.limit, pl=max(a.limit, 14), aim={}, loose=False, off=[], verbose=a.verbose, time=a.time, jobs=a.jobs)
    return C.step(W, [s], [s], {s: {}}, some, feeds, b, random.Random(1), spans)
if __name__ == '__main__':
    p = argparse.ArgumentParser(); add = p.add_argument; add('e', nargs='+', type=float); add('--limit', type=int, default=14); add('--helped', action='store_true'); add('--time', type=float, default=60); add("--radius", type=int, default=3); add("--margin", type=int, default=1); add('--jobs', type=int, default=3); add('--verbose', action='store_true'); add('--show', action='store_true'); a = p.parse_args()
    w, W = V.world('../../../bank/pl15/loop_of_3_two_at_15.flyer'); every = V.pistons(w, W)
    for q in [q for q, *_ in every if q.victim in (5, 4)]: assert q.sticky or len(q.roles) == 3
    for e in a.e:
        t = time.time(); st, cells, some = ask(W, every, 5, 4, e, a); got = C.loads(W, [5], cells, some)[5] if cells else ''
        print(f'e {e:g}, at most {a.limit}{" helped" if a.helped else ""}: {"there is one: " + str(got) + f" = {len(cells[5])} + {got - len(cells[5])}" if cells else "none" if st == "INFEASIBLE" else "?"} ({time.time() - t:.0f} s)', flush=True)
        if cells and a.show: V.show(([(s, k, *c) for s, v in cells.items() for c, k in v.items()], [(q.victim, q.sticky, l, x) for q, x, _, l in some]))
