"""Which functions of an early flyer, that small changes leave (almost) as they are, tell how light it ends? topology.py BLOCKS.jsonl .. (from fate_blocks.py)
Every function gets the blocks and gives one number. What counts is what it says beyond the weight, on graphs that it was not learned from."""
import collections, itertools, json, math, os, sys
import numpy as np
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), *4 * ['..'], 'tools'))
import graphs


class Flyer:
    def __init__(self, r):
        self.words, arrows = graphs.parse(r['text']); self.n = len(self.words); self.loads = np.array(r['loads'], float)
        self.partners = {frozenset((v, s)) for v, _, s in arrows}
        self.arrows = [(v, s) for v, _, s in arrows]
        self.of = [[] for _ in range(self.n)]
        for s, _, y, z, x in r['cells']: self.of[s].append((y, z, x))
        self.pistons = r['pistons']
        self.at = {c: s for s, cells in enumerate(self.of) for c in cells}
        self.solid = set(self.at) | {tuple(p[2:]) for p in self.pistons}
        self.needed = collections.defaultdict(set)
        for s, *c in r['needed']: self.needed[s].add(tuple(c))
        # A segment is where its pistons are too: loose flyers have few blocks.
        self.places = [list(c) for c in self.of]
        for v, s, *c in self.pistons: self.places[v].append(tuple(c)); self.places[s].append(tuple(c))
        self.middle = np.array([np.mean(p, 0) if p else (0, 0, 0) for p in self.places])
        top = self.loads.max(); self.heavy = 1.6 ** (self.loads - top); self.heavy /= self.heavy.sum()
        near = collections.defaultdict(set)
        for (y, z, x), s in self.at.items():
            for d in ((1, 0, 0), (0, 1, 0), (0, 0, 1)):
                t = self.at.get((y + d[0], z + d[1], x + d[2]))
                if t is not None and t != s: near[s].add(t); near[t].add(s)
        self.near = near
        lanes = collections.defaultdict(list)
        for (y, z, x), s in self.at.items(): lanes[y, z].append((x, s))
        self.lanes = {k: [s for _, s in sorted(v)] for k, v in lanes.items()}
        self.starts = [next(t for t in range(len(w)) if w[t] == '1' and w[t - 2] == '0') if '0' in w else 0 for w in self.words]


pairs = lambda f: list(itertools.combinations(range(f.n), 2))
box = lambda p: (np.min(p, 0), np.max(p, 0))


def partners_touch(f): return sum(b in f.near[a] for a, b in map(tuple, f.partners)) / len(f.partners)
def strangers_touch(f): return sum(len([b for b in f.near[a] if frozenset((a, b)) not in f.partners]) for a in range(f.n)) / 2 / f.n
def strangers_of_heavy(f): return sum(f.heavy[a] * len([b for b in f.near[a] if frozenset((a, b)) not in f.partners]) for a in range(f.n))
def loops(f): return (sum(map(len, f.near.values())) / 2 - f.n + 1) / f.n
def crossings(f):  # of the arrows between the middles of the segments, seen from the front
    side = lambda p, q, r: np.sign((q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0]))
    m, n = f.middle, 0
    for (a, b), (c, d) in itertools.combinations(map(tuple, f.partners), 2):
        if len({a, b, c, d}) == 4: n += side(m[a], m[b], m[c]) != side(m[a], m[b], m[d]) and side(m[c], m[d], m[a]) != side(m[c], m[d], m[b])
    return n / f.n
def boxes_of_strangers(f):  # how many boxes overlap though the two have nothing to do with each other
    b = [box(p) for p in f.places]
    return sum((np.maximum(b[i][0], b[j][0]) <= np.minimum(b[i][1], b[j][1])).all() for i, j in pairs(f) if frozenset((i, j)) not in f.partners) / f.n
def same_lane(f): return sum(len(set(l)) - 1 for l in f.lanes.values()) / f.n
def lane_turns(f):  # A B A in one lane: neither can leave
    n = 0
    for l in f.lanes.values():
        l = [k for k, _ in itertools.groupby(l)]; n += len(l) - len(set(l))
    return n / f.n
def trapped(f):  # segments between a heavy one and the outside, seen from the front, the cheapest way out
    lanes = {(y, z) for y, z, _ in f.solid}; taken = collections.defaultdict(set)
    for (y, z, x), s in f.at.items(): taken[y, z].add(s)
    out = 0
    for s in range(f.n):
        todo, seen = [(0, c) for c in {(y, z) for y, z, _ in f.of[s]}], set(); best = 0
        while todo:
            todo.sort(); d, c = todo.pop(0)
            if c in seen: continue
            seen.add(c)
            if c not in lanes: best = d; break
            for e in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                k = c[0] + e[0], c[1] + e[1]; todo.append((d + len(taken[k] - {s}), k))
        out += f.heavy[s] * best
    return out
def middle_out(f):  # how far the heavy ones are from the axis, against all
    m = f.middle[:, :2] - np.mean([c[:2] for c in f.solid], 0); r = np.hypot(*m.T)
    return float(f.heavy @ r / r.mean())
def winding(f):  # turns around the axis, along the pushes and pulls in the order of their starts
    m = f.middle[:, :2] - f.middle[:, :2].mean(0); a = np.arctan2(m[:, 0], m[:, 1]); t = 0
    for v, s in f.arrows:
        later = (f.starts[v] - f.starts[s] + len(f.words[0]) // 2) % len(f.words[0]) - len(f.words[0]) // 2
        t += np.sign(later) * math.remainder(a[v] - a[s], 2 * math.pi)
    return abs(t) / len(f.arrows)
def twist_mix(f):  # how evenly left and right turns mix: 1 is all the same way
    m = f.middle[:, :2] - f.middle[:, :2].mean(0); a = np.arctan2(m[:, 0], m[:, 1]); t = [math.remainder(a[v] - a[s], 2 * math.pi) for v, s in f.arrows]
    return abs(sum(np.sign(t))) / len(t)
def tree_ends(f):  # ends of the shortest tree over what a heavy segment needs
    out = 0
    for s in range(f.n):
        c = sorted(f.needed[s]);
        if len(c) < 3: continue
        inn, deg, left = {c[0]}, collections.Counter(), set(c[1:])
        while left:
            _, a, b = min((sum(abs(i - j) for i, j in zip(a, b)), a, b) for a in inn for b in left); inn.add(b); left.remove(b); deg[a] += 1; deg[b] += 1
        out += f.heavy[s] * sum(v == 1 for v in deg.values())
    return out
def tree_long(f):  # and how long it is, against its box
    out = 0
    for s in range(f.n):
        c = sorted(f.needed[s])
        if len(c) < 2: continue
        inn, left, d = {c[0]}, set(c[1:]), 0
        while left:
            e, b = min((sum(abs(i - j) for i, j in zip(a, b)), b) for a in inn for b in left); inn.add(b); left.remove(b); d += e
        lo, hi = box(c); out += f.heavy[s] * (d - (hi - lo).sum())
    return out
def stress(f):  # does distance in space go with distance in the graph?
    D = np.full((f.n, f.n), 99.); np.fill_diagonal(D, 0)
    for a, b in map(tuple, f.partners): D[a, b] = D[b, a] = 1
    for k in range(f.n): D = np.minimum(D, D[:, k:k + 1] + D[k:k + 1])
    i, j = np.triu_indices(f.n, 1); return -float(np.corrcoef(D[i, j], np.linalg.norm(f.middle[i] - f.middle[j], axis=1))[0, 1])
def partners_far(f): return float(np.mean([np.linalg.norm(f.middle[v] - f.middle[s]) for v, s in f.arrows]))
def farthest_partner(f): return float(max(np.linalg.norm(f.middle[v] - f.middle[s]) for v, s in f.arrows))
def order_along(f):  # does who starts earlier sit further ahead?
    return float(np.mean([np.sign(f.middle[v][2] - f.middle[s][2]) * np.sign((f.starts[v] - f.starts[s] + len(f.words[0]) // 2) % len(f.words[0]) - len(f.words[0]) // 2) for v, s in f.arrows]))
def round_front(f):  # 1 is a round cross-section
    m = np.array([c[:2] for c in f.solid], float); e = np.linalg.eigvalsh(np.cov(m.T)); return float(e[0] / e[1])


TESTS = [partners_touch, strangers_touch, strangers_of_heavy, loops, crossings, boxes_of_strangers, same_lane, lane_turns, trapped, middle_out, winding, twist_mix, tree_ends, tree_long, stress, partners_far, farthest_partner, order_along, round_front]


def main():
    rows = [r for log in sys.argv[1:] for r in graphs.rows_of(log)]
    end = lambda l: math.log(sum(1.6 ** x for x in l), 1.6)
    y = np.array([np.mean([end(e) for e in r['ends']]) for r in rows]); names = sorted({r['text'] for r in rows}); G = np.array([names.index(r['text']) for r in rows])
    noise = np.mean([np.var([end(e) for e in r['ends']], ddof=1) / len(r['ends']) for r in rows])
    old = list(rows[0]['features'])
    X = np.array([[*r['features'].values(), *(t(f) for t in TESTS)] for r in rows for f in [Flyer(r)]]); every = old + [t.__name__ for t in TESTS]
    def centre(v): return np.stack([v[i] - v[G == g].mean(0) for i, g in enumerate(G)])
    Y, X = centre(y[:, None])[:, 0], centre(X); X = X[:, X.std(0) > 1e-9] / X.std(0)[X.std(0) > 1e-9] if (X.std(0) > 1e-9).all() else X / np.maximum(X.std(0), 1e-9)
    def across(some, ridge=20):
        said = np.zeros(len(Y))
        for g in set(G):
            A = X[G != g][:, some]; said[G == g] = X[G == g][:, some] @ np.linalg.solve(A.T @ A + ridge * np.eye(len(some)), A.T @ Y[G != g])
        return float(np.corrcoef(said, Y)[0, 1])
    w = every.index('weight'); base = across([w]); print(f'{len(rows)} flyers of {len(names)} graphs. The weight alone goes with the end {base:.3f}, the most that is possible {math.sqrt(1 - noise / Y.var()):.2f}')
    table = []
    for k, name in enumerate(every):
        if k == w: continue
        A = X[:, [w, k]]; c, *_ = np.linalg.lstsq(A, Y, rcond=None); r = Y - A @ c; se = math.sqrt(r.var() * np.linalg.pinv(A.T @ A)[1, 1]) + 1e-12
        same = sum(np.sign(np.linalg.lstsq(A[G == g], Y[G == g], rcond=None)[0][1]) == np.sign(c[1]) for g in set(G)); table.append((across([w, k]) - base, name, c[1] / se, same))
    for more, name, t, same in sorted(table, reverse=True): print(f"  {name:20}{'' if name in old else 'new':4} {more:+.3f} with the weight; {t:+.1f} se, more is {'heavier' if t > 0 else 'lighter'} at the end, in {same} of {len(names)} graphs")
    chosen = [w]  # the best together, one after the other
    while True:
        more, k = max((across(chosen + [k]), k) for k in range(len(every)) if k not in chosen)
        if more < across(chosen) + .003: break
        chosen.append(k); print(f'  together with {every[k]}: {more:.3f}')


if __name__ == '__main__': main()
