"""Which timings let two twins A and B swap roles? The coin is for two stickies that F and its twin drag along at tick 0, T is anything else (it has a twin too): swap4.py CYCLE JOBS [step]
In the outcome looked at the sticky of A wins: it pulls the first move of A, that of B is dragged and pulls the second one of B. A pusher each makes the other moves. Each of them has a mirror image that starts the same."""
import sys, itertools, collections
from concurrent.futures import ThreadPoolExecutor
import fit
c, jobs = int(sys.argv[1]), int(sys.argv[2]); step = int(sys.argv[3]) if len(sys.argv) > 3 else 2
word = lambda w: ''.join('m' if t in w else '.' for t in range(c))
def lives(half, kind, f, t, v):
    out = {}
    for one in fit.ask(c, [word((0, f)), word(t), word(v)], [0, 1, 2], [f'{half}:{kind}:0:2+0+1'], 3, 1, 300, 0):
        start = {a for u, a, b in one.one[0] if u == 0}
        if len(start) == 1: out[one.key] = (next(iter(start)), next(iter(one.made))[1], bool(one.over))
    return list(out.values())
late = range(step + 2, c - 2, step); fs = list(late) + [c - 2]
keys = [(half, kind, f, t, v) for f in fs for t in itertools.combinations(range(0, c, step), 2) for v in [(2, a) for a in late if a >= 4] + list(itertools.combinations(late, 2)) for half, kind in (('L' if v[0] == 2 else 'R', 'pull'), ('L', 'push'))]
print(len(keys), 'questions', flush=True)
with ThreadPoolExecutor(jobs) as pool: known = dict(zip(keys, pool.map(lambda k: lives(*k), keys)))
good = 0
for f in fs:
    for t in itertools.combinations(range(0, c, step), 2):
        for a in [(2, a) for a in late if a >= 4]:
            for b in itertools.combinations(late, 2):
                ways = []
                for s1, s2 in itertools.product(known['L', 'pull', f, t, a], known['R', 'pull', f, t, b]):
                    if s1[0] != s2[0] or not (s1[2] and s2[2]) or s1[1] != a[0] or s2[1] != b[1]: continue
                    ways += [(s1, s2, x, y) for x in known['L', 'push', f, t, a] for y in known['L', 'push', f, t, b] if x[0] == y[0] and x[1] == a[1] and y[1] == b[0]]
                if ways: good += 1; print('F', (0, f), 'T', t, 'A', a, 'B', b, len(ways), ways[0], flush=True)
print(good, 'timings')
