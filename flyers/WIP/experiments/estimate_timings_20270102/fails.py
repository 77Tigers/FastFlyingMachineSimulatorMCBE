"""For which graphs that were built does the estimate find no timing, and how long does it take? fails.py EXE LOG.. (fit timings only)"""
import collections, os, sys, time
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), *4 * ['..']); sys.path.append(os.path.join(ROOT, 'tools')); import graphs
import judge
exe = os.path.abspath(sys.argv[1]); C = collections.defaultdict(lambda: [0, 0, 0, 0, 0]); why = collections.Counter()
rows = [r for r, y in judge.read(sys.argv[2:])]
from concurrent.futures import ThreadPoolExecutor
def one(r): t = time.time(); return r, graphs.estimate(exe, graphs.parse(r['text'])), time.time() - t
with ThreadPoolExecutor(3) as pool:
    for r, s, sec in pool.map(one, rows):
        c = C[r['name']]; c[0] += 1; bad = 'text' not in s['timing']; c[1] += bad; c[2] = max(c[2], sec); c[3] += sec; c[4] += not bad and len(s['timing']['fires']) < r['moves'] * r['size']
        if bad: why[s['timing']['reason']] += 1
for n, c in sorted(C.items()): print(f'{n:8} {c[0]:3} graphs, {c[1]:2} without timing, {c[4]:2} with fewer pistons than moves, {c[3] / c[0]:.2f} s each, at most {c[2]:.1f}')
print(dict(why))
