"""Fans: a root R that is only pulled, by one segment for each of its moves, a b c (d ..) in a row beside each other, and one ladder that grows out of the last. So R has as many partners as moves, a has 2, the others 3 and the ladder 2: the fewest that are possible without a loop of pushes.
fan.py MOVES/CYCLE LADDER SECONDS SEED OUT_PREFIX KEEP   finds all sets of words, draws who makes which move, asks the estimate, writes the best KEEP as OUT_PREFIX_SEED_k.t"""
import os, random, sys, time; from thin import graphs, EXE, loop, partners; from evolve import then
def cores(S, m):
    """All words of R, its pullers and the first of the ladder with which every move can be made by somebody beside: (words, {(v, t): [(kind, source), ..]}). R in one rotation only."""
    W = range(len(S.words)); turn = {min(S.words[w][i:] + S.words[w][:i] for i in range(0, len(S.words[w]), 2)) for w in W}; pull = lambda s, v: S.by['pull'][s, v]; push = lambda s, v: S.by['push'][s, v]
    def ways(words, v):
        """Who can make the moves of puller v, if the one after it is known."""
        out = {}
        for t in S.moves(words[v]):
            o = [(k, s) for s in {0, v - 1, v + 1} for k in ('push', 'pull') if t in S.by[k][words[s], words[v]]]
            if not o: return None
            out[v, t] = o
        return out
    def go(words, free, made):
        k = len(words)
        if k == m + 2: yield words, made; return
        for w in W:
            left = [None] if k == m + 1 else [t for t in free if t in pull(w, words[0])]
            if k == m + 1 and len(push(words[m], w)) < m - 1: continue
            for t in left:
                new = [*words, w]; more = ways(new, k - 1) if k > 1 else {}
                if more is None: break
                yield from go(new, [x for x in free if x != t], {**made, **more, **({(0, t): [('pull', k)]} if t is not None else {})})
    for r in W:
        if S.words[r] in turn: yield from go([r], list(S.moves(r)), {})
def grow(S, m, words, made, n, rng, start=None):
    """The core and a ladder up to n segments: each is pushed by the one before but for one move, that the next one makes. None if this try gave none."""
    words, made = list(words), dict(made); W = range(len(S.words))
    for k in range(start or m + 1, n):
        last = k + 1 == n; push = S.by['push'][words[k - 1], words[k]]; left = [t for t in S.moves(words[k]) if t not in push]
        if len(left) > (not last): return None
        if not last:
            o = [(w, t) for w in W for t in S.by['pull'][w, words[k]] if (not left or t in left) and len(S.by['push'][words[k], w]) >= m - (k + 2 < n)]
            if not o: return None
            w, t = rng.choice(o); words.append(w); made[k, t] = ('pull', k + 1)
        for t in S.moves(words[k]): made.setdefault((k, t), ('push', k - 1))
    return words, made
def draw(S, m, n, core, rng):
    words, ways = core; made = {x: rng.choice(o) for x, o in ways.items()}; f = grow(S, m, words, made, n, rng); return f if f and not loop(n, f[1]) else None
if __name__ == '__main__':
    speed, ladder, seconds, seed, out, keep = sys.argv[1], int(sys.argv[2]), float(sys.argv[3]), int(sys.argv[4]), sys.argv[5], int(sys.argv[6]); rng = random.Random(seed); S = graphs.Space(EXE, *map(int, speed.split('/'))); m = int(speed.split('/')[0]); best = {}; tried = n = 0; C = list(cores(S, m)); print(len(C), 'sets of words, choices of movers', sum(__import__('math').prod(len(o) for o in c[1].values()) for c in C), flush=True); end = time.time() + seconds
    while C and time.time() < end:
        f = draw(S, m, m + 1 + ladder, rng.choice(C), rng); tried += 1
        if not f: continue
        g = S.graph(f); T = graphs.text(g)
        if T in best or not graphs.whole(g): continue
        l = graphs.loads_of(EXE, g); n += 1
        if l: best[T] = (then(l), max(len(p) for p in partners(len(f[0]), f[1])), l)
    top = sorted(best.items(), key=lambda b: b[1][0]); print(f'{tried} drawn, {n} fans, {len(best)} estimated; levels', [round(b[1][0][0], 1) for b in top[:keep:max(1, keep // 12)]], flush=True)
    for k, (T, b) in enumerate(top[:keep]): open(f'{out}_{seed}_{k}.t', 'w').write(T)
