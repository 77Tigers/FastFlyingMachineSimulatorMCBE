"""One segment in front that pulls the back more than once, from a place that needs no reach: one_puller.py EXE
For all words of 4 moves in 12 ticks: F is pushed by B (3 or 4 moves) and pulls B (2 or more moves) from the same place, give or take half a block. Then what is left for others to do: the moves of F and of B."""
import sys
from concurrent.futures import ThreadPoolExecutor
import paper as P, second_pull as Q
lows = sorted({Q.norm(w)[0] for w in Q.words})
with ThreadPoolExecutor(8) as pool: list(pool.map(lambda j: P.options(*j), [(a, b) for a in lows for b in Q.words if a != b]))
found = []
for b in lows:
    for f in Q.words:
        if f == b: continue
        push, pull = Q.steps(f, b).get('push', {}), Q.steps(b, f).get('pull', {})
        if not push or len(pull) < 2: continue
        for at in sorted({x for xs in push.values() for x in xs}):
            made = [t for t, xs in push.items() if at in xs]; got = [t for t, xs in pull.items() if any(abs(at + x) <= .5 for x in xs)]
            if len(got) >= 2: found.append((-len(got) - len(made), -len(got), Q.kind_of(b), Q.kind_of(f), f'F stands {at:+}', f'B pushes F {len(made)}', f'F pulls B {len(got)} (moves at {sorted(got)})'))
for x in sorted(set(found))[:40]: print(*x[2:])
print(len(set(found)), 'found')
