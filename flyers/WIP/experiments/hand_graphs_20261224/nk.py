"""Graph lines for m moves in 2m + 4 ticks (m = 4: 3.33 bps, 5: 3.57, 6: 3.75, 7: 3.89, 8: 4): all segments move like 22..26 (m moves in a row, then 4 ticks more).
Each is pushed by one that is 4 ticks later, and its last move can be pulled by the one that it pushes. nk.py M > graph lines
h_M_CHAIN_RELIEF*COPIES: a loop, cut and joined to the next copy, and a chain that starts beside the last but one and pulls so many of the loop.
b_M_CHAIN: for odd m, a back that is only pulled (each of its moves by another segment of the chain that it starts)."""
import sys
m = int(sys.argv[1]); c = 2 * m + 4; gaps = '2' * (m - 1) + '6'
loop = next(n for n in range(1, 99) if 4 * n % c == 0)
word = lambda t: f'{gaps}+{t % c}'
def h(chain, relief, copies):
    n, busy = loop, loop - 1; w = [4 * i for i in range(n)] + [4 * (busy - 1 - j) for j in range(chain)]; out = []
    for i in range(n):  # pushed by the next one, pulled by the one before or by the chain
        k = busy - i  # the chain element that moves like the one before
        out.append(f"{'0>' if i == busy and copies > 1 else (i + 1) % n}p{m - 1} " + (f"{n + k}l1" if k < min(relief, chain) else f"{busy}<l1" if i == 0 and copies > 1 else f"{(i - 1) % n}l1"))
    for j in range(chain):
        by = busy if j == 0 else n + j - 1
        out.append(f'{by}p{m - 1} {n + j + 1}l1' if j < chain - 2 else f'{by}p{m}')
    return f"h_{m}_{chain}_{relief}{f'*{copies}' if copies > 1 else ''}: {' '.join(map(word, w))} : {' / '.join(out)}"
def b(chain, name='b', copies=1):
    w = [-4 * j for j in range(chain + 1)]; pulls = []
    for t in range(0, 2 * m, 2):  # a mover t + 2 later pulls the move at t
        j = next(j for j in range(1, chain + 1) if (w[j] - t - 2) % c == 0); pulls.append(f'{j}l1')
    out = [' '.join(pulls)] + [f'{j - 1}p{m - 1} {j + 1}l1' if j < chain - 1 else f'{j - 1}p{m}' for j in range(1, chain + 1)]
    return f"b_{m}_{chain}: {' '.join(map(word, w))} : {' / '.join(out)}"
print(f'# {m} moves in {c} ticks, {20 * m / c / 2:.2f} bps, made by nk.py')
for copies in (1, 2, 4):
    for chain, relief in ((0, 0), (3, 2), (5, 2), (5, 3), (7, 3)): print(h(chain, relief, copies))
if m % 2:
    for chain in (c // 2 - 1, c // 2 + 1, c // 2 + 3, c // 2 + 5): print(b(chain))
