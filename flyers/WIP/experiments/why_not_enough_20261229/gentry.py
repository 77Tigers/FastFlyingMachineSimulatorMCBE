"""Which kind of graph is lightest? gentry.py EXE FACTOR SEEDS FILE..: the levels of new builds."""
import os, subprocess, sys, statistics as st
from concurrent.futures import ThreadPoolExecutor
import compare, graphs, next_step
exe, f, seeds = os.path.abspath(sys.argv[1]), float(sys.argv[2]), int(sys.argv[3])
def one(job):
    p, s = job; words = [l for l in open(p) if l.startswith('word')]; out = f'{compare.HERE}/out/gen/{os.path.basename(p)[:-2]}_{f:g}_{s}.flyer'
    r = subprocess.run([exe, 'build', '--timing', p, '--steps', str(int(f * 4e6 / (40 + sum(w.count('1') for w in words)))), '--seed', str(s), '-o', out], capture_output=True, text=True, env=dict(os.environ, SPOT='1000')); l = graphs.loads_in(r.stdout); return round(next_step.level(l), 2) if l else r.stderr[-90:]
with ThreadPoolExecutor(2) as pool:
    jobs = [(p, s) for p in sys.argv[4:] for s in range(1, seeds + 1)]
    for (p, s), y in zip(jobs, pool.map(one, jobs)): print(os.path.basename(p), s, y, flush=True)
