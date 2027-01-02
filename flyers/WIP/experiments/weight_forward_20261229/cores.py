"""Different backs at 3.33 bps: cores.py [LIMIT 13] [MOST 25]. The heavy part of the lightest builds (segments above LIMIT, and the arrows among them) names the core; per core the fewest blocks too many, how many graphs, its size."""
import collections, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.append(os.path.join(HERE, '..', '..', '..', 'data')); import builds
limit, most = int(sys.argv[1]) if len(sys.argv) > 1 else 13, int(sys.argv[2]) if len(sys.argv) > 2 else 25; best = {}
for (w, a), l, h in builds.Builds().rows(3.33):
    if len(l) != len(w): continue
    many = sum(max(0, x - limit) for x in l)
    if many <= most:
        k = (tuple(w), tuple(sorted(a.items())))
        if k not in best or many < best[k][0]: best[k] = (many, l)
cores = collections.defaultdict(list)
for (w, a), (many, l) in best.items():
    H = [i for i in range(len(w)) if l[i] > limit]; got = lambda i: (sum(m for (v, k, _), m in a if v == i and k == 'push'), sum(m for (v, k, _), m in a if v == i and k == 'pull'), sum(m for (_, k, s), m in a if s == i and k == 'push'), sum(m for (_, k, s), m in a if s == i and k == 'pull'))
    name = tuple(sorted((got(v), got(s), k, m) for (v, k, s), m in a if v in H and s in H)); cores[name].append((many, len(w), l, w, a, H))
print(len(best), 'graphs,', len(cores), 'cores')
for name, v in sorted(cores.items(), key=lambda c: min(x[:2] for x in c[1]))[:25]:
    m, n, l, w, a, H = min(v, key=lambda x: x[:2]); print(f'{m:3} too many, {len(v):4} graphs, {n} segments, heavy {len(H)}, PL{max(l)}, {len(name)} arrows inside;', 'got/makes', ' '.join('%d%d/%d%d' % (sum(m for (x, k, _), m in a if x == i and k == 'push'), sum(m for (x, k, _), m in a if x == i and k == 'pull'), sum(m for (_, k, s), m in a if s == i and k == 'push'), sum(m for (_, k, s), m in a if s == i and k == 'pull')) for i in sorted(H, key=lambda i: -l[i])))
