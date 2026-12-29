"""Is the back the whole difficulty? half.py EXE GRAPH BACK_COUNT SEEDS FACTORS: the back (the segments below BACK_COUNT) of the good flyer is taken out and built again while the rest is there, the same with the front, and new builds. As light again, and the middle level."""
import os, statistics as st, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
import compare, graphs, next_step
exe, n, back, seeds, factors = os.path.abspath(sys.argv[1]), sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), [float(f) for f in sys.argv[5].split(',')]
words = [l for l in open(compare.timing(n)) if l.startswith('word')]; usual = 4_000_000 / (40 + sum(w.count('1') for w in words)); good = next_step.level(graphs.look(exe, compare.bank(n))[1]); size = len(words)
def one(job):
    out, k, f = job; env = dict(os.environ, SPOT='1000'); more = []
    if out: more = ['--from', compare.bank(n)]; env.update(BREAK='1', BREAK_SEG=','.join(map(str, out)), HEAT='0.1')
    l = graphs.loads_in(subprocess.run([exe, 'build', '--timing', compare.timing(n), '--steps', str(int(f * usual)), '--seed', str(k), *more], capture_output=True, text=True, env=env).stdout); return next_step.level(l) if l else 99
print(n, f'{good:.2f}')
for f in factors:
    for name, out in (('front out', range(back, size)), ('back out', range(back)), ('from nothing', None)):
        with ThreadPoolExecutor(2) as pool: v = list(pool.map(one, [(out, k, f) for k in range(1, seeds + 1)]))
        print(f'  {f:g} x: {name:13} as light {sum(x <= good + 1e-6 for x in v)}/{seeds}, middle {st.median(v):.2f}, best {min(v):.2f}', flush=True)
