"""Slot-level timing check with pooled hoppers: pistons may fire several times per cycle.

usage: python tools/pool_slots.py WORD SHIFT,SHIFT,.. --pistons P [--sticky K] [--reps R] [--stretch] [--budget S] [-v]
       --stretch: a piston changes carrier only at a fire (rides one body between two fires)
       --carriers K: each piston rides at most K bodies, each always at the same relative offset (one contact)
       --hops: then minimise mid-stretch carrier changes (soft version of --stretch)
       WORD: one cycle of the body word over m / w (one letter per slot = 2 rt), e.g. mmmmwwmmmmwww (8 moves in
       13 slots = 40/13 bps); bodies are rotations of it by the shifts (a shift may repeat).  The model cycle is
       R copies of WORD (default 2: 26 slots), so a piston may fire 2 times in one copy and 3 in the next.
       --pistons: number of pistons; --sticky: how many of them are sticky (pullers; default: free choice).

Why: a piston is frozen 2 slots per fire (extend, retract) and otherwise moves with the flyer, carried by moving
bodies (one ride per slot it is not frozen or idle).  It must advance as far as the flyer, so in an S-slot cycle
with A moves per body it rides A slots and fires at most (S - A) / 2 times: at 40/13 (A = 16 of S = 26) 5 times,
so pistons per body >= 16 / 5 = 3.2 - but only if no piston is ever idle.  bank/pl15/mixed_screw_pl15 (3.333)
meets its bound (4) with zero idle hoppers that ride whichever body moves.  This model asks whether a cycle
exists with P pistons for the given bodies and how flat the riders are.

Model (slot rules of tools/slot_closure.py, without power and cell geometry):
  - every body move (V, t) is made by exactly one fire: a push fired at t, or a pull by a sticky fired at t-1
    (extends at t-1, retracts at t);
  - a fire at f freezes the piston in f and f+1; in every other slot the piston rides exactly one body that moves
    then, or is idle; over the cycle it rides exactly A slots (advances with the flyer);
  - race rule: a push at t on a victim that also moved at t-1 needs the pusher riding that victim at t-1 (as in
    bank/pl15/mixed_screw_pl15; otherwise the move right after a move is a pull);
  - the body carrying a piston into its fire slot f (ride at f-1) rests at f, unless it is that push's victim;
  - no back-to-back fires (fire at f and again at f+2): the second victim's contact would have to sit in the
    piston's front cell while the first fire still holds it (arm / first victim); --double allows it anyway;
  - lanes: when a piston fires at the same victim more than once in the cycle, its position relative to that
    victim is the same each time (one contact per victim and piston).
CP-SAT minimises the largest riders of one body in one moving slot (riders = pistons it carries then); body load
>= cells + riders.  Average riders = P / N exactly when nothing idles.
"""
import sys, time, collections
STRETCH = HOPS = False
DOUBLE = False   # --double: allow back-to-back fires (geometrically impossible, see the model notes)
CARRIERS = 0
from ortools.sat.python import cp_model


def solve(word, shifts, P, sticky=None, reps=2, budget=4.5, verbose=False):
    T0 = time.time()
    w1 = [1 if c == 'm' else 0 for c in word]
    S1 = len(w1); S = S1 * reps; A = sum(w1) * reps
    N = len(shifts)
    W = [[w1[(t - s) % S1] for t in range(S)] for s in shifts]          # body words over the model cycle
    pos = [[sum(W[b][:t]) for t in range(S)] for b in range(N)]          # body displacement at slot start
    m = cp_model.CpModel()
    # fires: x[j, f, b, k] k = 0 push (b moves at f), 1 pull (b moves at f+1)
    x = {}
    for j in range(P):
        for f in range(S):
            for b in range(N):
                if W[b][f]:
                    x[j, f, b, 0] = m.NewBoolVar('')
                if W[b][(f + 1) % S]:
                    x[j, f, b, 1] = m.NewBoolVar('')
    stk = [m.NewBoolVar(f'sticky{j}') for j in range(P)]
    for (j, f, b, k), v in x.items():
        m.AddImplication(v, stk[j] if k else stk[j].Not())
    if sticky is not None: m.Add(sum(stk) == sticky)
    for j in range(P - 1): m.Add(stk[j] >= stk[j + 1])                   # symmetry: stickies first
    # every move made once
    for b in range(N):
        for t in range(S):
            if W[b][t]:
                m.AddExactlyOne([v for (j, f, bb, k), v in x.items() if bb == b and ((k == 0 and f == t) or (k == 1 and (f + 1) % S == t))])
    fire = {(j, f): sum(v for (jj, ff, b, k), v in x.items() if jj == j and ff == f) for j in range(P) for f in range(S)}
    fb = {}
    for j in range(P):
        for f in range(S):
            fb[j, f] = m.NewBoolVar(''); m.Add(fb[j, f] == fire[j, f])
    # rides
    r = {}
    for j in range(P):
        for t in range(S):
            for b in range(N):
                if W[b][t]: r[j, t, b] = m.NewBoolVar('')
        for t in range(S):
            frozen = [fb[j, t], fb[j, (t - 1) % S]]
            m.Add(sum(frozen) <= 1)
            # no back-to-back fires: a second victim would have to sit in front of the piston (in the cell its
            # arm or the first victim's contact holds) while the first fire is still going on
            if not DOUBLE: m.Add(fb[j, t] + fb[j, (t + 2) % S] <= 1)
            m.Add(sum(r[j, t, b] for b in range(N) if W[b][t]) + sum(frozen) <= 1)
        m.Add(sum(r[j, t, b] for t in range(S) for b in range(N) if W[b][t]) == A)
        # the carrier into the fire slot rests then, unless it is the push's own victim (race push: a push right
        # after the victim's move needs the pusher riding the victim, as in bank/pl15/mixed_screw_pl15)
        for f in range(S):
            for b in range(N):
                if W[b][(f - 1) % S] and W[b][f]:
                    m.Add(x[j, f, b, 0] >= fb[j, f] + r[j, (f - 1) % S, b] - 1)
                    m.AddImplication(x[j, f, b, 0], r[j, (f - 1) % S, b])
        # lanes: equal relative position at every fire on the same victim
        Pp = [sum(r[j, u, b] for u in range(t) for b in range(N) if W[b][u]) for t in range(S)]
        for b in range(N):
            fs = [(f, k, v) for (jj, f, bb, k), v in x.items() if jj == j and bb == b]
            for (f1, k1, v1), (f2, k2, v2) in [(p, q) for i, p in enumerate(fs) for q in fs[i + 1:]]:
                if k1 != k2: continue
                both = m.NewBoolVar(''); m.AddBoolAnd([v1, v2]).OnlyEnforceIf(both); m.AddBoolOr([v1.Not(), v2.Not()]).OnlyEnforceIf(both)
                m.Add(Pp[f1] - Pp[f2] == pos[b][f1] - pos[b][f2]).OnlyEnforceIf(both)
    # --stretch: between two fires a piston rides one body only (it changes carrier only at a fire, like most
    # hoppers of bank/pl15/mixed_screw_pl15: fewer contacts, simpler lanes)
    hops = []
    for j in range(P):
        for t in range(S):
            for b in range(N):
                for b2 in range(N):
                    if b != b2 and (j, t, b) in r and (j, (t + 1) % S, b2) in r:
                        if STRETCH: m.AddBoolOr([r[j, t, b].Not(), r[j, (t + 1) % S, b2].Not()])
                        elif HOPS:
                            h = m.NewBoolVar(''); m.Add(h >= r[j, t, b] + r[j, (t + 1) % S, b2] - 1); hops.append(h)
    # --carriers K: each piston rides at most K bodies, each at one relative offset (one contact per piston and
    # carrier, as for a hopper that returns to the same pickup)
    if CARRIERS:
        for j in range(P):
            Pp = [sum(r[j, u, b] for u in range(t) for b in range(N) if W[b][u]) for t in range(S)]
            used = []
            for b in range(N):
                o = m.NewIntVar(-2 * S, 2 * S, ''); u = m.NewBoolVar(''); used.append(u)
                for t in range(S):
                    if (j, t, b) in r:
                        m.Add(Pp[t] - pos[b][t] == o).OnlyEnforceIf(r[j, t, b]); m.AddImplication(r[j, t, b], u)
            m.Add(sum(used) <= CARRIERS)
    # symmetry: pistons ordered by number of fires
    nf = [sum(fb[j, f] for f in range(S)) for j in range(P)]
    L = m.NewIntVar(0, P, 'L')
    rid = {}
    for b in range(N):
        for t in range(S):
            if W[b][t]:
                rid[b, t] = sum(r[j, t, b] for j in range(P)); m.Add(rid[b, t] <= L)
    m.Minimize(L * 1000 + sum(hops) if hops else L)
    s = cp_model.CpSolver(); s.parameters.max_time_in_seconds = max(0.2, budget - (time.time() - T0)); s.parameters.num_workers = 8
    st = s.Solve(m)
    name = s.StatusName(st)
    print(f'{word} x{reps} shifts {shifts} pistons {P}: {name}', f'max riders {s.Value(L)}' if st in (cp_model.OPTIMAL, cp_model.FEASIBLE) else '',
          f'bound {s.BestObjectiveBound():.0f}' if st in (cp_model.OPTIMAL, cp_model.FEASIBLE) else '', f'{time.time() - T0:.1f}s', flush=True)
    if st not in (cp_model.OPTIMAL, cp_model.FEASIBLE): return None
    out = []
    for j in range(P):
        row = []
        for t in range(S):
            tok = '..'
            for b in range(N):
                if (j, t, b) in r and s.Value(r[j, t, b]): tok = f'r{b}'
            for b in range(N):
                for k in (0, 1):
                    if (j, t, b, k) in x and s.Value(x[j, t, b, k]): tok = ('P' if k == 0 else 'S') + str(b)
                    if (j, (t - 1) % S, b, k) in x and s.Value(x[j, (t - 1) % S, b, k]): tok = '--'
            row.append(tok)
        out.append(row)
    if verbose:
        for b in range(N): print(f'  body {b} ' + ' '.join(' m' if W[b][t] else ' .' for t in range(S)))
        for b in range(N): print(f'  rid  {b} ' + ' '.join(f'{s.Value(rid[b, t]):2d}' if W[b][t] else '  ' for t in range(S)))
        for j, row in enumerate(out): print(f'  pist {j:2d}{"s" if s.Value(stk[j]) else " "}' + ' '.join(row[1:] and row))
        idle = sum(tok == '..' for row in out for tok in row)
        con = set()
        for j, row in enumerate(out):
            d = 0
            for t, tok in enumerate(row):
                if tok[0] == 'r': con.add((j, int(tok[1:]), d - pos[int(tok[1:])][t])); d += 1
        print('  contacts (piston, carrier, relative offset):', len(con), 'per body', sorted(collections.Counter(c[1] for c in con).items()))
        print('  mid-stretch carrier changes', sum(1 for row in out for a_, b_ in zip(row, row[1:] + row[:1]) if a_[0] == 'r' and b_[0] == 'r' and a_ != b_))
        print(f'  idle piston-slots {idle}, fires per piston', collections.Counter(sum(tok[0] in 'PS' for tok in row) for row in out))
    return out


if __name__ == '__main__':
    a = sys.argv[1:]
    opt = lambda k, d=None: a[a.index(k) + 1] if k in a else d
    DOUBLE = '--double' in a; STRETCH = '--stretch' in a; HOPS = '--hops' in a; CARRIERS = int(opt('--carriers', 0))
    word = a[0]; shifts = [int(v) for v in a[1].split(',')]
    solve(word, shifts, int(opt('--pistons')), None if opt('--sticky') is None else int(opt('--sticky')),
          int(opt('--reps', 2)), float(opt('--budget', 4.5)), '-v' in a)
