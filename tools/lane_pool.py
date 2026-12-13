"""Lane-level piston sharing: which pooled schedules survive real adhesion and lanes?

usage: python tools/lane_pool.py WORD SHIFT,.. --pistons P [--reps R] [--carriers K] [--gmax G] [--budget S] [-v]

Every move is +x, so every block keeps its (y, z) forever: a piston lives in one lane, pushes the victim whose
contact is ahead of it in that lane, and is moved only by adhesion.  Model per piston (pushers only, power not
modelled):
  - victim V: its glue contact sits g >= 0 cells ahead of the piston (g = gap); a push needs g = 0;
  - carriers C (<= K bodies, V allowed): each has a glue rod in a side lane, long enough to stay beside the piston
    all cycle, so the piston moves in EVERY slot in which some carrier moves (adhesion is not optional), and also
    when g = 0 and V moves (the contact drags it), unless it is frozen;
  - a fire at f (extend f, retract f+1) needs g = 0, V moving at f, and every carrier other than V resting at f
    (a carrier moving in the fire slot races the extension); no fire right after a retraction (back-to-back fires
    are impossible: the next victim's contact would share the front cell);
  - the piston must never move into the contact: g = 0, V resting, a carrier moving -> error;
  - periodic: the state (g, frozen) repeats after the cycle (R copies of WORD), so the piston rides exactly as
    many slots as a body moves.
All such trajectories are enumerated per (V, C); CP-SAT then picks P of them (copies allowed) so that every body
move is made by exactly one fire, minimising the largest riders of one body in one moving slot (a piston counts
for every carrier that moves it then), then the glue of the carrier rods (sum of their lengths).
"""
import sys, itertools, time, collections
FULL = False
from ortools.sat.python import cp_model


def trajectories(W, V, C, S, gmax, span=2, full=False):
    """all periodic piston trajectories for victim V and carriers C; each: (fires, moves, rods, g0).
    Each carrier's rod covers an interval [a, b] of relative offsets (piston x - carrier x, both 0 at slot 0):
    the carrier drags the piston only while the offset is inside it, so a piston can slide off one rod and onto
    another (hopping).  full=True: rods long enough to always touch (the always-adjacent model)."""
    others = [c for c in C if c != V]
    cum = {c: [0] for c in C}
    for c in C:
        for t in range(S): cum[c].append(cum[c][-1] + W[c][t])
    ivs = [(-99, 99)] if full else [(a, b) for a in range(-span, span + 1) for b in range(a, span + 1)]
    best = {}
    for rods in itertools.product(ivs, repeat=len(C)):
        R = dict(zip(C, rods))
        found = []

        def dfs(t, g, frz, cool, start, fires, mv, x):
            if g > gmax or g < 0: return
            if t == S:
                if (g, frz, cool) == start: found.append((tuple(fires), tuple(mv)))
                return
            touch = [c for c in C if R[c][0] <= x - cum[c][t] <= R[c][1]]
            if frz:
                dfs(t + 1, g + W[V][t], 0, True, start, fires, mv + [0], x); return
            if g == 0 and W[V][t] and not cool and not any(W[c][t] for c in others if c in touch):
                dfs(t + 1, g + 1, 1, False, start, fires + [t], mv + [0], x)
            drag = any(W[c][t] for c in touch) or (g == 0 and W[V][t])
            if drag and g == 0 and not W[V][t]: return
            dfs(t + 1, g - drag + W[V][t], 0, False, start, fires, mv + [int(drag)], x + int(drag))

        for g0 in range(gmax + 1):
            for frz0, cool0 in ((0, False), (0, True), (1, False)):
                dfs(0, g0, frz0, cool0, (g0, frz0, cool0), [], [], 0)
        for fires, mv in found:
            if not fires: continue
            # carriers that really drag somewhere (others need no rod)
            x, used = 0, set()
            for t in range(S):
                for c in C:
                    if mv[t] and W[c][t] and R[c][0] <= x - cum[c][t] <= R[c][1]: used.add(c)
                x += mv[t]
            if used != set(c for c in C if c != V) | (used & {V}): continue
            cost = 0 if full else sum(R[c][1] - R[c][0] + 1 for c in used)
            key = (fires, mv)
            if key not in best or cost < best[key][0]: best[key] = (cost, {c: R[c] for c in used})
    return [(fires, mv, rods, cost) for (fires, mv), (cost, rods) in best.items()]


def solve(word, shifts, P, reps=2, K=2, gmax=4, budget=4.5, verbose=False):
    T0 = time.time()
    w1 = [1 if c == 'm' else 0 for c in word]; S1 = len(w1); S = S1 * reps; N = len(shifts)
    W = [[w1[(t - s) % S1] for t in range(S)] for s in shifts]
    types = []
    for V in range(N):
        for k in range(1, K + 1):
            for C in itertools.combinations(range(N), k):
                for fires, mv, rods, cost in trajectories(W, V, C, S, gmax, full=FULL):
                    rid = [(b, t) for t in range(S) if mv[t] for b in set(C) | {V} if W[b][t]]
                    types.append(dict(V=V, C=C, fires=fires, mv=mv, rods=rods, cost=cost, rid=rid))
    m = cp_model.CpModel()
    n = [m.NewIntVar(0, 2, '') for _ in types]
    for b in range(N):
        for t in range(S):
            if W[b][t]:
                m.Add(sum(n[i] for i, ty in enumerate(types) if ty['V'] == b and t in ty['fires']) == 1)
    m.Add(sum(n) == P)
    L = m.NewIntVar(0, P, 'L'); rid = collections.defaultdict(list)
    for i, ty in enumerate(types):
        for bt in ty['rid']: rid[bt].append(n[i])
    for bt, vs in rid.items(): m.Add(sum(vs) <= L)
    cost = sum(n[i] * ty['cost'] for i, ty in enumerate(types))
    m.Minimize(L * 1000 + cost)
    s = cp_model.CpSolver(); s.parameters.max_time_in_seconds = max(0.2, budget - (time.time() - T0)); s.parameters.num_workers = 8
    st = s.Solve(m); ok = st in (cp_model.OPTIMAL, cp_model.FEASIBLE)
    print(f'{word} x{reps} shifts {shifts} pistons {P} carriers<={K}: {len(types)} trajectories, {s.StatusName(st)}',
          f'max riders {s.Value(L)} rod cells {s.Value(cost)}' if ok else '', f'{time.time() - T0:.1f}s', flush=True)
    if not ok: return None
    chosen = [(ty, s.Value(n[i])) for i, ty in enumerate(types) if s.Value(n[i])]
    if verbose:
        for b in range(N): print(f'  body {b}    ' + ''.join('m' if W[b][t] else '.' for t in range(S)))
        for ty, c in chosen:
            line = ''.join('F' if t in ty['fires'] else ('-' if t - 1 in ty['fires'] or (t == 0 and S - 1 in ty['fires'])
                                                       else ('>' if ty['mv'][t] else '.')) for t in range(S))
            print(f'  {c}x V{ty["V"]} C{list(ty["C"])} {line}  rods {ty["rods"]}')
    return chosen


if __name__ == '__main__':
    a = sys.argv[1:]
    opt = lambda k, d=None: a[a.index(k) + 1] if k in a else d
    FULL = '--full' in a
    solve(a[0], [int(v) for v in a[1].split(',')], int(opt('--pistons')), int(opt('--reps', 2)), int(opt('--carriers', 2)),
          int(opt('--gmax', 4)), float(opt('--budget', 4.5)), '-v' in a)
