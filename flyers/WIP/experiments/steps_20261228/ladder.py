"""ladder.py MOVES PULLS SEGMENTS > FILE.t   A piece of an endless ladder: everybody is pushed by the one behind it and pulled PULLS times by the one in front. What moves the first and the last one is outside."""
import sys
m, p, n = map(int, sys.argv[1:]); c = 2 * m + 4
for i in range(n): print('word', ''.join('1' if any((-4 * i + 2 * k - t) % c == 0 for k in range(m)) else '0' for t in range(c)))
print('given 0')
if p: print(f'given {n - 1}')
for i in range(1, n - (p > 0)):
    if m > p: print(f'arrow {i} push {i - 1} {m - p}')
    if p: print(f'arrow {i} pull {i + 1} {p}')
