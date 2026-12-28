"""How early in a build can one tell how light it gets? early.py EXE STEPS SEEDS LEAST MOST GRAPHS (EXE prints ROUND lines: the weight of the flyers after every round)
For every round: how the order of the builds of one graph then goes with their order at the end, and what it gives to stop all but the lightest then."""
import os, random, re, statistics as st, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
import numpy as np
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), *4 * ['..'])
sys.path.append(os.path.join(ROOT, 'tools'))
import graphs, next_step
exe, (steps, seeds, lo, hi, count) = os.path.abspath(sys.argv[1]), map(int, sys.argv[2:7])
found = {}
for d in ('score_333', 'score_357_guess', 'score_357', 'N3_from_nothing', 'fam57c', 'bred6'):
    for r in graphs.rows_of(f'{ROOT}/flyers/WIP/experiments/pulled_roots_20261226/out/{d}/log.jsonl'):
        if r['loads'] and lo <= len(r['loads']) <= hi: found.setdefault(r['text'], r)
found = list(found.values()); random.Random(3).shuffle(found)
pick = [[r for r in found if r['moves'] == m][k] for k in range(count) for m in sorted({r['moves'] for r in found})]
tmp = tempfile.mkdtemp()
def one(job):
    i, seed = job
    with open(f'{tmp}/{i}_{seed}.t', 'w') as f: f.write(pick[i]['text'])
    said = subprocess.run([exe, 'build', '--timing', f'{tmp}/{i}_{seed}.t', '--steps', str(steps * len(pick[i]['loads']) // 10), '--seed', str(seed)], capture_output=True, text=True)
    rounds = [min((float(x) for x in line.split()[2:] if x != '-'), default=99) for line in said.stderr.splitlines() if line.startswith('ROUND')]
    return rounds, next_step.level(graphs.loads_in(said.stdout) or [99])
jobs = [(i, s) for i in range(len(pick)) for s in range(1, seeds + 1)]
with ThreadPoolExecutor(2) as pool: got = dict(zip(jobs, pool.map(one, jobs)))
rank = lambda v: np.argsort(np.argsort(v))
together, first = [[] for _ in range(8)], [[] for _ in range(8)]
for i, r in enumerate(pick):
    end = np.array([got[i, s][1] for s in range(1, seeds + 1)]); mid = np.array([got[i, s][0] for s in range(1, seeds + 1)])
    print(r['moves'], len(r['loads']), 'segments, levels', *np.sort(end).round(2))
    for k in range(8):
        together[k].append(np.corrcoef(rank(mid[:, k]), rank(end + 1e-6 * mid[:, 7]))[0, 1]); first[k].append(end[mid[:, k].argmin()] - np.median(end))
for k in range(8): print(f'after round {k + 1} of 8: order goes with the end {st.mean(together[k]):.2f} +- {st.stdev(together[k]) / len(pick) ** .5:.2f}; the lightest then ends {st.mean(first[k]):+.2f} against the median')
print('the lightest at the end', round(st.mean(min(got[i, s][1] for s in range(1, seeds + 1)) - np.median([got[i, s][1] for s in range(1, seeds + 1)]) for i in range(len(pick))), 2))
