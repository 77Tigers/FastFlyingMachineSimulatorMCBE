"""All left/right answers of a flyer together: for every two partners of a segment, is the second left or right of the first, seen from it? The mirror image is taken so that the first loop goes round one way. left_right.py FINISHED.jsonl..
How well is the end predicted for flyers that were left out: from the weight, the hub, and all answers; and is that better than places?"""
import itertools, os, sys
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from inside import *
from hidden import guess
rows = [r for p in sys.argv[1:] for r in t.graphs.rows_of(p) if r['flies']]
for text in dict.fromkeys(r['text'] for r in rows):
    own = [r for r in rows if r['text'] == text]; near = collections.defaultdict(set)
    if len(own) < 250: continue
    for v, _, s in t.graphs.parse(text)[1]: near[v].add(s); near[s].add(v)
    trip = [(s, a, b) for s, q in near.items() for a, b in itertools.combinations(sorted(q), 2)]; L = loops(text)
    def look(r, k):
        c = collections.defaultdict(list)
        for v, s, y, z, x in r[k]['pistons']: c[v].append((y, z)); c[s].append((y, z))
        m = {q: np.mean(p, 0) for q, p in c.items()}; way = next((w for w in (ring(r[k], p)[1] for p in L) if w), 1); f = np.array([[1, 0], [0, way]]); m = {q: f @ p for q, p in m.items()}
        o = [np.cross(np.r_[m[a] - m[s], 0], np.r_[m[b] - m[s], 0])[2] for s, a, b in trip]; return np.sign(o), np.array(o)
    y, W = (np.array([end(r[k]['loads']) for r in own]) for k in ('last', 'early')); S, O = (np.array(x) for x in zip(*[look(r, 'early') for r in own])); H = np.array([[around(r['early'], h, p) > 0 for h, p in wheels(text)] for r in own], float)
    keep = S.std(0) > .2; print(own[0]['moves'], 'in a row,', len(own), f'flyers, {len(trip)} answers, {keep.sum()} of them not always the same | left out: weight {guess(W[:, None], y):+.3f}, and the hub {guess(np.c_[W, H], y):+.3f}, and all answers {guess(np.c_[W, S[:, keep]], y):+.3f}, and with how far {guess(np.c_[W, O], y):+.3f}, answers alone {guess(S[:, keep], y):+.3f}')
    # choosing: of 24 after round 3 the 8 that go on
    rng = np.random.default_rng(0); A = np.c_[W, H, np.ones(len(y))]; half = rng.permutation(len(y)); a, b = half[:len(y) // 2], half[len(y) // 2:]; w = np.linalg.lstsq(A[a], y[a], rcond=None)[0]; out = []
    for _ in range(6000): i = rng.choice(b, 24, replace=False); out.append([y[i[:8]].min(), y[i[np.argsort(W[i])[:8]]].min(), y[i[np.argsort(A[i] @ w)[:8]]].min(), y[i].min()])
    print('      8 of 24 go on, the lightest at the end: any {:.2f}, by weight {:.2f}, by weight and hub {:.2f}, all 24 {:.2f}'.format(*np.mean(out, 0)))
