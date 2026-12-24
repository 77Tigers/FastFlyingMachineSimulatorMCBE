"""The h1 flyer several times, its loop of 3 cut in every copy and joined to one long loop: copies.py COPIES CHAIN PULLED > graph line.
CHAIN: segments of each chain. PULLED: how many of them, after the first one, are pulled by the next one. Copy i pushes the back of copy i + 1."""
import sys
copies, chain, pulled = map(int, sys.argv[1:4]); size = 3 + chain
words, moves = [], []
for c in range(copies):
    at, before = size * c, size * ((c - 1) % copies)
    words += ['A4', 'A0', 'A2'] + [f'A{(2 - 2 * i) % 6}' for i in range(chain)]
    moves += [f'{at + 1}p3 {at + 3}l1', f'{before + 2}p3 {at}l1', f'{at}p3 {at + 4}l1', f'{at}p3 {at + 4}l1']
    moves += [f'{at + 2 + i}p3 {at + 4 + i}l1' if i <= pulled else f'{at + 2 + i}p4' for i in range(1, chain)]
print(f"loop{3 * copies}_{chain}_{pulled}: {' '.join(words)} : {' / '.join(moves)}")
