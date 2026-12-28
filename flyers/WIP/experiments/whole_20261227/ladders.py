"""Ladders for any speed. A back segment that is only pulled, two chains, and a tip that is only pushed (ladder.py is the one of N2). In a chain every segment is pushed `p` times by the one behind it and pulled `m - p` times by the one in front.
So that back and tip get m moves too, the other chain has m - p pushes and p pulls. Then EVERY segment gives as many moves as it gets, also at the back and at the front.
ladders.py MOVES CYCLE   prints how the words can go on along a chain (up to a shift in time)."""
import functools, itertools, json, subprocess, sys
from grow import EXE
@functools.cache
def options(m, c):
    d = json.loads(subprocess.run([EXE, 'options', str(m), str(c), str(c)], capture_output=True, text=True).stdout); word = [tuple(i for i, x in enumerate(w) if x == 'm') for w in d['words']]; by = {}
    for o in d['options']: by.setdefault((word[o['x']], word[o['y']], o['kind']), {}).setdefault(o['t'], set()).add(o['ahead'])
    return word, by
def turn(moves, d, c): return tuple(sorted((t + d) % c for t in moves))
def nexts(m, c, word, pushed):
    """The segment in front of one with this word that got the moves `pushed` from behind: (its word, the moves that it gets by a push from this one), it pulls the others of this one."""
    words, by = options(m, c); rest = [t for t in word if t not in pushed]; out = []
    for n in words:
        pull = by.get((n, word, 'pull'), {}); push = by.get((word, n, 'push'), {})
        if all(t in pull for t in rest): out += [(n, q) for q in itertools.combinations(sorted(push), len(pushed))]
    return out
def graph(m, c, p):
    """All states that a chain can be in for ever: {(word, pushed): [(next word, pushed)]}, words that begin at tick 0 stand for all their shifts."""
    words, _ = options(m, c); g = {(w, q): nexts(m, c, w, q) for w in words for q in itertools.combinations(w, p)}
    while True:
        bad = [s for s, out in g.items() if not out]
        if not bad: return g
        for s in bad: del g[s]
        g = {s: [n for n in out if n in g] for s, out in g.items()}
if __name__ == '__main__':
    m, c = map(int, sys.argv[1:3])
    for p in range(1, m):
        g = graph(m, c, p); print(f'{p} pushes, {m - p} pulls: {len(g)} states, {sum(map(len, g.values()))} ways on', flush=True)
