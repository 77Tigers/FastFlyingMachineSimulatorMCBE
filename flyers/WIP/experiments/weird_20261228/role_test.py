"""Do the roles of its segments say how light a graph gets, better than its burden? role_test.py SPEED [GRAPHS]
Half of the graphs of the database make the table (per role a low quantile of its loads), the other half is asked: rank correlation with the lightest level that each graph got."""
import collections, os, random, sys; import numpy as np; from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, *4 * ['..']); sys.path[:0] = [HERE, os.path.join(ROOT, 'flyers/data'), os.path.join(ROOT, 'tools')]; import graphs, next_step, roles; from builds import Builds; from scipy.stats import spearmanr
def quantiles(some, q):
    all_ = collections.defaultdict(list)
    for (words, arrows), builds in some:
        for loads in builds:
            for r, l in zip(roles.roles(arrows, len(loads)), loads): all_[r].append(l)
    return {r: (float(np.quantile(l, q)), len(l)) for r, l in all_.items()}
if __name__ == '__main__':
    speed, many = float(sys.argv[1]), int(sys.argv[2]) if len(sys.argv) > 2 else 400; exe = os.path.join(ROOT, 'target/release/gc-tube.exe'); by = {}
    for (words, arrows), loads, how in Builds().rows(speed=speed):
        if loads and words and not str(how).endswith('?') and len(words) > 7 and max(loads) < 20: by.setdefault((tuple(words), tuple(sorted(arrows.items()))), []).append(loads)
    rng = random.Random(1); all_ = [((k[0], dict(k[1])), v) for k, v in by.items()]; rng.shuffle(all_); half = len(all_) // 2; print(len(all_), 'graphs'); table, ask = all_[:half], [x for x in all_[half:] if len(x[1]) >= 2][:many]
    level = [min(map(next_step.level, v)) for _, v in ask]
    with ThreadPoolExecutor(6) as pool: est = list(pool.map(lambda x: graphs.estimate(exe, (list(x[0][0]), {k: int(c) for k, c in x[0][1].items()})), ask))
    burden = np.array([e['burden'] if e else 99 for e in est]); strain = np.array([sum(e['strain']) if e else 0 for e in est]); print('burden', round(spearmanr(burden, level)[0], 3), 'of', len(ask))
    for q in (.02, .1, .25, .5):
        t = quantiles(table, q); known = np.array([sum(r in t for r in roles.roles(a, len(w))) == len(w) for (w, a), _ in ask])
        for base in (2, 3, 5):
            s = np.array([np.log(sum(base ** t.get(r, (20, 0))[0] for r in roles.roles(a, len(w)))) / np.log(base) for (w, a), _ in ask]); print(q, base, 'roles', round(spearmanr(s, level)[0], 3), 'both', round(spearmanr(s + burden, level)[0], 3), 'all roles known', known.mean().round(2), 'among those', round(spearmanr(s[known], np.array(level)[known])[0], 3), 'burden there', round(spearmanr(burden[known], np.array(level)[known])[0], 3))
