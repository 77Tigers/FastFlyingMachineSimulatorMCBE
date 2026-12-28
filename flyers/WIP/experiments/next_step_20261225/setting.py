"""Compares settings of a builder that it reads from the environment: setting.py EXE NAME STEPS SEEDS LEAST MOST GRAPHS VALUE..
Graphs with LEAST to MOST segments from the logs of the last searches, the same number of each speed. All values in turn with the same graphs, seeds and steps, 2 builds of 8 threads at once. The first value is what the others are compared with. With EXE as NAME the values are builders."""
import os, random, statistics as st, sys, tempfile, time
from concurrent.futures import ThreadPoolExecutor
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), *4 * ['..'])
sys.path.append(os.path.join(ROOT, 'tools'))
import numpy as np
import graphs, next_step

exe, name, (steps, seeds, lo, hi, count), values = os.path.abspath(sys.argv[1]), sys.argv[2], map(int, sys.argv[3:8]), sys.argv[8:]
logs = os.environ.get('LOGS', 'score_333 score_357_guess score_357 N3_from_nothing fam57c bred6').split()  # others for graphs that were not used before
builders = int(os.environ.get('BUILDERS', 8))
found = {}
for d in logs:
    for r in graphs.rows_of(f'{ROOT}/flyers/WIP/experiments/pulled_roots_20261226/out/{d}/log.jsonl'):
        if r['loads'] and lo <= len(r['loads']) <= hi: found.setdefault(r['text'], r)
found = list(found.values()); random.Random(3).shuffle(found)
pick = [r for m in sorted({r['moves'] for r in found}) for r in [r for r in found if r['moves'] == m][:count]]
tmp, took, levels = tempfile.mkdtemp(), dict.fromkeys(values, 0), {v: [[] for _ in pick] for v in values}
weights = {v: [[] for _ in pick] for v in values}  # log of the sum of 1.6^load, only to see small differences


def one(value, i, seed):
    began = time.time()
    # What the environment says is read when the program starts, so all values can run at the same time.
    path = f'{tmp}/{values.index(value)}_{i}_{seed}'
    with open(path + '.t', 'w') as f: f.write(pick[i]['text'])
    import subprocess
    said = subprocess.run([os.path.abspath(value) if name == 'EXE' else exe, 'build', '--timing', path + '.t', '--steps', str(steps * len(pick[i]['loads']) // 10), '--seed', str(seed), '--builders', str(builders), '-o', path + '.flyer'], capture_output=True, text=True, env={**os.environ, name: value}).stdout
    loads = graphs.loads_in(said)
    took[value] += time.time() - began
    weights[value][i].append(float(np.log(np.sum(1.6 ** np.array(loads, float))) / np.log(1.6)) if loads and '(0 problems)' in said else float('nan'))
    levels[value][i].append(next_step.level(loads) if loads and '(0 problems)' in said else float('nan'))


with ThreadPoolExecutor(16 // builders) as pool:
    for job in [pool.submit(one, v, i, seed) for seed in range(1, seeds + 1) for i in range(len(pick)) for v in values]: job.result()
for i, r in enumerate(pick): print(r['moves'], len(r['loads']), 'segments:', ' | '.join(' '.join(f'{y:.2f}' for y in sorted(levels[v][i])) for v in values))
for v in values:
    d = [float(np.nanmean(a) - np.nanmean(b)) for a, b in zip(levels[v], levels[values[0]])]
    print(f'{name}={v}: {took[v]:.0f} s, level {st.mean(d):+.2f}' + (f' +- {st.stdev(d) / len(d) ** .5:.2f}' if any(d) else ''))
    d = [float(np.nanmean(a) - np.nanmean(b)) for a, b in zip(weights[v], weights[values[0]])]; low = [float(np.nanmin(a) - np.nanmin(b)) for a, b in zip(weights[v], weights[values[0]])]
    if any(d): print(f'      weight {st.mean(d):+.3f} +- {st.stdev(d) / len(d) ** .5:.3f}, of the lightest {st.mean(low):+.3f} +- {st.stdev(low) / len(low) ** .5:.3f}')
