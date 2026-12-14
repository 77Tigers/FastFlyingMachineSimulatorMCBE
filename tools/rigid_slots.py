"""Rigid-piston slot check for body words of any period S (a piston is fixed on its host, which rests at f and f+1).
Bodies are rotations of one WORD (m = moves +1 in that slot); SHIFT r delays the word by r slots.
A piston = (host H, victim V, push|pull, front offset c = d_V - d_H, power source X by rb or ob).  It fires at every
slot where its power is on: rb:X -> slots where d_X - d_H = o (one offset o); ob:X -> slots where X moved one slot
before and d_X - d_H = o.  Every such slot must be a clean fire: H rests at f and f+1, V sits at offset c, V moves at
f (push, and V did not move at f-1: race rule) or at f+1 (pull); power never on at two consecutive slots.
The fires cover every move exactly once.  Minimises the largest number of pistons hosted by one body.
usage: python tools/rigid_slots.py WORD SHIFT,SHIFT,... [--budget S] [-v]"""
import sys
from ortools.sat.python import cp_model
word, shifts = sys.argv[1], [int(s) for s in sys.argv[2].split(',')]
budget = float(sys.argv[sys.argv.index('--budget') + 1]) if '--budget' in sys.argv else 4.0
S = len(word)
W = {r: ''.join(word[(t - r) % S] for t in range(S)) for r in shifts}
mv = {r: [W[r][t] == 'm' for t in range(S)] for r in shifts}
D = {r: [sum(mv[r][:t]) for t in range(S)] for r in shifts}
def off(a, b, t): return D[a][t % S] - D[b][t % S]
pist = []          # (H, V, kind, c, src, fires, moves covered)
for H in shifts:
    for X in shifts:
        if X == H: continue
        for o in set(off(X, H, t) for t in range(S)):
            for src in ('rb', 'ob'):
                P = [t for t in range(S) if off(X, H, t) == o and (src == 'rb' or mv[X][(t - 1) % S])]
                if not P or any((t + 1) % S in P for t in P): continue
                if not all(not mv[H][f] and not mv[H][(f + 1) % S] for f in P): continue
                for V in shifts:
                    if V == H: continue
                    for kind in ('push', 'pull'):
                        cs = {off(V, H, f) for f in P}
                        if len(cs) != 1: continue
                        if kind == 'push': cov = [(V, f) for f in P if mv[V][f] and not mv[V][(f - 1) % S]]
                        else: cov = [(V, (f + 1) % S) for f in P if mv[V][(f + 1) % S]]
                        if len(cov) == len(P): pist.append((H, V, kind, cs.pop(), f'{src}:{X}', tuple(P), tuple(cov)))
moves = [(V, t) for V in shifts for t in range(S) if mv[V][t]]
bad = [k for k in moves if not any(k in p[6] for p in pist)]
if bad: print('no option for', bad); sys.exit(1)
m = cp_model.CpModel()
y = [m.NewBoolVar('') for _ in pist]
for k in moves: m.Add(sum(y[i] for i, p in enumerate(pist) if k in p[6]) == 1)
mx = m.NewIntVar(0, 50, '')
for H in shifts: m.Add(sum(y[i] for i, p in enumerate(pist) if p[0] == H) <= mx)
m.Minimize(mx * 1000 + sum(y))
s = cp_model.CpSolver(); s.parameters.max_time_in_seconds = budget
st = s.Solve(m)
if st not in (cp_model.OPTIMAL, cp_model.FEASIBLE): print('no solution', s.StatusName(st)); sys.exit(1)
used = [p for i, p in enumerate(pist) if s.Value(y[i])]
print(f'word {word}  bodies {shifts}  max pistons per host {s.Value(mx)}  pistons {len(used)}  moves {len(moves)}'
      f'  ({"optimal" if st == cp_model.OPTIMAL else "feasible"})')
for r in shifts: print(f'  body {r:2}: {W[r]}  hosts {sum(1 for p in used if p[0] == r)}')
if '-v' in sys.argv:
    for p in sorted(used): print(f'  host {p[0]:2} {p[2]:4} victim {p[1]:2} offset {p[3]:+d} {p[4]:6} fires {p[5]} moves {p[6]}')
