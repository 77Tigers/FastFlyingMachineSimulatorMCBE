"""The squeezer `shift` (a side of the flyer moves by one block), old builder against new, same seeds: shift.py chains|usual|bred EXE_OLD EXE_NEW SEEDS JOBS
chains: 24 segments behind an artificial heavy back (which does not count): blocks above 8 at N3 and 10 at N4. bred: graphs of the lightest flyers of breed.py from its folders, by level. Any size: also by how long the longest chain without a fork is."""
import collections, glob, json, os, random, re, subprocess, sys; from concurrent.futures import ThreadPoolExecutor; import numpy as np
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), *4 * ['..']); sys.path.append(os.path.join(ROOT, 'tools')); import graphs, next_step
what, old, new, seeds, jobs = sys.argv[1], *map(os.path.abspath, sys.argv[2:4]), int(sys.argv[4]), int(sys.argv[5]); X = os.path.join(ROOT, 'flyers/WIP/experiments'); D = os.path.join(X, 'old_blocks_20261228/out/shift'); os.makedirs(D, exist_ok=True)
if what == 'chains': T = {f'n{m}_24': (os.path.join(X, f'unstuck_20261227/out/n{m}_24.t'), 100000, (lambda L, m=m: sum(max(0, x - 2 * m - 2) for x in L[m + 2:]))) for m in (3, 4)}
else:
    T = {}; Q = os.path.join(X, 'pulled_roots_20261226/out')
    for speed, dirs in (('N3', ['bred3c', 'bred3d']), ('N4', ['bred4c', 'bred4d', 'bred6']), ('N5', ['bred5', 'bred5b'])):
        f = sorted(x for d in dirs for x in glob.glob(f'{Q}/{d}/flyers/*.flyer')); random.Random(int(os.environ.get('GRAPHS', 3))).shuffle(f)
        for i, x in enumerate(f[:int(os.environ.get('MANY', 8))]): g = graphs.read(old, x); t = f'{D}/{speed}_{i}.t'; open(t, 'w').write(graphs.text(g)); T[f'{speed}_{i}'] = t, 12000 * len(g[0]) // 10, next_step.level
def go(j):
    e, k, s = j; t, steps, score = T[k]; said = subprocess.run([e, 'build', '--timing', t, '--steps', str(steps), '--builders', '2', '--seed', str(s)], capture_output=True, text=True).stdout; return score(graphs.loads_in(said)), int(re.search(r'(\d+) ms, ', said)[1])
T = {k: t for k, t in T.items() if os.environ.get('ONLY', '') in k}; J = [(e, k, s) for k in T for s in range(1, seeds + 1) for e in (old, new)]
with ThreadPoolExecutor(jobs) as p: R = dict(zip(J, p.map(go, J)))
by = collections.defaultdict(list)
for k in T: by[k.split('_')[0]] += [np.subtract(R[new, k, s], R[old, k, s]) for s in range(1, seeds + 1)]
for g, d in by.items():
    d = np.array(d); a = np.array([R[old, k, s] for k in T if k.startswith(g) for s in range(1, seeds + 1)]); print(what, g, len(d), f'pairs, old in the middle {np.median(a[:, 0]):.2f}; new - old {d[:, 0].mean():+.2f} +- {d[:, 0].std() / len(d) ** .5:.2f}; time {a[:, 1].mean() / 1000:.1f} s, {d[:, 1].mean() / 1000:+.1f}', flush=True)
