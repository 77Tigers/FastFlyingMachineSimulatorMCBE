"""Two builders on the same graphs with the same steps and seeds: versus.py OLD NEW GRAPHS SEEDS STEPS JOBS SPEED:MOVES/CYCLE.. (programs of target/release). STEPS may be two numbers, 9000,3000: those of the old and of the new one. Graphs: every tenth of the lightest third of the database. New - old in PL with a fraction, and the time. Runs at low priority."""
import ctypes, json, os, random, sys, time; from concurrent.futures import ThreadPoolExecutor; import numpy as np
ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x4000)
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), *4 * ['..']); sys.path += [os.path.join(ROOT, 'tools'), os.path.join(ROOT, 'flyers/data')]; import builds, graphs, next_step
old, new, many, seeds, jobs = *sys.argv[1:3], *map(int, sys.argv[3:5]), int(sys.argv[6]); steps = [int(n) for n in sys.argv[5].split(',')] * 2; out = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out', f'versus_{old}_{new}_{sys.argv[5]}'); os.makedirs(out, exist_ok=True); B = builds.Builds()
for one in sys.argv[7:]:
    speed, t = one.split(':'); best = {}
    for (w, a), l, _ in B.rows(float(speed)):
        if l and len(l) == len(w): k = graphs.text((w, a)); best[k] = min(best.get(k, (99,)), (next_step.level(l), w, a), key=lambda x: x[0])
    G = sorted(best.values(), key=lambda x: x[0]); G = random.Random(3).sample(G[:max(many, len(G) // 3)], min(many, len(G)))
    def go(j):
        i, s, e = j; t0 = time.time(); l = graphs.build(os.path.join(ROOT, 'target/release', [old, new][e] + '.exe'), (G[i][1], G[i][2]), steps[e], s + 1, f'{out}/{speed}_{i}_{s}_{e}', 1); return (next_step.level(l) if l else 99.), time.time() - t0
    J = [(i, s, e) for i in range(len(G)) for s in range(seeds) for e in (0, 1)]
    with ThreadPoolExecutor(jobs) as p: R = np.array(list(p.map(go, J))).reshape(len(G), seeds, 2, 2)
    y = R[..., 0]; ok = (y < 99).all(axis=(1, 2)); d = (y[ok, :, 1] - y[ok, :, 0]).mean(1); print(f'{speed} bps, {ok.sum()} graphs, failed {(y >= 99).sum(axis=(0, 1))}: new - old {d.mean():+.3f} +- {d.std() / len(d) ** .5:.3f}, lightest of all {y[..., 0].min():.2f} {y[..., 1].min():.2f}, time x{R[..., 1, 1].sum() / R[..., 0, 1].sum():.2f}', flush=True)
