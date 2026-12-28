"""Graphs without a loop of pushes in which as few segments as possible have more than two partners: thin.py MOVES/CYCLE SIZE SECONDS SEED OUT_PREFIX [KEEP]
A partner costs about a block, and a ladder (two partners each) is light at every speed. Without a push loop somebody is only pulled, by as many others as it makes moves. Only looks at graphs, builds nothing. Writes OUT_PREFIX_k.t, the thinnest first, different in their numbers of partners or words."""
import collections, math, os, random, sys, time; sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), *4 * ['..'], 'tools')); import graphs
EXE = os.path.join(os.path.dirname(os.path.abspath(__file__)), *4 * ['..'], 'target/release/graph-construct.exe')
def partners(n, made):
    p = [set() for _ in range(n)]
    for (v, _), (_, s) in made.items(): p[v].add(s); p[s].add(v)
    return p
def loop(n, made):
    """Is there a loop of pushes?"""
    up = [set() for _ in range(n)]; [up[v].add(s) for (v, _), (k, s) in made.items() if k == 'push']; state = [0] * n
    def go(v):
        state[v] = 1
        for s in up[v]:
            if state[s] == 1 or state[s] == 0 and go(s): return True
        state[v] = 2; return False
    return any(state[v] == 0 and go(v) for v in range(n))
ROOTS = int(os.environ.get('ROOTS', 1))
def roots(n, made): pushed = {v for (v, _), (k, _) in made.items() if k == 'push'}; return [v for v in range(n) if v not in pushed]
def cost(n, made):
    """Partners above two, and how far the number of only pulled segments is from ROOTS. For a root its pullers are free, everybody else it moves counts."""
    p = partners(n, made); R = roots(n, made); m = max(collections.Counter(v for v, _ in made).values())
    return sum(max(0, len(p[v]) - (m if v in R else 2)) ** 1.5 for v in range(n)) + .02 * sum(len(x) for x in p) + 2 * abs(len(R) - ROOTS)
def options(S, words, v, t):
    return [(k, s) for k in ('push', 'pull') for s in range(len(words)) if s != v and t in S.by[k][words[s], words[v]]]
def search(S, n, seconds, rng):
    words = [rng.randrange(len(S.words)) for _ in range(n)]; made = {}
    for v in range(n):
        for t in S.moves(words[v]):
            o = [x for x in options(S, words, v, t) if x[0] == 'pull' or x[1] < v]
            if not o: return None
            made[v, t] = rng.choice(o)
    now = cost(n, made) if not loop(n, made) else 99; best = None; end = time.time() + seconds; began = time.time()
    while time.time() < end:
        T = 1.2 * (1 - (time.time() - began) / seconds) ** 2 + .02
        for _ in range(200):
            W, M = words, dict(made); v = rng.randrange(n)
            if rng.random() < .3:
                W = list(words); W[v] = rng.randrange(len(S.words)); [M.pop((v, t), None) for t in S.moves(words[v])]; bad = [(v, t) for t in S.moves(W[v])] + [x for x, (k, s) in M.items() if s == v and x[1] not in S.by[k][W[v], W[x[0]]]]
            else: bad = [(v, t) for t in S.moves(words[v]) if rng.random() < .5]
            p = partners(n, M)
            for x, t in bad:
                o = options(S, W, x, t)
                if not o: break
                near = [q for q in o if q[1] in p[x]]; M[x, t] = rng.choice(near if near and rng.random() < .6 else o)
            else:
                if loop(n, M): continue
                new = cost(n, M)
                if new <= now or rng.random() < math.exp((now - new) / T):
                    words, made, now = W, M, new
                    if (best is None or new < best[0] - 1e-9) and graphs.whole(S.graph((W, M))): best = new, list(W), dict(M)
    return best
if __name__ == '__main__':
    S = graphs.Space(EXE, *map(int, sys.argv[1].split('/'))); n, seconds, seed, out = int(sys.argv[2]), float(sys.argv[3]), int(sys.argv[4]), sys.argv[5]; rng = random.Random(seed); found = []; end = time.time() + seconds
    while time.time() < end:
        b = search(S, n, float(os.environ.get("EACH", 6)), rng)
        if b: p = sorted((len(x) for x in partners(n, b[2])), reverse=True); R = roots(n, b[2]); q = partners(n, b[2]); found.append((sum(max(0, len(q[v]) - 2) for v in range(n) if v not in R), p, b))
    found.sort(key=lambda x: x[:2])
    for k, (e, p, b) in enumerate(found[:int(sys.argv[6]) if len(sys.argv) > 6 else 3]): open(f'{out}_{seed}_{k}.t', 'w').write(graphs.text(S.graph(b[1:]))); print('roots', len(roots(n, b[2])), 'extra partners of the others', e, p, f'{out}_{seed}_{k}.t', flush=True)
