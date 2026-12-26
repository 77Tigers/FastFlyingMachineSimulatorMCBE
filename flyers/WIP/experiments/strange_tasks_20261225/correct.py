"""What the estimate gets wrong, learned per segment, for any speed. correct.py random EXE MINUTES NUMBER | fit
random: builds random graphs of all speeds (words in which all moves come in a row, and any others), twice each; appended to out/lessons.jsonl {graph, loads: [builds], from}. fit: how well does a correction learned on some graphs do on others: other kinds of graphs, other speeds?
`Correct(rows)` learns; `.loads(estimate, graph)` are the corrected loads."""
import collections, json, os, random, sys, time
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
def random_graph(rng, m, C, exe, can={}):
    import strange
    rows = rng.random() < .8
    if (m, C, rows) not in can: can[m, C, rows] = strange.table(exe, m, C, 1 if rows else 3)
    W, table = can[m, C, rows]
    for _ in range(400):
        words = [rng.randrange(len(W)) for _ in range(rng.randint(3, 10))]; g = strange.change((words, [{} for _ in words]), W, table, rng)
        for _ in range(rng.choice((0, 0, 10, 30))): g = g and strange.change(g, W, table, rng) or g
        if g and screen.whole(x := strange.as_graph(g, W)): return x
def main():
    if sys.argv[1] == 'random':
        exe, end, number = os.path.abspath(sys.argv[2]), time.time() + 60 * float(sys.argv[3]), int(sys.argv[4]); seen = sum(1 for _ in open(LESSONS)) if os.path.exists(LESSONS) else 0
        def one(k):
            if time.time() > end: return
            rng = random.Random(10 ** 6 + seen + k); m, C = [(2, 8), (3, 10), (4, 12), (3, 11), (2, 10), (5, 14)][k % 6]; g = random_graph(rng, m, C, exe); f = os.path.join(here, 'out', f'r{seen + k}')
            if g and (L := [l for s in (1, 2) if (l := screen.build(exe, g, 15000, s, f + f'_{s}'))]): open(LESSONS, 'a').write(json.dumps(dict(graph=screen.text(g), loads=L, how='random', speed=round(10 * m / C, 2))) + '\n')
        with ThreadPoolExecutor(4) as pool: list(pool.map(one, range(number)))
        print(sum(1 for _ in open(LESSONS)), 'lessons')
main() if __name__ == '__main__' else None
