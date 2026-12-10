"""Slot plan for the front engine with carry *segments* (tools/carry_table.py covers, 2-3 segments per piston):
pick per move a push (fired t, victim rested at t-1) or a pull (fired t-1), per piston one exact segment cover,
minimise the max riders of a body in a move slot, then the number of segments.  Exhaustive (small)."""
import itertools, sys
WORDS = dict(A='wmwmmm', B='mmmwmw', C='mwmwmm', D='wmmmwm')
# exact covers from carry_table.py (fire slot -> list of covers, each a list of (carrier, slots))
COV = {0: [[('A', (3, 4, 5)), ('B', (2,))], [('A', (3, 4, 5)), ('C', (2,))], [('B', (4,)), ('D', (2, 3)), ('D', (5,))]],
       1: [[('C', (4, 5, 0)), ('D', (3,))]],
       2: [[('A', (1,)), ('C', (4, 5, 0))]],
       3: [[('A', (5,)), ('B', (0, 1, 2))], [('B', (0, 1, 2)), ('D', (5,))], [('A', (1,)), ('C', (2,)), ('C', (5, 0))]],
       4: [[('C', (0,)), ('D', (1, 2, 3))]],
       5: [[('B', (4,)), ('D', (1, 2, 3))]]}
moves = []
for b, w in WORDS.items():
    for t in range(6):
        if w[t] != 'm': continue
        opts = [('pull', (t - 1) % 6)]
        if w[(t - 1) % 6] == 'w': opts.append(('push', t))
        moves.append((b, t, opts))
best = None
for choice in itertools.product(*[m[2] for m in moves]):
    fires = [c[1] for c in choice]
    for covs in itertools.product(*[range(len(COV[f])) for f in fires]):
        R = {}
        nseg = 0
        for f, ci in zip(fires, covs):
            for car, sl in COV[f][ci]:
                nseg += 1
                for s in sl: R[(car, s)] = R.get((car, s), 0) + 1
        sc = (max(R.values()), nseg)
        if best is None or sc < best[0]: best = (sc, choice, covs, R)
sc, choice, covs, R = best
print('max riders', sc[0], 'segments', sc[1])
for (b, t, _), c, ci in zip(moves, choice, covs): print(f'  {b}@{t}: {c[0]} fired {c[1]}  cover {COV[c[1]][ci]}')
for b in WORDS: print(' ', b, {s: R.get((b, s), 0) for s in range(6) if WORDS[b][s] == 'm'})
