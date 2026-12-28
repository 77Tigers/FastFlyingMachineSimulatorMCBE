"""How many threads should a build of breed.py have, if several go on at once? crowd.py EXE: the same graphs with 12,000 steps, as JOBS x THREADS: time for all, and how light."""
import glob, os, random, sys, time; from concurrent.futures import ThreadPoolExecutor; import numpy as np
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), *4 * ['..']); sys.path.append(os.path.join(ROOT, 'tools')); import graphs, next_step
E = os.path.abspath(sys.argv[1]); D = os.path.join(ROOT, 'flyers/WIP/experiments/old_blocks_20261228/out/crowd'); os.makedirs(D, exist_ok=True); G = []
for d in ('bred3c', 'bred4c', 'bred4d', 'bred5'): f = sorted(glob.glob(os.path.join(ROOT, f'flyers/WIP/experiments/pulled_roots_20261226/out/{d}/flyers/*.flyer'))); random.Random(1).shuffle(f); G += [graphs.read(E, x) for x in f[:7]]
base = None
for jobs, threads in ((14, 1), (7, 8), (7, 2), (3, 4), (2, 8)):
    b = time.time()
    with ThreadPoolExecutor(jobs) as p: L = np.array([next_step.level(l) if l else np.nan for l in p.map(lambda i: graphs.build(E, G[i], 12000, i, f'{D}/{jobs}_{threads}_{i}', threads), range(len(G)))])
    t = time.time() - b; base = L if base is None else base; d = (L - base)[~np.isnan(L - base)]; print(f'{jobs} builds x {threads} threads: {t:.0f} s for {len(G)} builds, level against the first {d.mean():+.2f} +- {d.std() / len(d) ** .5:.2f}', flush=True)
