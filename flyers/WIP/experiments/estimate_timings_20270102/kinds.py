"""Which sorts of arrows cost more than the estimate says? kinds.py EXE MOVES/CYCLE SPEEDROWS   Graphs of the database at a timing where all segments have the same rhythm (each set of builds with a constant of its own). A sort: push or pull, how many ticks later the source goes than the victim, how many moves."""
import collections, json, os, random, sys
import numpy as np
from scipy.optimize import least_squares
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), *4 * ['..']); sys.path += [os.path.join(ROOT, 'tools'), os.path.join(ROOT, 'flyers', 'data')]; import builds, graphs, judge, next_step, learn
exe = os.path.abspath(sys.argv[1]); m, c = map(int, sys.argv[2].split('/')); most = int(sys.argv[3]); B = builds.Builds(); rng = random.Random(2); sets = collections.defaultdict(dict)
for w, a, l, h, s in B.db.execute("select words, arrows, loads, how, source from builds join graphs on graphs.id = graph where cycle = ? and moves = ? and words != '' and steps >= 4000 and segments <= 14", (c, m)):
    if h.endswith('?') or any(x != int(x) for *_, x in json.loads(a)): continue
    ws = w.split(); turn = lambda v: min(v[k:] + v[:k] for k in range(c))
    if len({turn(v) for v in ws}) > 1 or '1' * 1 + '0' not in ws[0]: continue
    l = json.loads(l); key = (w, a); y = float(next_step.level(l)); sets[s][key] = min(y, sets[s].get(key, 99))
rows = []
for s, d in sets.items():
    if len(d) < 40: continue
    ks = sorted(d); rng.shuffle(ks)
    for w, a in ks[:150]: ws = w.split(); rows.append((dict(name=s, size=len(ws), text=graphs.text((ws, {(v, k, z): int(x) for v, k, z, x in json.loads(a)}))), d[w, a]))
rng.shuffle(rows); rows = rows[:most]; known = judge.said(exe, rows); rows = [(r, y) for r, y in rows if judge.burden(known[r['text']]) is not None]; print(len(rows), 'graphs of', len({r['name'] for r, _ in rows}), 'sets')
n = 14; kinds = collections.Counter(); parsed = []
for r, y in rows:
    p = [l.split() for l in r['text'].splitlines()]; ws = [x[1] for x in p if x and x[0] == 'word']; base = min(v[k:] + v[:k] for v in ws[:1] for k in range(c)); at = [next(k for k in range(c) if v[k:] + v[:k] == base) for v in ws]; A = []
    for x in p:
        if x and x[0] == 'arrow': k = (x[2], (at[int(x[3])] - at[int(x[1])]) % c, int(x[4])); kinds[k] += 1; A.append((int(x[1]), int(x[3]), k))
    parsed.append(A)
names = [k for k, v in kinds.most_common() if v >= 40]; K = len(names); F = np.zeros((len(rows), n, 2 * K)); load = np.full((len(rows), n), -99.); extra = np.zeros((len(rows), n, 3)); y = np.array([y for _, y in rows]); own = np.array([r['name'] for r, _ in rows])
for i, ((r, _), A) in enumerate(zip(rows, parsed)):
    s = known[r['text']]; f = learn.features(r, s); load[i, :r['size']] = s['loads']
    for j, k in enumerate(('d_pow', 'd_red', 'torn')): extra[i, :r['size'], j] = f[k]
    for d, z, k in A:
        if k in names: F[i, d, names.index(k)] += 1; F[i, z, K + names.index(k)] += 1
groups = [own == s for s in np.unique(own)]
def value(p, at=slice(None)): b = 1 + np.exp(p[0]); e = load[at] + extra[at] @ p[1:4] + F[at] @ p[4:]; top = e.max(1); return top + np.log((b ** (e - top[:, None])).sum(1)) / np.log(b)
def fit(use, full=True):
    def miss(p):
        q = p if full else np.concatenate([p, np.zeros(2 * K)]); d = y - value(q)
        for g in groups: d[g] -= np.median(d[g])
        return np.concatenate([d[use], 1.2 * p[1:]])
    got = least_squares(miss, [0.] + [.1] * (3 + 2 * K * full), loss='soft_l1', max_nfev=25).x; return got if full else np.concatenate([got, np.zeros(2 * K)])
import statistics as st
fold = np.array([hash(t) % 2 for t in range(len(rows))]); rng2 = np.random.default_rng(1); fold = rng2.integers(0, 2, len(rows))
for full in (False, True):
    got = []
    for k in (0, 1):
        v = value(fit(fold != k, full))
        for g in groups:
            at = g & (fold == k)
            if at.sum() > 15: got.append(st.correlation(judge.ranks(list(v[at])), judge.ranks(list(y[at]))))
    print('with the sorts of arrows' if full else 'without', f'{np.mean(got):+.3f}', np.round(got, 2))
p = fit(np.ones(len(rows), bool)); print(np.round(p[:4], 2)); by = sorted(range(K), key=lambda i: -(p[4 + i] + p[4 + K + i]))
for i in by: print(names[i], kinds[names[i]], f'victim {p[4 + i]:+.2f} source {p[4 + K + i]:+.2f}')
