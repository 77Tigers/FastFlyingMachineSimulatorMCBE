"""Segments that move nobody are dead weight for who moves them: how many graphs have some, and what does it bring to take them away? dead_ends.py count | dead_ends.py test EXE GRAPHS SEEDS STEPS"""
import collections, os, random, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
import numpy as np
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import topology as t
from checks import end
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), *4 * ['..']); found = {}
for d in 'score_333 score_357_guess score_357 N3_from_nothing fam57c bred6'.split():
    for r in t.graphs.rows_of(f'{ROOT}/flyers/WIP/experiments/pulled_roots_20261226/out/{d}/log.jsonl'):
        if r['loads']: k = found.setdefault(r['text'], dict(moves=r['moves'], pl=99)); k['pl'] = min(k['pl'], max(r['loads']))
def dead(text):
    lines = text.split('\n'); return sorted(set(range(sum(l.startswith('word') for l in lines))) - {int(l.split()[3]) for l in lines if l.startswith('arrow')})
def without(text, gone):
    lines = text.split('\n'); words = [l for l in lines if l.startswith('word')]; left = [i for i in range(len(words)) if i not in gone]; new = {s: i for i, s in enumerate(left)}; a = [l.split() for l in lines if l.startswith('arrow')]
    return ''.join(words[s] + '\n' for s in left) + ''.join(f'arrow {new[int(x[1])]} {x[2]} {new[int(x[3])]} {x[4]}\n' for x in a if int(x[1]) in new and int(x[3]) in new)
def cut(text):
    while dead(text): text = without(text, set(dead(text)))
    return text
if sys.argv[1] == 'count':
    for m in sorted({k['moves'] for k in found.values()}):
        own = [(x, k) for x, k in found.items() if k['moves'] == m]; n = [len(dead(x)) for x, _ in own]; best = sorted(own, key=lambda q: q[1]['pl'])[:20]
        print(m, 'in a row:', len(own), 'graphs,', f'{np.mean([v > 0 for v in n]):.0%} with dead ends', dict(sorted(collections.Counter(n).items())), '| the 20 lightest graphs:', [(k['pl'], len(dead(x))) for x, k in best])
else:
    exe, (count, seeds, steps) = os.path.abspath(sys.argv[2]), map(int, sys.argv[3:6]); own = [x for x in found if dead(x) and 10 <= cut(x).count('word') and x.count('word') <= 30]; random.Random(1).shuffle(own); pick = [x for m in sorted({k['moves'] for k in found.values()}) for x in [x for x in own if found[x]['moves'] == m][:count]]; tmp = tempfile.mkdtemp()
    def one(job):
        i, way, seed = job; x = cut(pick[i]) if way else pick[i]; p = f'{tmp}/{i}_{way}_{seed}.t'; open(p, 'w').write(x)
        loads = t.graphs.loads_in(subprocess.run([exe, 'build', '--timing', p, '--steps', str(steps * x.count('word') // 10), '--builders', '4', '--seed', str(seed)], capture_output=True, text=True, env={**os.environ, 'LEAN': '2.3'}).stdout); return (end(loads), max(loads)) if loads else (np.nan, np.nan)
    jobs = [(i, w, s) for s in range(1, seeds + 1) for i in range(len(pick)) for w in (0, 1)]
    with ThreadPoolExecutor(4) as pool: got = dict(zip(jobs, pool.map(one, jobs)))
    out = []
    for i, x in enumerate(pick): a, b = (np.array([got[i, w, s] for s in range(1, seeds + 1)]) for w in (0, 1)); out.append((np.nanmean(b[:, 0]) - np.nanmean(a[:, 0]), np.nanmean(b[:, 1]) - np.nanmean(a[:, 1]))); print(found[x]['moves'], x.count('word'), 'segments,', x.count('word') - cut(x).count('word'), f'gone: weight {out[-1][0]:+.2f}, PL {out[-1][1]:+.2f}, lightest PL{np.nanmin(a[:, 1]):.0f} -> PL{np.nanmin(b[:, 1]):.0f}')
    v = np.array(out); print('all:', np.round(v.mean(0), 2), '+-', np.round(v.std(0, ddof=1) / len(v) ** .5, 2))
