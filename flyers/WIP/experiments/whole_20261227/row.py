"""Fans with more freedom: a root R that is only pulled, and a row of segments, each beside the next. Every segment of the row is moved by the one before, the one after or R; R is pulled by M of the first WINDOW of the row. The row ends as a ladder.
row.py MOVES/CYCLE WINDOW LADDER SEED/PARTS SECONDS OUT_PREFIX KEEP [MOST]   MOST: at most so many partners more than two in all (a fan with M in a row has 2 + M - 1). Exhaustive for the core (PARTS runs share it), the ladder is drawn. Asks the estimate, writes the best KEEP."""
import collections, math, os, random, sys, time; from thin import graphs, EXE, loop, partners; from evolve import then; from fan import grow
ROOT, GIVE = (int(os.environ.get(x, 99)) for x in ('ROOT', 'GIVE'))  # the root gives at most so many moves, the others of the core at most so many
def cores(S, m, window, part, parts):
    """(words, ways): the words of R, 1 .. window and the first of the ladder; who can make each move. R's pullers are chosen, the others open."""
    W = range(len(S.words)); turn = {min(S.words[w][i:] + S.words[w][:i] for i in range(0, len(S.words[w]), 2)) for w in W}; count = [0]
    can = {(k, s, v): S.by[k][s, v] for k in ('push', 'pull') for s in W for v in W}
    def ways(words, v):
        out = {}
        for t in S.moves(words[v]):
            o = [(k, s) for s in (0, v - 1, v + 1) if s != v and not (v == 1 and s == v - 1 and s != 0) for k in ('push', 'pull') if t in can[k, words[s], words[v]]]; o = list(dict.fromkeys(o))
            if not o: return None
            out[v, t] = o
        return out
    def go(words, free, made):
        k = len(words)
        if k == window + 2:
            if not free: yield words, made
            return
        if len(free) > window + 1 - k: return
        for w in W:
            if k == 2:
                count[0] += 1
                if count[0] % parts != part: continue
            if k == window + 1 and len(can['push', words[k - 1], w]) < m - 1: continue
            new = [*words, w]; more = ways(new, k - 1) if k > 1 else {}
            if more is None: continue
            for t in [None] + ([t for t in free if t in can['pull', w, words[0]]] if k <= window else []):
                yield from go(new, [x for x in free if x != t], {**made, **more, **({(0, t): [('pull', k)]} if t is not None else {})})
    for r in W:
        if S.words[r] in turn: yield from go([r], list(S.moves(r)), {})
if __name__ == '__main__':
    speed, window, length = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); part, parts = map(int, sys.argv[4].split('/')); seconds, out, keep = float(sys.argv[5]), sys.argv[6], int(sys.argv[7]); S = graphs.Space(EXE, *map(int, speed.split('/'))); m = int(speed.split('/')[0]); most = int(sys.argv[8]) if len(sys.argv) > 8 else 2 * m; rng = random.Random(part)
    began = time.time(); C = []
    for c in cores(S, m, window, part, parts):
        C.append(c)
        if time.time() - began > seconds / 3: break
    print(len(C), 'sets of words' + (' (time up, not all)' if time.time() - began > seconds / 3 else ''), 'choices', sum(math.prod(len(o) for o in c[1].values()) for c in C), flush=True); best = {}; ends = {}; seen = set(); rng.shuffle(C); looped = n = 0
    while C and time.time() - began < seconds:
        for i, (words, ways) in enumerate(C):
            if time.time() - began > seconds: break
            made = {x: rng.choice(o) for x, o in ways.items()}; key = (i, tuple(made.values()))
            if key in seen: continue
            seen.add(key)
            if loop(len(words), made): looped += 1; continue
            if sum(max(0, len(p) - 2) for p in partners(len(words), made)[:-1]) > most: continue
            gives = collections.Counter(s for _, s in made.values())
            if gives[0] > ROOT or max(gives[i] for i in range(window + 1)) > GIVE: continue
            f = next((f for _ in range(60) if (f := grow(S, m, words, made, window + 1 + length, rng, window + 1)) and not loop(len(f[0]), f[1])), None)
            if not f: continue
            g = S.graph(f)
            if not graphs.whole(g): continue
            l = graphs.loads_of(EXE, g); n += 1
            if l: best[graphs.text(g)] = (then(l), sum(max(0, len(p) - 2) for p in partners(len(f[0]), f[1])))
    top = sorted(best.items(), key=lambda b: b[1]); print(f'part {part}: {len(seen)} choices seen, {looped} with a push loop, {n} estimated; (level, then), extra partners:', [(round(b[1][0][0], 1), b[1][1]) for b in top[:8]], flush=True)
    for k, (T, b) in enumerate(top[:keep]): open(f'{out}_{part}_{k}.t', 'w').write(T)
