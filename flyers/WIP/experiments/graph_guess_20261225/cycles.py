"""Which loops of pushes have to reach least per segment, with any mix of mmmmww, mmmwmw and mmwmmw on even ticks? cycles.py [MOVES] [LONGEST]   A step counts if the partner can make at least MOVES (3) of the four moves as pushes. Reach of a loop = the sum
of the steps, contact less glue at one clock: exact, no speed correction needed around a closed loop; per step the way in which the partner's glue is furthest back is what counts (min), max the furthest forward."""
import sys, itertools, collections
import feats as F
need = int(sys.argv[1]) if sys.argv[1:] else 3; longest = int(sys.argv[2]) if sys.argv[2:] else 5
step = {}
for v in F.WORDS:
    for s in F.WORDS:
        by = collections.defaultdict(list)
        for t, k, con, ticks in F.OPT[v, s]:
            if k == 'push': xs = [x for _, b in ticks for w, x in b if w == 's']; by[t].append((con - max(xs), con - min(xs)))
        if len(by) >= need: step[v, s] = sum(sorted(min(a for a, _ in o) for o in by.values())[:4]) / len(by), len(by), {F.slots(v)[t]: sorted(set(o)) for t, o in by.items()}
print(len(step), 'pairs with', need, 'pushes or more'); seen = {}
for (v, s), (m, n, o) in step.items():
    if F.NAMES[v][1] == '0': print(f'{F.NAMES[v]} by {F.NAMES[s]}: {n} moves, step {m:.2f}', o)
def go(path, total):
    last = path[-1]
    for s in F.WORDS:
        if (last, s) in step:
            if s == path[0]:
                c = min(tuple(F.NAMES[F.turned(w, k)] for w in path[i:] + path[:i]) for i in range(len(path)) for k in range(0, 12, 2)); seen[c] = min(seen.get(c, 99), total + step[last, s][0])
            elif len(path) < longest and s not in path: go(path + [s], total + step[last, s][0])
for w in F.WORDS: go([w], 0)
print(len(seen), 'loops')
for c, t in sorted(seen.items(), key=lambda x: x[1] / len(x[0]))[:40]: print(f'{t / len(c):.2f} per segment, {t:.2f}', ' '.join(c))
