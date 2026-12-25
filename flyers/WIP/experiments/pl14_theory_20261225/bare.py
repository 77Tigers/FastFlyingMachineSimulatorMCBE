"""Builds the loops of cycles.py without a front: bare.py LONGEST STEPS SECONDS [SEED] [MOST REACH PER SEGMENT]   The fourth move of each segment is a push by the next one, or a pull by any of the loop: every combination in turn, the least reach first."""
import sys, itertools, time, collections, json, random, rings, cycles as Y
from concurrent.futures import ThreadPoolExecutor
longest, steps, seconds, seed, most = int(sys.argv[1]), int(sys.argv[2]), float(sys.argv[3]), int(sys.argv[4]) if sys.argv[4:] else 1, float(sys.argv[5]) if sys.argv[5:] else 2.05; end = time.time() + seconds; rng = random.Random(seed)
loops = sorted(((t / n, c) for n in range(2, longest + 1) for c, t in Y.cycles(n).items() if t / n <= most and not any(c == c[:k] * (n // k) for k in range(1, n) if n % k == 0)), key=lambda x: (x[0], len(x[1])))
jobs = []
for r, c in loops:
    n = len(c); ways = []
    for i, v in enumerate(c):
        g = Y.by[v][c[(i + 1) % n]]; pushes = [k for k in range(1, 5) if f'push{k}' in g]; some = [('push', (i + 1) % n)] if len(pushes) == 4 else []
        for j, s in enumerate(c):
            if s != v and any(f'pull{k}' in Y.by[v].get(s, {}) and len(set(pushes) - {k}) >= 3 for k in range(1, 5)): some.append(('pull', j))
        ways.append(some)
    every = list(itertools.product(*ways)); rng.shuffle(every)
    for way in every[:12]:
        a = collections.Counter()
        for i, (k, s) in enumerate(way): a[i, 'push', (i + 1) % n] += 3; a[i, k, s] += 1
        jobs.append((r, c, way, '\n'.join(['word ' + w for w in c] + [f'arrow {v} {k} {s} {m}' for (v, k, s), m in sorted(a.items())]) + '\n'))
print(len(loops), 'loops,', len(jobs), 'graphs', flush=True)
def one(j):
    if time.time() > end: return None
    r, c, way, text = jobs[j]; l, f = rings.build(text, f'bare{longest}_{j}', steps, seed); return (sum(l) / len(l), j, l) if isinstance(l, list) else (99, j, l[-90:].strip())
with ThreadPoolExecutor(2) as pool: got = [g for g in pool.map(one, range(len(jobs))) if g]
bad = [g for g in got if g[0] == 99]; print(len(got), 'tried,', len(bad), 'not built', collections.Counter(g[2] for g in bad).most_common(2)); best = {}
for m, j, l in sorted(got):
    r, c, way, _ = jobs[j]
    if m < 99 and best.setdefault(c, j) == j and len(best) <= 20: print(f'{m:.2f}', l, f'reach {r:.2f}', ' <- '.join(map(Y.name, c)), 'fourth:', ' '.join(f'{k[2]}{s}' for k, s in way), f'#{j}')
