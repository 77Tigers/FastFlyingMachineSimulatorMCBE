"""How low can the push limit get at a speed? From the moves and the cycle alone, no graph and no blocks.

predict_pl.py MOVES/CYCLE..          or words (m.m.m..... or 1010100000): a middle that repeats (the back and the front left out), a whole flyer, and the rhythms to try
predict_pl.py --grid LONGEST LOW HIGH    every speed between LOW and HIGH bps with cycles up to LONGEST ticks

A piston that fires stands still for 4 ticks, and it goes along with every move of its segment, 2 ticks each. So in a cycle of c ticks with m moves it can fire (c - 2m) / 4 times, and the m moves come in so many
runs at most, with a rest of 4 ticks or more after each. The longest run counts: a piston can make only one move of a run, so a run of n needs n pistons.
Where the numbers come from and how far off they are: flyers/WIP/experiments/weird_timings_20270101/REPORT.md."""
import fractions, math, sys


def rests(moves, cycle):
    """How many times one piston can fire in a cycle."""
    return (cycle - 2 * moves) // 4


def look(word):
    """The runs (moves right after each other) of a word, and after each the ticks in which nothing moves."""
    at = [t for t, c in enumerate(word) if c in '1m']
    gaps = [(b - a) % len(word) or len(word) for a, b in zip(at, at[1:] + at[:1])]
    end = next((i for i, g in enumerate(gaps) if g > 2), len(gaps) - 1) + 1
    runs, still, n = [], [], 1
    for gap in gaps[end:] + gaps[:end]:
        if gap == 2:
            n += 1
        else:
            runs.append(n)
            still.append(gap - 2)
            n = 1
    return runs, still


def middle(longest, same_runs, same_rests):
    """The PL of an endless pattern. Fitted on 90 rhythms; off by less than 1 on average for cycles that were left out."""
    return 3.07 * longest - 1.43 + (0 if same_runs else .9 * longest) + (0 if same_rests else 1.75)


def best_middle(moves, cycle):
    """The same for the best way to share the moves out over runs, None if no piston has time to fire."""
    return min((middle(math.ceil(moves / k), moves % k == 0, (cycle - 2 * moves) % k == 0) for k in range(1, rests(moves, cycle) + 1)), default=None)


def whole(moves, cycle):
    """The PL of a whole flyer that much work was put into: the records are on 4n - 2 for n moves in 2n + 4 ticks (never more than 2 off up to n = 13, lighter from n = 14 on), and 1 more for the speeds in between."""
    if not rests(moves, cycle):
        return None
    n = math.ceil(moves / rests(moves, cycle))
    return 4 * n - 2 + (cycle * n != moves * (2 * n + 4))


def rhythms(moves, cycle):
    """Words with runs as equal as they can be, mixed as evenly as they can be. The ticks that are left over are all in one rest, or shared out."""
    k = rests(moves, cycle)
    left, words = cycle - 2 * moves - 4 * k, []
    runs = [(i + 1) * moves // k - i * moves // k for i in range(k)][::-1]
    for extra in ([left] + [0] * (k - 1), [left // k + (i < left % k) for i in range(k)], [0] * (k - 1) + [left]):
        word = ''.join('10' * n + '0' * (4 + e) for n, e in zip(runs, extra))
        word = min(word[i:] + word[:i] for i in range(cycle) if word[i] == '1' and word[i - 1] == '0')
        if word not in words:
            words.append(word)
    return words


def main(args):
    some = []
    if args[0] == '--grid':
        longest, low, high = int(args[1]), float(args[2]), float(args[3])
        some = [(m, c) for c in range(6, longest + 1) for m in range(1, c // 2) if low <= 10 * m / c <= high and rests(m, c)]
    for a in args if not some else ():
        if '/' in a:
            some.append(tuple(map(int, a.split('/'))))
            continue
        runs, still = look(a)
        said = f'about PL{middle(max(runs), len(set(runs)) == 1, len(set(still)) == 1):.0f}' if min(still) >= 4 else 'a rest under 4 ticks, where no piston can fire: much heavier than without'
        print(f"{a}: {sum(runs)}/{len(a)}, {10 * sum(runs) / len(a):.3f} bps, runs {runs}, still {still}: middle {said}")
    for m, c in sorted(some, key=lambda s: fractions.Fraction(*s)):
        if not rests(m, c):
            print(f'{m}/{c}: {10 * m / c:.3f} bps, no piston has time to fire')
            continue
        print(f'{m}/{c}: {10 * m / c:.3f} bps, every piston fires up to {rests(m, c)} times, middle about PL{best_middle(m, c):.0f}, whole about PL{whole(m, c)}, try', *rhythms(m, c))


if __name__ == '__main__':
    main(sys.argv[1:] or sys.exit(__doc__))
