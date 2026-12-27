"""One root and the ladder that it pushes, which pulls the root: single_root.py MOVES LENGTH [ARMS]   prints a timing.
Segment k starts 4 ticks before k - 1, is pushed by it for all moves but one and pulled by k + 1 for that one. The root is pulled for move i by the first of the ladder that starts 2 (i + 1) ticks later than it (in the cycle); at odd MOVES one ladder has all start times."""
import sys
def text(m, n):
    c = 2 * m + 4; start = lambda k: (-4 * k) % c; word = lambda k: ''.join('1' if (t - start(k)) % c in range(0, 2 * m, 2) else '0' for t in range(c)); out = ['word ' + word(k) for k in range(n)]
    for i in range(m): out.append(f'arrow 0 pull {next(k for k in range(1, n) if start(k) == (2 * i + 2) % c)} 1')
    for k in range(1, n): out += [f'arrow {k} push {k - 1} {m - (k + 1 < n)}'] + [f'arrow {k} pull {k + 1} 1'] * (k + 1 < n)
    return '\n'.join(out) + '\n'
if __name__ == '__main__': print(text(int(sys.argv[1]), int(sys.argv[2])), end='')
