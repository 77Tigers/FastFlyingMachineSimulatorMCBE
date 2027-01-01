"""Could so few pistons move one segment for ever, if they may ride at 10 bps by luck? Everything else is as good as can be: something to ride on in every tick, and they know the coin before they choose.
A shot at tick t moves the segment; the piston is free again in tick t+3 if its half has its turn first then, else at t+4. A ride at t: free in t+1 if its half is first, else t+2. A shot itself needs a piston that is free when the tick
begins (--angry: also one that gets free in that tick). One coin per tick: L or R first. Which side matters (that of who moves it, or its own after a shot) can be chosen each time.
budget.py CYCLE MOVES PISTONS [WORD..] [--angry] [--slow: no luck at all]: for every word, can it be done whatever the coin does, and if not, the lowest chance per round that it breaks."""
import sys, itertools, functools
c, m, n = map(int, sys.argv[1:4]); angry, slow = '--angry' in sys.argv, '--slow' in sys.argv; far = m + 2
def words():
    seen = set()
    for w in itertools.combinations(range(c), m):
        if all((t + 1) % c not in w for t in w):
            k = min(tuple(sorted((t - s) % c for t in w)) for s in w)
            if k not in seen: seen.add(k); yield frozenset(k)
sides = (0,) if slow else (0, 1)
# a piston: (how far behind, ticks until it is free for sure when a tick begins: 0 free, 1 gets free in this tick, half)
def after(team, moves, coin):
    """All that the team can be after a tick, if it does not break."""
    def own(q, fire):
        d, wait, h = q; free = wait == 0 or wait == 1 and not slow and h == coin; nxt = max(0, wait - 1); h = h if nxt else 0
        if fire:
            if d == 0 and (wait == 0 or angry and free): yield from ((0, 3, side) for side in sides)  # the segment goes one on, see below
            return
        yield d, nxt, h
        if free: yield from ((d - 1, 1, side) for side in sides)
    for who in (range(n) if moves else [None]):
        for some in itertools.product(*[list(own(q, i == who)) for i, q in enumerate(team)]):
            new = [(d + moves, w, h) for d, w, h in some]
            if all(0 <= d <= far for d, _, _ in new): yield tuple(sorted(new))
def best(word):
    states = list(itertools.combinations_with_replacement([(d, w, h) for d in range(far + 1) for w in range(4) for h in (sides if w else (0,))], n))
    @functools.lru_cache(None)
    def nexts(team, moves, coin): return frozenset(after(team, moves, coin))
    good = {t: set(states) for t in range(c)}
    while True:  # what can always go on
        size = sum(map(len, good.values()))
        for t in reversed(range(c)): good[t] = {s for s in good[t] if all(not nexts(s, t in word, coin).isdisjoint(good[(t + 1) % c]) for coin in (0, 1))}
        if sum(map(len, good.values())) == size: break
    if all(good.values()): return 0.0
    value = {t: dict.fromkeys(set(states), 1.0) for t in range(c)}; last = 1.0  # the best chance to go on, per round
    for k in range(40):
        for t in reversed(range(c)):
            to = value[(t + 1) % c]; value[t] = {s: sum(max((to[x] for x in nexts(s, t in word, coin)), default=0) for coin in (0, 1)) / 2 for s in states}
        top = max(value[0].values())
        if not top: return 1.0
        rate = top / last; last = top
    return 1 - rate
if __name__ == '__main__':
    out = []
    only = [x for x in sys.argv if set(x) == set('m.')]
    for word in [frozenset(t for t, k in enumerate(w) if k == 'm') for w in only] or words():
        out.append((best(word), ''.join('m' if t in word else '.' for t in range(c)))); print('   ', *out[-1], flush=True)
    out.sort(); print(c, m, n, 'pistons', *(x for x in ('--angry', '--slow') if x in sys.argv), '| guaranteed:', sum(x[0] == 0 for x in out), 'of', len(out), '| best:', [(round(a, 5), w) for a, w in out[:3]], flush=True)
