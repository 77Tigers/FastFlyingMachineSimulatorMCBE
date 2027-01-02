"""Predicts the PL from the moves and the cycle. usage: python predict.py MOVES/CYCLE..   or   python predict.py --grid LONGEST LOW HIGH   (every speed between, with the rhythms to try)

A piston that fires stands still for 4 ticks and has to go along with every move, 2 ticks each. So a cycle of c ticks with m moves has room for r = (c - 2m) // 4 shots of one piston. Then
n = ceil(m / r) pistons are needed at least, and the best rhythm is r runs of moves, each at most n long, with a rest of 4 ticks (and what is left over) after each."""
import math, re, sys
def rests(m, c): return (c - 2 * m) // 4
def pistons(m, c): return math.ceil(m / rests(m, c)) if rests(m, c) > 0 else None
def first(m, c):
    """Version 1 of `middle`, written before the 47 timings of PREDICTIONS.md were measured: every piston costs 3, and runs of different lengths cost 2."""
    return 3 * pistons(m, c) - 2 + (2 if m % rests(m, c) else 0)
def middle(m, c):
    """Version 2, fitted on those 47 (`fit.py`): for a repeating pattern with k rests the longest run counts, and it costs extra if the runs or the rests are not all equal. The best k."""
    def cost(k):
        longest = math.ceil(m / k)
        return 3.07 * longest - 1.43 + .9 * longest * (m % k > 0) + 1.75 * ((c - 2 * m) % k > 0)
    return round(min(cost(k) for k in range(1, rests(m, c) + 1)), 1)
def whole(m, c):
    """A whole flyer: the records are 3 6 10 14 19 22 for 1 to 6 pistons, and 1 more for the speeds between them."""
    r = rests(m, c); n = pistons(m, c); exact = m % r == 0 and c - 2 * m == 4 * r
    return {1: 3, 2: 6, 3: 10, 4: 14, 5: 18, 6: 22}.get(n, round(3.7 * n)) + (not exact)
def rhythms(m, c):
    """The runs as equal as they can be, mixed as evenly as they can be; the ticks that are left over all in one rest, or one in each."""
    r = rests(m, c); left = c - 2 * m - 4 * r; runs = [(k + 1) * m // r - k * m // r for k in range(r)][::-1]; out = []
    for extra in {tuple([left] + [0] * (r - 1)), tuple(left // r + (k < left % r) for k in range(r)), tuple([0] * (r - 1) + [left])}:
        word = ''.join('10' * n + '0' * (4 + e) for n, e in zip(runs, extra)); first = min(word[i:] + word[:i] for i in range(c) if word[i] == '1' and word[i - 1] == '0')
        if first not in out: out.append(first)
    return out
if __name__ == '__main__':
    if sys.argv[1] == '--grid':
        longest, low, high = int(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4])
        some = [(m, c) for c in range(6, longest + 1) for m in range(1, c // 2) if low <= 10 * m / c <= high and rests(m, c) > 0]
    else: some = [tuple(map(int, a.split('/'))) for a in sys.argv[1:]]
    for m, c in sorted(some, key=lambda a: a[0] / a[1]):
        print(f'{m}/{c} {10 * m / c:.3f} bps: {pistons(m, c)} pistons, {rests(m, c)} rests, middle {middle(m, c)}, whole {whole(m, c)}', *rhythms(m, c))
