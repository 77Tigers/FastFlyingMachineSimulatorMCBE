"""One chain helps a whole loop: relief.py LOOP CHAIN STARTS SEED COUNT > graphs for run.py / hunt.py (all if there are at most COUNT, else a random part).
Loop: segment i moves 4i ticks later than segment 0 and gets 3 pushes from i + 1. Its pull comes from i - 1, or from a chain element that moves like i - 1.
STARTS: the loop segments that push a chain (like 5 or 2,5): start S0 moves like i - 1, S1 like i - 2 and so on. In a chain each gets 3 pushes from the one before and
a pull from the next, the last two 4 pushes. So a chain costs its loop segment 3 or 4 pushes, however many pulls it gives back."""
import sys, itertools, random
n, k = int(sys.argv[1]), int(sys.argv[2]); starts = list(map(int, sys.argv[3].split(','))); seed, count = int(sys.argv[4]), int(sys.argv[5])
assert n % 3 == 0
kind = [2 * i % 6 for i in range(n)]; chain = []
for s in starts:
    for j in range(k): chain.append((s, j)); kind.append((kind[s] - 2 * (j + 1)) % 6)
at = {x: n + i for i, x in enumerate(chain)}
# a chain element pulls the ones that are one step later than it; only the first six of a chain, the others are far away
who = [[None] + [at[x] for x in chain if kind[at[x]] == (kind[i] - 2) % 6 and x[1] < 6] for i in range(n)]
total = 1
for w in who: total *= len(w)
r = random.Random(seed)
picks = list(itertools.product(*who)) if total <= count else [tuple(r.choice(w) for w in who) for _ in range(count)]
for p in sorted(set(picks), key=lambda p: r.random()):
    out = [f'{(i + 1) % n}p3 {(i - 1) % n if p[i] is None else p[i]}l1' for i in range(n)]
    for (s, j) in chain:
        by = s if j == 0 else at[s, j - 1]
        out.append(f'{by}p4' if j >= k - 2 else f'{by}p3 {at[s, j + 1]}l1')
    name = f"r{n}_{k}_{'_'.join(map(str, starts))}_" + '.'.join('x' if x is None else str(x - n) for x in p)
    print(f"{name}: {' '.join(f'A{x}' for x in kind)} : {' / '.join(out)}")
