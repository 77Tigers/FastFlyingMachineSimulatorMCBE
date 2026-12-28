"""Other graphs for a flyer whose links are only between segments that already are near each other in it, with fewer partners: near.py MOVES/CYCLE FLYER REACH SECONDS SEED OUT_PREFIX KEEP [WORDS=0]
Nearness: the fewest steps between two blocks (glue, power) of the two segments, at any tick of the cycle. WORDS: how often a step gives a segment another word. Any number of roots. Writes the graphs that are thinner than the flyer's own."""
import collections, itertools, json, math, random, subprocess, sys, time
from thin import graphs, EXE, loop, partners, roots
def distances(flyer, words):
    """Per pair of segments the fewest steps between their blocks, at the best tick."""
    w = json.loads(subprocess.run([EXE, 'world', flyer], capture_output=True, text=True, check=True).stdout); n = len(words); c = len(words[0]); cells = collections.defaultdict(list); [cells[s].append((y, z, x)) for s, _, y, z, x in w['cells']]
    made = [[sum(ch == '1' for ch in words[s][:t]) for t in range(c)] for s in range(n)]; D = [[99] * n for _ in range(n)]
    for a, b in itertools.combinations(range(n), 2):
        shift = {made[b][t] - made[a][t] for t in range(c)}
        D[a][b] = D[b][a] = min(abs(p[0] - q[0]) + abs(p[1] - q[1]) + abs(p[2] - q[2] - d) for p in cells[a] for q in cells[b] for d in shift)
    return D
def cost(n, made):
    """Partners above two; above that twice as much for the third one. A root (only pulled) may have M: it cannot do with less."""
    m = max(collections.Counter(v for v, _ in made).values()); R = set(roots(n, made)); return sum(max(0, len(p) - m) * 3 if v in R else max(0, len(p) - 2) + 2 * max(0, len(p) - 3) for v, p in enumerate(partners(n, made)))
HOT = float(__import__("os").environ.get("HOT", 1.5))
if __name__ == '__main__':
    speed, flyer, reach, seconds, seed, out, keep = sys.argv[1], sys.argv[2], int(sys.argv[3]), float(sys.argv[4]), int(sys.argv[5]), sys.argv[6], int(sys.argv[7]); other = float(sys.argv[8]) if len(sys.argv) > 8 else 0
    S = graphs.Space(EXE, *map(int, speed.split('/'))); rng = random.Random(seed); g = graphs.read(EXE, flyer); words, made = S.inner(g); n = len(words); D = distances(flyer, g[0]); start = (list(words), dict(made)); first = cost(n, made); links = {(v, s) for (v, _), (_, s) in made.items()}
    print('links of the flyer by distance', dict(sorted(collections.Counter(D[v][s] for v, s in links).items())), 'pairs within reach', sum(D[a][b] <= reach for a in range(n) for b in range(a)), 'own cost', first, flush=True)
    ok = lambda v, s: s != v and (D[v][s] <= reach or (v, s) in links or (s, v) in links); found = {}; end = time.time() + seconds
    while time.time() < end:
        words, made = list(start[0]), dict(start[1]); now = first
        for step in range(6000):
            T = HOT * (1 - step / 6000) + .05; W, M = words, dict(made); v = rng.randrange(n)
            if rng.random() < other: W = list(words); W[v] = rng.randrange(len(S.words)); [M.pop((v, t), None) for t in S.moves(words[v])]; todo = [(v, t) for t in S.moves(W[v])] + [x for x, (k, s) in M.items() if s == v and x[1] not in S.by[k][W[v], W[x[0]]]]
            else: todo = [(v, t) for t in S.moves(words[v]) if rng.random() < .5]
            for x, t in todo:
                o = [(k, s) for k in ('push', 'pull') for s in range(n) if ok(x, s) and t in S.by[k][W[s], W[x]]]
                if not o: break
                M[x, t] = rng.choice(o)
            else:
                if loop(n, M): continue
                new = cost(n, M)
                if new <= now or rng.random() < math.exp((now - new) / T): words, made, now = W, M, new
                if now < first and step > 3000 and graphs.whole(S.graph((words, made))):
                    changed = sum(made.get(k) != q for k, q in start[1].items()); found[graphs.text(S.graph((words, made)))] = (now, changed, len(roots(n, made)))
    top = sorted(found.items(), key=lambda x: (x[1][0], x[1][1])); print('fewest changes', sorted((x[1][1], x[1][0], x[1][2]) for x in found.items())[:6], 'roots', dict(collections.Counter(x[2] for x in found.values()))); print(len(found), 'thinner graphs; (cost, moves changed, roots)', [x[1] for x in top[:12]], flush=True)
    pick = top[:keep // 2] + sorted(found.items(), key=lambda x: (x[1][1], x[1][0]))[:keep - keep // 2]
    for k, (T, _) in enumerate(dict(pick).items()): open(f'{out}_{seed}_{k}.t', 'w').write(T)
