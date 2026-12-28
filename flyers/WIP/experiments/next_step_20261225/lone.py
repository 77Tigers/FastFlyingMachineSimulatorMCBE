"""Lone builders by kind: lone.py EXE STEPS GRAPHS LEAST MOST. A builder with number 0 to 3 (of 8) begins with symmetric flyers, 4 to 7 without; a crew of 8 has all of them."""
import os, random, statistics as st, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), *4 * ['..'])
sys.path.append(os.path.join(ROOT, 'tools'))
import graphs, next_step
exe, (steps, count, lo, hi) = os.path.abspath(sys.argv[1]), map(int, sys.argv[2:6])
found = {}
for d in ('score_333', 'score_357_guess', 'score_357', 'N3_from_nothing', 'fam57c', 'bred6'):
    for r in graphs.rows_of(f'{ROOT}/flyers/WIP/experiments/pulled_roots_20261226/out/{d}/log.jsonl'):
        if r['loads'] and lo <= len(r['loads']) <= hi: found.setdefault(r['text'], r)
found = list(found.values()); random.Random(3).shuffle(found)
pick = [[r for r in found if r['moves'] == m][k] for k in range(count) for m in sorted({r['moves'] for r in found})]
tmp = tempfile.mkdtemp()
def one(job):
    i, b, seed = job
    loads = graphs.build(exe, graphs.parse(pick[i]['text']), steps, seed, f'{tmp}/{i}_{b}_{seed}', b)
    return next_step.level(loads) if loads else 99
jobs = [(i, 1, s) for i in range(len(pick)) for s in range(1, 9)]
with ThreadPoolExecutor(12) as pool: got = dict(zip(jobs, pool.map(one, jobs)))
crews = [(i, 8, s) for i in range(len(pick)) for s in (1, 2, 3, 4)]
with ThreadPoolExecutor(2) as pool: got.update(zip(crews, pool.map(one, crews)))
diff = {'symmetric': [], 'not': [], 'mixed': []}
for i, r in enumerate(pick):
    kinds = {'symmetric': [got[i, 1, s] for s in range(1, 9) if s % 8 < 4], 'not': [got[i, 1, s] for s in range(1, 9) if s % 8 >= 4], 'crew': [got[i, 8, s] for s in (1, 2, 3, 4)]}
    kinds['mixed'] = kinds['symmetric'] + kinds['not']
    print(r['moves'], len(r['loads']), 'segments:', ' | '.join(f'{k} ' + ' '.join(f'{y:.2f}' for y in sorted(kinds[k]))for k in ('crew', 'symmetric', 'not')))
    for k in diff: diff[k].append(st.median(kinds[k]) - st.median(kinds['crew']))
for k, d in diff.items(): print(f'lone, {k}: median level against the crew {st.mean(d):+.2f} +- {st.stdev(d) / len(d) ** .5:.2f}')
