"""How far does a chain of arrows drift? For mmmmww at 12 ticks, per move (1 to 4) of the victim and per kind: how many ticks later the source starts, and how far ahead of the source its victim is, once both are
counted from their own start and the drift of the whole flyer (4 blocks per 12 ticks) is taken out. A loop closes in time when the ticks add up to 12 L, and what the aheads add up to is what its segments have to reach together."""
import json, os, subprocess, sys, collections, itertools
from fractions import Fraction as F
exe = os.path.abspath(sys.argv[1]); d = json.loads(subprocess.run([exe, 'options', '4', '12', '1', *sys.argv[2:]], capture_output=True, text=True).stdout)
W = d['words']; start = [next(t for t in range(12) if w[t] == 'm' and w[t - 2] == '.' and w[t - 1] == '.') for w in W]; go = lambda w, t: W[w][t % 12] == 'm'
rows = collections.defaultdict(set)
def made(w, t0, t): return sum(go(w, u) for u in range(t0, t))
for o in d['options']:
    x, y, t = o['x'], o['y'], o['t']; slot = ((t - start[y]) % 12) // 2 + 1; later = (start[x] - start[y]) % 12
    # `ahead`: y's contact against x's holding block at tick t. Where are they at the start of a common clock? Take out what each has made of its own cycle since its start.
    sy = (t - start[y]) % 12; my = slot - 1; sx = (t - start[x]) % 12; mx = made(x, start[x] if start[x] <= t else start[x] - 12, t) if sx else 0
    # position at own start, moved to the same clock at the mean speed (1/3 block per tick)
    rel = F(o['ahead']) - (my - F(sy, 3)) + (mx - F(sx, 3))
    rows[o['kind'], slot, later].add(rel)
for k in sorted(rows): print(k[0], 'of move', k[1], 'by one', k[2], 'ticks later: victim ahead', ' or '.join(str(round(float(r), 2)) for r in sorted(rows[k])))
