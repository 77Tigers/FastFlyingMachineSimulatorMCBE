"""How warm should it start from an ordinary flyer? cold.py EXE FACTOR SEEDS HEAT..: from built flyers (out/made, 1 x the steps), how much lighter they get; `usual` is what the builder does now."""
import math, os, statistics as st, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
import compare, graphs, next_step
FIRST = int(os.environ.get('FIRST', 1)); exe, factor, seeds, heats = os.path.abspath(sys.argv[1]), float(sys.argv[2]), int(sys.argv[3]), sys.argv[4:]; names = [n for n in compare.BANK['tune'].split() + compare.BANK['held'].split() if os.path.exists(f'out/made/{n}_1.0_1.flyer')]
def one(job):
    n, s, h = job; t = compare.timing(n); start = f'out/made/{n}_1.0_{s}.flyer'; steps = int(factor * 4e6 / (40 + sum(l.count('1') for l in open(t) if l.startswith('word')))); env = dict(os.environ, SPOT='1000'); env.update({} if h == 'usual' else {'HEAT': h})
    l = graphs.loads_in(subprocess.run([exe, 'build', '--timing', t, '--from', start, '--steps', str(steps), '--seed', str(s)], capture_output=True, text=True, env=env).stdout); return next_step.level(l) if l else None
jobs = [(n, s, h) for n in names for s in range(FIRST, FIRST + seeds) for h in heats]
with ThreadPoolExecutor(2) as pool: got = dict(zip(jobs, pool.map(one, jobs)))
for h in heats:
    d = []
    for n in names:
        e = [got[n, s, h] - got[n, s, heats[0]] for s in range(FIRST, FIRST + seeds) if got[n, s, h] and got[n, s, heats[0]]]
        if e: d.append(st.mean(e))
    print(f'{h:6} against {heats[0]}: {st.mean(d):+.3f} +- {st.stdev(d) / math.sqrt(len(d)):.3f}, lighter {sum(x < -1e-9 for x in d)}, heavier {sum(x > 1e-9 for x in d)} of {len(d)} graphs', flush=True)
