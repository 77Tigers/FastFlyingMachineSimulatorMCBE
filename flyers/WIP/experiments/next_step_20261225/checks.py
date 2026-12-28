"""Two checks on the flyers of fate_blocks.py: how large `lean` is per speed and what it does there, and whether who gets heavy is settled as early as how heavy the whole flyer gets."""
import collections, math, os, sys
import numpy as np
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), *4 * ['..'], 'tools'))
import graphs, topology


def mean_shift(word):
    c, m, x, u = len(word), word.count('1'), 0., []
    for k in range(c): u.append(x - m * k / c); x += .5 * (word[k] == '1') + .5 * (word[k - 1] == '1')
    return float(np.mean(u))
def lean(r):
    f = topology.Flyer(r); h = f.middle[:, 2] + [mean_shift(w) for w in f.words]
    d = [((h[v] - h[s]) * (1 if k == 'push' else -1), n) for (v, k, s), n in graphs.parse(r['text'])[1].items()]
    return sum(a * n for a, n in d) / sum(n for _, n in d)
end = lambda l: math.log(sum(1.6 ** x for x in l), 1.6)
def settled(groups):  # groups: per flyer the ends of its branches, each a list of numbers; the parts of the variance between and inside flyers
    inside = np.mean([np.var(g, 0, ddof=1) for g in groups], 0); between = np.var([np.mean(g, 0) for g in groups], 0, ddof=1) - inside / len(groups[0])
    return between.sum(), inside.sum()
rows = collections.defaultdict(list)
for r in graphs.rows_of(sys.argv[1]) if __name__ == '__main__' else (): rows[r['moves'], r['cycle'], r['text']].append(r)
speeds = collections.defaultdict(list)
for (m, c, t), rs in sorted(rows.items()):
    L, W = np.array([lean(r) for r in rs]), np.array([r['features']['weight'] for r in rs]); ends = [np.array(r['ends'], float) for r in rs if len(r['ends']) == 3]
    y = np.array([np.mean([end(e) for e in r['ends']]) for r in rs]); light = y <= np.quantile(y, .25)
    whole = settled([[[end(l)] for l in e] for e in ends]); each = settled([e for e in ends])
    left = settled([e - e.mean(1, keepdims=True) for e in ends])  # who has more than the others, whatever the whole weighs: only to compare, no score
    speeds[m, c].append((L - L.mean(), W - W.mean(), y - y.mean(), L.mean(), L[light].mean(), whole, each, left))
    share = lambda p: f'{max(0, p[0]) / (max(0, p[0]) + p[1]):4.0%}'
    print(f'{m}/{c} {t.count("word"):2} segments: lean {L.mean():.2f}, of the lightest quarter {L[light].mean():.2f} | settled: whole {share(whole)}, load of each {share(each)}, who against the others {share(left)}')
for k, g in speeds.items():
    L, W, y = (np.concatenate([x[i] for x in g]) for i in range(3)); A = np.c_[W, L]; c = np.linalg.lstsq(A, y, rcond=None)[0]; e = y - A @ c; se = math.sqrt(e.var() * np.linalg.inv(A.T @ A)[1, 1])
    parts = [np.sum([x[i] for x in g], 0) for i in (5, 6, 7)]
    print(k, f'lean {np.mean([x[3] for x in g]):.2f}, lightest quarter {np.mean([x[4] for x in g]):.2f}; a block more lean ends {c[1]:+.2f} +- {se:.2f};', 'settled whole %.0f%%, load of each %.0f%%, who %.0f%%' % tuple(100 * max(0, p[0]) / (max(0, p[0]) + p[1]) for p in parts))
