"""Rigid-piston schedule check at TICK level (1 tick = 1 rt), for periods of any length, odd ones included.

Bodies are given by tick words: WORD has one letter per tick of the period, 'm' = the body starts a +1 move at
that tick (it is moving at that tick and the next, so no two 'm' may be adjacent, cyclically).  Bodies are the
rotations of one WORD (SHIFT r delays it by r ticks), or explicit NAME=WORD entries.

A piston is rigid on a host H (it moves with H).  It is powered at tick t by
  rb:X  a redstone block on body X at relative offset o:  X not moving at t (it did not start a move at t-1),
        H not moving at t, and d_X(t) - d_H(t) = o;
  ob:X  an observer on X that pulses at t because X started a move at t-2 (finished at t-1), with the same offset
        rule.
Its state machine is the simulator's (src/sim.rs): state 0 + powered -> extend (state 1); 1 -> 2; 2 + unpowered ->
retract (state 3); 3 -> 0.  So a sticky held extended past t+2 retracts one tick after its redstone block starts
moving: the odd-tick release.  H must not start a move while the piston is not retracted and idle.
A push is the extension at t of a pusher whose victim V starts its move at t (V at offset c = d_V - d_H); a pull
is the retraction at t of a sticky whose victim starts its move at t.  Every extension (pusher) or retraction
(sticky) of a piston must be such a move, all at one offset c.  Race rule (as tools/slot_closure.py): no push at t
on a victim that started a move at t-2.  Lanes (off with --nolanes): each piston and its victim's contact cell share an
X lane; the contact may never hit, shove or drag the piston (see lane_ok).  The chosen pistons cover every move exactly once; CP-SAT minimises the
most pistons on one body.  Slot level geometry only: no cells, no glue, no contacts.

With --pairs a piston may have two sources (power = OR): e.g. one turns a sticky on, the other holds it and
releases it on an odd tick.  Pistons with two sources cost a little more in the objective.

usage: python tools/rigid_ticks.py WORD SHIFT,SHIFT,..   [--pairs] [--budget S] [-v]
       python tools/rigid_ticks.py --bodies A=WORD,B=WORD,..   [--pairs] [--budget S] [-v]
example (3.333 tower ring in ticks, period 12): python tools/rigid_ticks.py m.m.m.m..... 0,2,4,6,8,10
         (a '.' is read as 'w')
"""
import itertools, sys
from ortools.sat.python import cp_model

args = [a for a in sys.argv[1:] if not a.startswith('-')]
budget = float(sys.argv[sys.argv.index('--budget') + 1]) if '--budget' in sys.argv else 4.0
if '--bodies' in sys.argv:
    spec = sys.argv[sys.argv.index('--bodies') + 1]
    B = {k: v.replace('.', 'w') for k, v in (e.split('=') for e in spec.split(','))}
else:
    word, shifts = args[0].replace('.', 'w'), [int(s) for s in args[1].split(',')]
    B = {str(r): ''.join(word[(t - r) % len(word)] for t in range(len(word))) for r in shifts}
T = len(next(iter(B.values())))
assert all(len(w) == T for w in B.values()), 'all words need the same length'
for n, w in B.items():
    assert all(not (w[t] == 'm' and w[(t + 1) % T] == 'm') for t in range(T)), f'{n}: adjacent moves'
names = list(B)
start = {n: [B[n][t % T] == 'm' for t in range(T)] for n in names}
def st(n, t): return start[n][t % T]
def moving(n, t): return st(n, t - 1)                    # started at t-1: moving during t
def D(n, t): return sum(start[n][:t % T]) + (t // T) * sum(start[n])   # moves started before t (t >= 0)

W = 4  # periods simulated after one warm-up period
def powered(H, X, src, o, t):
    if moving(H, t) or D(X, t) - D(H, t) != o: return False
    return not moving(X, t) if src == 'rb' else st(X, t - 2)

def simulate(H, srcs):
    """power (OR of srcs = [(X, src, o)]) + state machine of one piston; returns (events [(tick, 'ext'|'ret')], ok)
    over the last simulated period"""
    state, ev, ok = 0, [], True
    for t in range(T, T * (W + 1)):
        pw = any(powered(H, X, src, o, t) for X, src, o in srcs)
        if st(H, t) and (state != 0 or pw):
            ok = False                                     # host moves while the piston is busy or firing
        if moving(H, t):
            continue                                       # a moving piston does nothing
        if state == 0 and pw: state = 1; ev.append((t, 'ext'))
        elif state == 1: state = 2
        elif state == 2 and not pw: state = 3; ev.append((t, 'ret'))
        elif state == 3: state = 0
    if not ev: return None
    last = [(t % T, k) for t, k in ev if t >= T * W]
    prev = [(t % T, k) for t, k in ev if T * (W - 1) <= t < T * W]
    if sorted(last) != sorted(prev): ok = False           # not periodic
    return [(t, k) for t, k in ev if t >= T * W], ok

pairs = '--pairs' in sys.argv
lanes = '--nolanes' not in sys.argv

def lane_ok(H, V, kind, fires, ev):
    """The piston and its victim's contact cell share one X lane.  rel(t) = contact - piston (settled positions).
    push: contact = V's cell in front of the pusher, rel = 1 at the fire; always rel >= 1; while rel == 1 neither
    H may move (it would shove V) nor V be moved by another piston (its glue drags the idle pusher).
    pull: contact = V's cell two behind the sticky at the retraction, rel = -2 then -1; always rel <= -1; V must
    not move while rel == -1 (it would hit or drag the sticky); the arm cell (rel -1) must be free from the
    extension to the retraction."""
    t0 = fires[0]
    base = (1 if kind == 'push' else -2) - (D(V, t0) - D(H, t0))
    rel = lambda t: base + D(V, t) - D(H, t)
    fset = {t % T for t in fires}
    exts = [t % T for t, e in ev if e == 'ext']
    for t in range(T, 2 * T):
        r = rel(t)
        if kind == 'push':
            if r < 1 or (r == 1 and st(H, t)) or (r == 1 and st(V, t) and t % T not in fset): return False
        else:
            if r > -1 or (r == -1 and st(V, t)): return False
    if kind == 'pull':
        for e in exts:
            ret = next(t for t in range(e + 2, e + 2 * T) if (t % T) in fset)
            for t in range(e, ret):
                if rel(t) > -2 or (st(V, t) and rel(t) > -3): return False
    return True
pist = []  # (H, V, kind, power, o, covered moves)
for H in names:
    single = [(X, src, o) for X in names if X != H for o in sorted({D(X, t) - D(H, t) for t in range(T, 2 * T)})
              for src in ('rb', 'ob') if any(powered(H, X, src, o, t) for t in range(T, 2 * T))]
    combos = [[a] for a in single] + ([[a, b] for a, b in itertools.combinations(single, 2)] if pairs else [])
    for srcs in combos:
        r = simulate(H, srcs)
        if not r or not r[1]: continue
        ev = r[0]
        label = '+'.join(f'{q}:{x}@{oo:+d}' for x, q, oo in srcs)
        for V in names:
            if V == H: continue
            for kind, k in (('push', 'ext'), ('pull', 'ret')):
                fires = [t for t, e in ev if e == k]
                if not fires: continue
                if any(not st(V, t) or moving(V, t) for t in fires): continue
                if kind == 'push' and any(st(V, t - 2) for t in fires): continue
                if len({D(V, t) - D(H, t) for t in fires}) != 1: continue
                if lanes and not lane_ok(H, V, kind, fires, ev): continue
                pist.append((H, V, kind, label, len(srcs), tuple(sorted({(V, t % T) for t in fires}))))
moves = [(V, t) for V in names for t in range(T) if start[V][t]]
bad = [k for k in moves if not any(k in p[5] for p in pist)]
if bad:
    print('no option for', bad); sys.exit(1)
m = cp_model.CpModel()
y = [m.NewBoolVar('') for _ in pist]
for k in moves: m.Add(sum(y[i] for i, p in enumerate(pist) if k in p[5]) == 1)
mx = m.NewIntVar(0, 50, '')
for H in names: m.Add(sum(y[i] for i, p in enumerate(pist) if p[0] == H) <= mx)
m.Minimize(mx * 1000 + sum(y) * 10 + sum(y[i] * (p[4] - 1) for i, p in enumerate(pist)))
s = cp_model.CpSolver(); s.parameters.max_time_in_seconds = budget
res = s.Solve(m)
if res not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
    print('no solution', s.StatusName(res)); sys.exit(1)
used = [p for i, p in enumerate(pist) if s.Value(y[i])]
print(f'period {T} ticks  bodies {len(names)}  moves {len(moves)}  max pistons per host {s.Value(mx)}  '
      f'pistons {len(used)}  ({"optimal" if res == cp_model.OPTIMAL else "feasible"})')
for n in names:
    print(f'  {n:>3}: {B[n].replace("w", ".")}  hosts {sum(1 for p in used if p[0] == n)}')
if '-v' in sys.argv:
    for p in sorted(used):
        print(f'  host {p[0]:>3} {p[2]:4} victim {p[1]:>3} power {p[3]:22} moves at {[t for _, t in p[5]]}')
