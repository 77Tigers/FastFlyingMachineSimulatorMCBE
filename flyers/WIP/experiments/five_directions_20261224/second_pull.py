"""Where could a segment stand that pulls a mmmmww segment in its first, second or third move without any reach? second_pull.py EXE [LINKS]
Follows chains of pushes from the back (any words of 4 moves in 12 ticks) and adds up the steps of the law of reaching back (NOTES.md, 7). A link has to be able to push at least 3 of the 4 moves.
Prints chains whose end can make the wanted pull, and how many blocks it is off: 0 needs no reach."""
import sys, itertools, collections, os
from concurrent.futures import ThreadPoolExecutor
import paper as P
C = 12; links = int(sys.argv[2]) if sys.argv[2:] else 2
words = [''.join('1' if t in p else '0' for t in range(C)) for p in itertools.combinations(range(C), 4) if all((b - a) % C >= 2 for a, b in zip(p, p[1:] + p[:1]))]
turn = lambda w, k: w[k:] + w[:k]
mean = lambda w: sum(w[:t].count('1') - 4 * t / C for t in range(C)) / C
def norm(v): k = min(range(C), key=lambda k: turn(v, k)); return turn(v, k), k
def steps(v, s):
    """kind -> move (tick) -> the steps from the glue of s that brings the piston to the glue of v that it moves."""
    low, k = norm(v); got = {}
    a = low; b = turn(s, k); shift = mean(a) - mean(b)
    for t, kind, contact, ticks in P.options(a, b):
        for _, by in ticks:
            for w, x in by:
                if w == 's': got.setdefault(kind, {}).setdefault((t + k) % C, set()).add(round(contact - x + shift, 2))
    return got
def kind_of(w):
    p = [t for t in range(C) if w[t] == '1']; r = [(b - a) % C - 2 for a, b in zip(p, p[1:] + p[:1])]; i = min(range(4), key=lambda i: r[i:] + r[:i]); return ''.join(map(str, r[i:] + r[:i])) + '@' + str(p[i])
if __name__ == '__main__':
    lows = sorted({norm(w)[0] for w in words})
    with ThreadPoolExecutor(8) as pool: list(pool.map(lambda j: P.options(*j), [(a, b) for a in lows for b in words if a != b]))
    A = '101010100000'; push = collections.defaultdict(list)
    for v in words:
        for s in words:
            if v == s: continue
            g = steps(v, s).get('push', {})
            if len(g) >= 3: push[s].append((v, len(g), sorted({x for q in g.values() for x in q})))
    print(len(words), 'words of', len(lows), 'kinds,', sum(map(len, push.values())), 'links of 3 or 4 pushes')
    ends = {(A, 0.0): ()}; front = dict(ends)
    for _ in range(links):
        new = {}
        for (s, x), way in front.items():
            for v, n, st in push[s]:
                for step in st:
                    key = (v, round(x + step, 2))
                    if key not in ends and key not in new: new[key] = way + (f'{kind_of(v)}(push {n}, {step:+})',)
        ends.update(new); front = new
    for t in (6, 2, 0, 4):
        best = []
        for (s, x), way in ends.items():
            if s == A: continue
            for step in steps(A, s).get('pull', {}).get(t, ()): best.append((round(abs(x + step), 2), len(way), x + step, way))
        best.sort(key=lambda b: b[:2]); print(f'\npull in move {t // 2 + 1}: {len(best)} ends'); [print('  off', f'{b[2]:+.2f}', ' -> '.join(b[3])) for b in best[:12]]
