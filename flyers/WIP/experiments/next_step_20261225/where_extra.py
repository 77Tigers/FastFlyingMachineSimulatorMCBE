"""Is a heavy flyer heavier everywhere or at one place? where_extra.py FOLDER.. : from the starts of again.py. Loads are compared with the usual load of the same segment in all builds of the graph."""
import glob, json, sys
import numpy as np
w = lambda l: np.log((1.6 ** l).sum()) / np.log(1.6)
for folder in sys.argv[1:]:
    L = np.array([l for l in (json.load(open(p)) for p in glob.glob(folder + '/s*.json')) if l], float); W = np.array([w(l) for l in L]); D = L - np.median(L, axis=0); order = np.argsort(W); q = len(L) // 4
    print(folder, len(L), 'flyers; blocks more than usual per segment'); print('  lightest quarter', np.round(D[order[:q]].mean(0), 1)); print('  heaviest quarter', np.round(D[order[-q:]].mean(0), 1))
    up = [np.sort(np.maximum(d, 0))[::-1] for d in D[order[-q:]]]; print('  heaviest quarter: segments above the usual', np.mean([(u > 0).sum() for u in up]).round(1), 'of', L.shape[1], '; the most extra one has', f'{np.mean([u[0] / u.sum() for u in up if u.sum()]):.0%} of the extra blocks')
    # The same if the extra blocks were spread by luck: every segment drawn from its own builds, no link between segments.
    r = np.random.default_rng(1); S = np.array([[r.choice(L[:, s]) for s in range(L.shape[1])] for _ in range(4000)]); print(f'  spread of the weight {W.std():.2f}, if segments had nothing to do with each other {np.std([w(l) for l in S]):.2f}; spread of the sum of loads {L.sum(1).std():.1f} against {S.sum(1).std():.1f}')
