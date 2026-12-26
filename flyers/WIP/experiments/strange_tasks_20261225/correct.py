"""What the estimate gets wrong, learned per segment, for any speed. correct.py learn EXE MINUTES | fit EXE [NUMBER from the database]
learn: builds graphs like those that searches have to choose between, twice each, at six speeds: what a search by the estimate has at a random moment (often with one of the restraints of strange.py), and small changes to light graphs that are known (flyers/data/builds.py), a few quite random ones. Appended to out/lessons.jsonl {graph, loads: [builds], how, speed}. fit: how well does a correction learned on some graphs do on others: other kinds of graphs, other speeds?
`Correct(rows)` learns; `.loads(estimate, graph)` are the corrected loads."""
import collections, json, os, random, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
import numpy as np
here = os.path.dirname(os.path.abspath(__file__)); sys.path.append(os.path.join(here, '..', 'joined_engines_20261225')); import screen
LESSONS = os.path.join(here, 'out', 'lessons.jsonl'); WHAT = ['glue', 'redstone', 'pistons', 'power', 'length past 1', 'moved by so many', 'moves so many', 'moves it makes', 'its moves that are pulls', 'both ways with so many', 'partners in all', 'most partners of a partner', 'moves of the cycle', 'one']
def features(e, g):
    """Per segment what may make it heavier than the estimate thinks. Moves are counted in cycles' worth, so that speeds can be compared."""
    words, a = g; n, m, C = len(words), words[0].count('1'), len(words[0]); by, to, gives, pulls = [set() for _ in words], [set() for _ in words], [0] * n, [0] * n
    for (v, k, s), c in a.items(): by[v].add(s); to[s].add(v); gives[s] += c; pulls[v] += c * (k == 'pull')
    near = [by[i] | to[i] for i in range(n)]
    return [[p['glue'], p['redstone'], p['pistons'], p['power'], e['extra'][i], len(by[i]), len(to[i]), gives[i], pulls[i], len(by[i] & to[i]), len(near[i]), max(map(len, (near[j] for j in near[i])), default=0), 10 * m / C, 1] for i, p in enumerate(e['parts'])]
class Correct:
    def __init__(self, rows, strong=30.0):
        """rows: (estimate, graph, builds). Every graph counts the same."""
        X, y, w = [], [], []
        for e, g, builds in rows:
            f = features(e, g); X += f; y += list(np.mean(builds, 0) - np.array(e['loads'])); w += [1 / len(f)] * len(f)
        X, y, w = np.array(X, float), np.array(y, float), np.array(w); self.mean, self.wide = X.mean(0), X.std(0) + 1e-9; self.mean[-1], self.wide[-1] = 0, 1; Z = self.more((X - self.mean) / self.wide); A = (Z * w[:, None]).T @ Z + strong * w.mean() * np.eye(Z.shape[1]); self.c = np.linalg.solve(A, (Z * w[:, None]).T @ y)
    def more(self, Z): return Z
    def loads(self, e, g): return np.array(e['loads']) + self.more((np.array(features(e, g), float) - self.mean) / self.wide) @ self.c
class Squares(Correct):
    """Also with the products of any two: a third partner may cost more than a second one."""
    def more(self, Z): i, j = np.triu_indices(Z.shape[1] - 1); return np.concatenate([Z, Z[:, i] * Z[:, j]], 1)
def ask(exe, g):
    screen.loads_of(exe, g); return screen.open_ones.last
SPEEDS = [(2, 8), (3, 10), (4, 12), (4, 12), (3, 10), (2, 8), (3, 11), (2, 10), (5, 14)]
class Sampler:
    def __init__(self, exe):
        import strange; sys.path.append(os.path.join(here, '..', '..', '..', 'data')); import builds
        self.exe, self.strange, self.tables, self.lock = exe, strange, {}, threading.Lock(); light = collections.defaultdict(dict)
        for (w, a), l, _ in builds.Builds().rows():
            k = (w[0].count('1'), len(w[0])); t = screen.text((w, a)); light[k][t] = min(light[k].get(t, 99), max(l)) if len(w) <= 14 else 99
        self.light = {k: [t for t, _ in sorted(L.items(), key=lambda x: x[1])[:max(10, min(300, len(L) // 5))]] for k, L in light.items()}
    def table(self, m, C):
        with self.lock:
            if (m, C) not in self.tables: self.tables[m, C] = self.strange.table(self.exe, m, C)
            return self.tables[m, C]
    def one(self, rng, m, C):
        """(graph, how it was found)"""
        S, (W, can) = self.strange, self.table(m, C); r = rng.random(); value = lambda g: screen.estimate(self.exe, S.as_graph(g, W)) if screen.whole(S.as_graph(g, W)) else 60
        if r < .45 and self.light.get((m, C)):
            words, arrows = S.read(rng.choice(self.light[m, C])); names = {w.replace('m', '1').replace('.', '0'): i for i, w in enumerate(W)}
            if all(w in names for w in words):  # its arrows as one source per tick, any that fit
                ids = [names[w] for w in words]; jobs = [{} for _ in ids]; left = dict(arrows)
                for v in range(len(ids)):
                    for t in S.ticks(W, ids[v]):
                        who = [(k, s) for (x, k, s), c in left.items() if x == v and c > 0 and (k, ids[s]) in can[ids[v], t]]
                        if who: jobs[v][t] = rng.choice(who); left[v, *jobs[v][t]] -= 1
                g = S.change((ids, jobs), W, can, rng); [g := S.change(g, W, can, rng) or g for _ in range(rng.randint(0, 3)) if g]
                if g and screen.whole(S.as_graph(g, W)): return S.as_graph(g, W), 'change of a light one'
        g = None
        while g is None: words = [rng.randrange(len(W)) for _ in range(rng.randint(4, 9))]; g = S.change((words, [{} for _ in words]), W, can, rng)
        name = rng.choice(list(S.TASKS)) if rng.random() < .5 else 'free'; wrong = S.TASKS[name]; long = 0 if r > .95 else int(np.exp(rng.uniform(np.log(5), np.log(150 if m < 4 else 60)))); v = value(g) + 4 * wrong(g, W)
        for k in range(long):
            h = S.change(g, W, can, rng)
            if h is None: continue
            x = value(h) + 4 * wrong(h, W)
            if x < v or rng.random() < np.exp((v - x) / (.8 * (1 - k / long) + .05)): g, v = h, x
        return (S.as_graph(g, W), f'search {name}, {long}') if screen.whole(S.as_graph(g, W)) else (None, '')
def main():
    if sys.argv[1] == 'fit': fit(os.path.abspath(sys.argv[2]), int((sys.argv[3:] or [1500])[0]))
    if sys.argv[1] == 'learn':
        exe, end = os.path.abspath(sys.argv[2]), time.time() + 60 * float(sys.argv[3]); P = Sampler(exe); seen = sum(1 for _ in open(LESSONS)) if os.path.exists(LESSONS) else 0
        def work(k):
            rng = random.Random(7 * 10 ** 6 + 1000 * seen + k); n = 0
            while time.time() < end:
                m, C = rng.choice(SPEEDS); g, how = P.one(rng, m, C); n += 1; f = os.path.join(here, 'out', f'l{seen}_{k}')
                if g and (L := [l for s in (1, 2) if (l := screen.build(exe, g, 20000, s, f))]): open(LESSONS, 'a').write(json.dumps(dict(graph=screen.text(g), loads=L, how=how, speed=round(10 * m / C, 2), steps=20000 * len(g[0]) // 10)) + '\n')
        with ThreadPoolExecutor(5) as pool: list(pool.map(work, range(5)))
        print(sum(1 for _ in open(LESSONS)), 'lessons')
def ranks(a, b): r = lambda x: np.argsort(np.argsort(x)); return np.corrcoef(r(np.array(a)), r(np.array(b)))[0, 1]
def fit(exe, most=1500):
    """Estimates of all lessons, and of some more graphs from the database, then: learned on the others, how well does it do on one speed, or on one kind of graph?"""
    path = os.path.join(here, 'out', 'asked.jsonl'); known = {r['graph']: r['e'] for r in screen.rows_of(path)}; rows = []; import strange; sys.path.append(os.path.join(here, '..', '..', '..', 'data')); import builds
    for r in screen.rows_of(LESSONS): rows.append((r['graph'], r['loads'], 'random' if r['how'] == 'random' else 'change' if r['how'].startswith('change') else r['how'].split(',')[0], r['speed']))
    P, B = (json.load(open(os.path.join(here, n))) for n in ('predictions.json', 'built.json'))
    for k, L in P.items():
        for p, b in zip(L, B.get(k, {}).get('built', [])):
            if b: rows.append((p['text'], b, 'found by the estimate', float(k.split('|')[1])))
    old = collections.defaultdict(list)
    for (w, a), l, how in builds.Builds().rows():
        if len(w) <= 14: old[screen.text((w, a))].append(l)
    have = {r[0] for r in rows}; some = sorted(t for t in old if t not in have); some = random.Random(1).sample(some, min(most, len(some)))  # never by what came out: such graphs look as if the estimate was right; rows += [(t, old[t][:4], 'database', round(10 * (w := strange.read(t)[0][0]).count('1') / len(w), 2)) for t in some]
    new = [r[0] for r in rows if r[0] not in known]; lock = threading.Lock()
    def one(t):
        e = ask(exe, strange.read(t))
        with lock: known[t] = e; open(path, 'a').write(json.dumps(dict(graph=t, e=e and {k: e[k] for k in ('loads', 'extra', 'parts', 'expected', 'pl')})) + '\n')
    with ThreadPoolExecutor(8) as pool: list(pool.map(one, new))
    D = [(known[t], strange.read(t), b, kind, speed) for t, b, kind, speed in rows if known.get(t)]; print(len(D), 'graphs', collections.Counter(d[4] for d in D), collections.Counter(d[3] for d in D).most_common(9)); real = [float(np.mean([screen.worth(l) for l in d[2]])) for d in D]; plain = [screen.worth(d[0]['loads']) for d in D]
    models = {'straight': lambda R: Correct(R), 'with products': lambda R: Squares(R, 100.0)}; said = {n: [None] * len(D) for n in models}
    for what, key in (('speed', 4), ('kind', 3)):
        print(f'\nleft out: one {what} at a time. Built minus said, and its rms, and the rank correlation'); all_ = {n: [] for n in ['estimate', *models]}
        for g in sorted({d[key] for d in D}, key=str):
            I = [i for i, d in enumerate(D) if d[key] == g]
            if len(I) < 12: continue
            rest = [D[i][:3] for i in range(len(D)) if D[i][key] != g]; line = f'  {str(g)[:30]:30} {len(I):5} | estimate {np.mean([real[i] - plain[i] for i in I]):+.1f} rms {np.sqrt(np.mean([(real[i] - plain[i]) ** 2 for i in I])):.1f} rank {ranks([plain[i] for i in I], [real[i] for i in I]):.2f}'; all_['estimate'] += [real[i] - plain[i] for i in I]
            for n, make in models.items():
                M = make(rest); p = [screen.worth(list(M.loads(D[i][0], D[i][1]))) for i in I]; all_[n] += [real[i] - x for i, x in zip(I, p)]; line += f' | {n} {np.mean([real[i] - x for i, x in zip(I, p)]):+.1f} rms {np.sqrt(np.mean([(real[i] - x) ** 2 for i, x in zip(I, p)])):.1f} rank {ranks(p, [real[i] for i in I]):.2f}'
            print(line, flush=True)
        print('  all, rms:', {n: round(float(np.sqrt(np.mean(np.square(v)))), 2) for n, v in all_.items()})
    M = Correct([d[:3] for d in D]); print('\nstraight, blocks more per usual step of each:', {w: round(float(c), 2) for w, c in sorted(zip(WHAT, M.c), key=lambda x: -abs(x[1]))})
main() if __name__ == '__main__' else None
