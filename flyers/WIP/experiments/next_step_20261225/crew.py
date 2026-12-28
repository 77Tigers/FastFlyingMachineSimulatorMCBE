"""One builder per flyer against crews of 8: crew.py EXE STEPS SEEDS LEAST MOST GRAPHS [WAY..]
WAY: BUILDERS:STEPS:AT_ONCE, the steps as a multiple of STEPS. Graphs with LEAST to MOST segments from the logs of the last searches, the same number of each speed. One way after the other, each with the whole computer: how long all builds take, and what they give."""
import os, random, statistics as st, sys, tempfile, time
from concurrent.futures import ThreadPoolExecutor
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), *4 * ['..'])
sys.path.append(os.path.join(ROOT, 'tools'))
import graphs, next_step

exe, steps, seeds, lo, hi, count = os.path.abspath(sys.argv[1]), *map(int, sys.argv[2:7])
ways = [(int(b), float(s), int(n)) for b, s, n in (w.split(':') for w in sys.argv[7:] or ('8:1:2', '1:1:14'))]
found = {}
for d in ('score_333', 'score_357_guess', 'score_357', 'N3_from_nothing', 'fam57c', 'bred6'):
    for r in graphs.rows_of(f'{ROOT}/flyers/WIP/experiments/pulled_roots_20261226/out/{d}/log.jsonl'):
        if r['loads'] and lo <= len(r['loads']) <= hi: found.setdefault(r['text'], r)
found = list(found.values()); random.Random(3).shuffle(found)
pick = [[r for r in found if r['moves'] == m][k] for k in range(count) for m in sorted({r['moves'] for r in found}) if len([r for r in found if r['moves'] == m]) > k]
tmp, mean = tempfile.mkdtemp(), []
for b, s, at_once in ways:
    def one(job):
        i, seed = job
        loads = graphs.build(exe, graphs.parse(pick[i]['text']), int(steps * s), seed, f'{tmp}/{i}_{seed}', b)
        return i, next_step.level(loads) if loads else None
    began = time.time()
    with ThreadPoolExecutor(at_once) as pool: got = list(pool.map(one, [(i, seed) for seed in range(1, seeds + 1) for i in range(len(pick))]))
    took = time.time() - began; mean.append([])
    print(f'{b} builders, {int(steps * s)} steps, {at_once} at once: {took:.0f} s, {sum(y is None for _, y in got)} came to nothing')
    for i, r in enumerate(pick):
        y = sorted(y for j, y in got if j == i and y); mean[-1].append(st.median(y) if y else None)
        print('  ', r['moves'], len(r['loads']), 'segments:', *(f'{v:.2f}' for v in y))
for way, m in zip(ways[1:], mean[1:]):
    d = [a - b for a, b in zip(m, mean[0]) if a and b]
    print(f'{way} against {ways[0]}: median level {st.mean(d):+.2f} +- {st.stdev(d) / len(d) ** .5:.2f}')
