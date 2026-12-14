"""Tick-level closure with hopping pistons and rider floor, for periods of any length (odd ones included).

Like tools/slot_closure.py --assign, but every time is a tick (1 rt) and the piston follows the simulator's state
machine, so a piston may be held and released on an odd tick.  Bodies: tick words ('m' = starts a +1 move at that
tick, '.' or 'w' = no start), all advancing equally per period.

Each body move (V, t) is made by one piston P:
  push  P extends at t (with --race not if V started a move at t-2: slot_closure's race rule; race rings
        such as bank/pl22/four_push_ring push right after a move with pushers riding the victim);
  pull  P (sticky) extends at e = t-2 (or t-3 with --hold: held one tick, released by its source leaving at t-1)
        and retracts at t.
P is frozen (immovable) from its extension to the end of its retraction; in the rest of the period it makes the
same number of moves as a body, each carried by a body that starts a move at that tick (its *carrier*; one glue
cell beside P).  P's moves are any choice of start ticks in its free window (2 ticks per move).
Checks: power (redstone block on X: X and P not moving, same offset; observer on X: X started at t-2) gives
exactly the planned extension and retraction; a carrier's contact cell never drags P when P should stay (it may
touch P while P is frozen); P and V share a lane and never hit or drag (as tools/rigid_ticks.py).
A rigid piston is the special case where one body carries all of P's moves.
CP-SAT picks one option per move and one carrier per hopper move, minimising the largest number of hoppers
riding one body in one move (riders).  Cells and geometry beyond one lane and one contact per carrier are not
modelled; load >= body cells + riders.

usage: python tools/hopper_ticks.py WORD SHIFT,..  [--hold] [--race] [--near D,..] [--budget S] [-v]
       --near: only bodies whose shift differs from the victim's by one of D (mod period) carry or power its
       pistons (ring locality: in a ring with lag L use --near=-L,0,L)
       python tools/hopper_ticks.py --bodies A=WORD,B=WORD,..  [--hold] [--budget S] [-v]
example (3.333 mmwmmw classes in ticks): python tools/hopper_ticks.py m.m...m.m... 0,2,4
"""
import itertools, sys, time
from ortools.sat.python import cp_model

HOLD = RACE = False
NEAR = None    # optional {(victim, body)} pairs allowed as carrier / power source (ring locality)
T = M = 0
names, start = [], {}


def configure(bodies, hold=False, race=False, near=None):
    """set the module's bodies {name: tick word}; near: optional set of (victim, helper) name pairs allowed to carry
    or power the victim's pistons (e.g. ring neighbours only)"""
    global HOLD, RACE, T, M, names, start, NEAR
    HOLD, RACE, NEAR = hold, race, near
    B = {k: v.replace('.', 'w') for k, v in bodies.items()}
    T = len(next(iter(B.values())))
    names = list(B)
    start = {n: [B[n][t] == 'm' for t in range(T)] for n in names}
    Ms = {sum(v) for v in start.values()}
    assert len(Ms) == 1, 'all bodies must make the same number of moves per period'
    M = Ms.pop()
    for n in names:
        assert all(not (start[n][t] and start[n][(t + 1) % T]) for t in range(T)), f'{n}: adjacent starts'
    return B


def rotations(word, shifts):
    word = word.replace('.', 'w')
    return {str(r): ''.join(word[(t - r) % len(word)] for t in range(len(word))) for r in shifts}


def st(n, t): return start[n][t % T]
def moving(n, t): return st(n, t - 1)
def D(n, t): return sum(start[n][:t % T]) + (t // T) * M        # moves started before t (t >= 0)


class Piston:
    """a piston with its own start set (frozen window excluded)"""
    def __init__(self, starts):
        self.s = [False] * T
        for x in starts: self.s[x % T] = True
    def st(self, t): return self.s[t % T]
    def moving(self, t): return self.s[(t - 1) % T]
    def D(self, t): return sum(self.s[:t % T]) + (t // T) * M


def words_in(lo, hi):
    """start-tick sets of M moves inside the tick window [lo, hi] (each move uses 2 ticks)"""
    out = []
    for c in itertools.combinations(range(lo, hi), M):
        if all(c[i + 1] - c[i] >= 2 for i in range(M - 1)) and c[-1] + 1 <= hi:
            out.append(c)
    return out


def powered(P, X, src, o, t):
    if P.moving(t) or D(X, t) - P.D(t) != o: return False
    return not moving(X, t) if src == 'rb' else st(X, t - 2)


def events(P, srcs):
    """simulate the piston's state machine; returns the last period's events or None if P moves while busy"""
    state, ev = 0, []
    for t in range(T, 4 * T):
        pw = any(powered(P, X, src, o, t) for X, src, o in srcs)
        if P.st(t) and (state != 0 or pw): return None
        if P.moving(t): continue
        if state == 0 and pw: state = 1; ev.append((t, 'ext'))
        elif state == 1: state = 2
        elif state == 2 and not pw: state = 3; ev.append((t, 'ret'))
        elif state == 3: state = 0
    return [(t % T, k) for t, k in ev if t >= 3 * T]


def lane_ok(P, V, kind, fire, e, r):
    """P and V's contact cell share an X lane (rel = contact - P).  Returns None if they collide, else the set of P's
    move ticks that V itself must carry (P moving while touching V in the lane: V's glue takes it along, or V
    pushes it)."""
    base = (1 if kind == 'push' else -2) - (D(V, fire) - P.D(fire))
    rel = lambda t: base + D(V, t) - P.D(t)
    forced = set()
    for t in range(T, 2 * T):
        x = rel(t)
        if kind == 'push':
            if x < 1: return None
            if x == 1 and P.st(t):
                if st(V, t): forced.add(t % T)
                else: return None                        # P would shove V
            if x == 1 and st(V, t) and t % T != fire % T and not P.st(t): return None   # V drags the idle pusher
        else:
            if x > -1: return None
            if x == -1 and st(V, t):
                if P.st(t): forced.add(t % T)            # V pushes P along
                else: return None
    if kind == 'pull':
        for t in range(T + e, T + r):
            if rel(t) > -2 or (st(V, t) and rel(t) > -3): return None
    return forced


def carriers(P, tau, frozen):
    """bodies that can carry P at its move tau without dragging it at other ticks"""
    out = []
    for C in names:
        if not st(C, tau): continue
        k = D(C, tau) - P.D(tau)
        ok = True
        for t in range(T, 2 * T):
            if not st(C, t) or D(C, t) - P.D(t) != k: continue
            if P.st(t): continue                         # carried (by C or another body)
            if t % T in frozen[1:-1]: continue          # P immovable (not at its extension or finish tick)
            ok = False; break
        if ok: out.append(C)
    return out


def options():
    opts = {}   # (V, t) -> list of (label, kind, P start ticks, {move tick: carriers})
    for V in names:
        for t in range(T):
            if not start[V][t]: continue
            L = []
            cand = [('push', t, t + 2)] if not (RACE and st(V, t - 2)) else []
            cand += [('pull', t - 2, t)] + ([('pull', t - 3, t)] if HOLD else [])
            for kind, e, r in cand:
                e %= T
                fz = [(e + i) % T for i in range((r - (e if r >= e else e - T)) + 2)]   # extension .. end of retraction
                span = len(fz)
                for w in words_in(e + span, e + T - 1):
                    P = Piston(w)
                    car = {x % T: [C for C in carriers(P, x, fz) if NEAR is None or (V, C) in NEAR] for x in w}
                    if not all(car.values()): continue
                    srcs1 = [(X, s, o) for X in names if NEAR is None or (V, X) in NEAR for o in {D(X, x) - P.D(x) for x in range(T, 2 * T)} for s in ('rb', 'ob')
                             if powered(P, X, s, o, T + e)]
                    combos = [[a] for a in srcs1]
                    if span > 4:                              # held: a second source keeps it on, its departure releases it
                        hold = [(X, s, o) for X in names if NEAR is None or (V, X) in NEAR for o in {D(X, x) - P.D(x) for x in range(T, 2 * T)} for s in ('rb',)
                                if powered(P, X, s, o, T + r - 1)]
                        combos = [[a, b] for a in srcs1 for b in hold if a != b] + combos
                    for srcs in combos:
                        ev = events(P, srcs)
                        want = sorted([(e, 'ext'), (r % T, 'ret')])
                        if ev is None or sorted(ev) != want: continue
                        forced = lane_ok(P, V, kind, t, e, r if r >= e else r + T)
                        if forced is None: continue
                        car2 = {x: ([V] if V in cs else []) if x in forced else cs for x, cs in car.items()}
                        if not all(car2.values()): continue
                        label = f'{kind} ext {e} by ' + '+'.join(f'{s}:{X}@{o:+d}' for X, s, o in srcs)
                        L.append((label, kind, w, car2))
                        break
            opts[(V, t)] = L
    return opts


def assign(opts, budget=3.0):
    """returns (floor, status, solver, pick, riders) or None"""
    m = cp_model.CpModel()
    riders = {(C, x): [] for C in names for x in range(T) if start[C][x]}
    pick = {}
    for k, L in opts.items():
        ys = []
        for i, (label, kind, w, car) in enumerate(L):
            y = m.NewBoolVar(''); ys.append(y); pick[k, i] = y
            for x, cs in car.items():
                zs = []
                for C in cs:
                    z = m.NewBoolVar(''); zs.append(z); riders[(C, x)].append(z)
                m.Add(sum(zs) == y)
        m.AddExactlyOne(ys)
    mx = m.NewIntVar(0, 60, '')
    for v in riders.values(): m.Add(sum(v) <= mx)
    m.Minimize(mx)
    s = cp_model.CpSolver(); s.parameters.max_time_in_seconds = budget
    res = s.Solve(m)
    if res not in (cp_model.OPTIMAL, cp_model.FEASIBLE): return None
    return s.Value(mx), res == cp_model.OPTIMAL, s, pick, riders


def main():
    t0 = time.time()
    budget = float(sys.argv[sys.argv.index('--budget') + 1]) if '--budget' in sys.argv else 3.0
    skip = {sys.argv.index(k) + 1 for k in ('--budget', '--near') if k in sys.argv}
    args = [a for i, a in enumerate(sys.argv) if i and i not in skip and not a.startswith('-')]
    if '--bodies' in sys.argv:
        spec = sys.argv[sys.argv.index('--bodies') + 1]
        bodies = dict(e.split('=') for e in spec.split(','))
    else:
        bodies = rotations(args[0], [int(x) for x in args[1].split(',')])
    near = None
    if '--near' in sys.argv:        # shift differences helper - victim allowed (rotation mode), e.g. --near=-2,0,2
        ds = {int(v) % len(next(iter(bodies.values()))) for v in sys.argv[sys.argv.index('--near') + 1].split(',')}
        near = {(a, b) for a in bodies for b in bodies if (int(b) - int(a)) % len(bodies[a]) in ds}
    B = configure(bodies, '--hold' in sys.argv, '--race' in sys.argv, near)
    opts = options()
    bad = [k for k, L in opts.items() if not L]
    print(f'period {T} ticks, {len(names)} bodies, {M} moves each; options built in {time.time() - t0:.1f} s')
    if bad:
        print('no option for', bad); sys.exit(1)
    r = assign(opts, budget)
    if r is None:
        print('no assignment'); sys.exit(1)
    floor, opt, s, pick, riders = r
    print(f'rider floor {floor} ({"optimal" if opt else "feasible"}), {time.time() - t0:.1f} s')
    for n in names:
        print(f'  {n:>3}: {B[n].replace("w", ".")}  riders per move ' +
              ' '.join(f'{x}:{sum(s.Value(z) for z in riders[(n, x)])}' for x in range(T) if start[n][x]))
    if '-v' in sys.argv:
        for (V, t), L in sorted(opts.items()):
            for i, (label, kind, w, car) in enumerate(L):
                if s.Value(pick[(V, t), i]):
                    print(f'  move {V}@{t}: {label}; piston moves at {[x % T for x in w]}')


if __name__ == '__main__':
    main()
