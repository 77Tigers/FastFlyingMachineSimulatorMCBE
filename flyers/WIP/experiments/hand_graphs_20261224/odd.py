"""Graph lines for an odd number of moves m in 2m + 4 ticks, with a short loop at the back: odd.py M > graph lines (for run.py). m = 5 is `wave11_3p57`.
With all moves in a row a loop only closes after 2 rounds of the cycle, m + 2 segments. Here segment 0 makes its last move 4 ticks late, so that one lag
of 6 is possible and (m + 1) / 2 segments are enough. The segment n next to it makes its moves in a row and starts the chain.
o_M_CHAIN*COPIES: with copies, the loop is cut and joined to the next copy."""
import sys
def graph(m, chain, copies):
    c = 2 * m + 4; gaps = '2' * (m - 1) + '6'; k = (m + 1) // 2; n = k; first = n + 1
    words = [f"{'2' * (m - 2)}44+0"] + [f'{gaps}+{4 * i}' for i in range(1, k)] + [f'{gaps}+0'] + [f'{gaps}+{-4 * (j + 1) % c}' for j in range(chain)]
    by = [f'1p{m - 1} {n}p1'] + [f"{i + 1}p{m - 1} {n if i == 1 else i - 1}l1" for i in range(1, k - 1)]
    by += [f"0{'>' if copies > 1 else ''}p{m - 2} {k - 2}l1 {first}l1", f'1p{m - 1} {first}l1']
    by += [f'{first + j - 1}p{m - 1} {first + j + 1}l1' if j < chain - 2 else f'{first + j - 1}p{m}' for j in range(chain)]
    return f"o_{m}_{chain}{f'*{copies}' if copies > 1 else ''}: {' '.join(words)} : {' / '.join(by)}"
if __name__ == '__main__':
    for copies in (1, 2, 4):
        for chain in (5, 7, 9): print(graph(int(sys.argv[1]), chain, copies))
