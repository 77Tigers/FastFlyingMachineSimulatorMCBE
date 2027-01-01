"""How low can the push limit get at a speed? From the moves and the cycle alone, no graph and no blocks.

predict_pl.py MOVES/CYCLE..          or words (m.m.m..... or 1010100000): a middle that repeats (the back and the front left out), a whole flyer, and the rhythm to try
predict_pl.py --grid LONGEST LOW HIGH    every speed between LOW and HIGH bps with cycles up to LONGEST ticks

A piston that fires stands still for 4 ticks, and it goes along with every move of its segment, 2 ticks each. So in a cycle of c ticks with m moves it can fire (c - 2m) / 4 times, and the moves come in so many
runs at most, with a rest of 4 ticks or more after each. Only the longest run counts: a piston makes one move of a run, so a run of n needs n pistons. A rhythm is regular if it is one run and one rest, over and
over; longer rests then cost nothing. Any other one is mixed, and every piston of it weighs more.
How this was measured and how far off it is: flyers/WIP/experiments/weird_timings_20270101/REPORT.md."""
import fractions, math, sys

REGULAR, MIXED = 2.56, 3.6  # PL per piston of an endless pattern: measured at 60 speeds, 0.9 off on average for speeds that were left out, 9 of 10 within 2


def look(word):
    """The runs (moves right after each other) of a word, and after each the ticks in which nothing moves."""
    at = [t for t, c in enumerate(word) if c in '1m']
    gaps = [(b - a) % len(word) or len(word) for a, b in zip(at, at[1:] + at[:1])]
    end = next((i for i, g in enumerate(gaps) if g > 2), len(gaps) - 1) + 1
    runs, rests, n = [], [], 1
    for gap in gaps[end:] + gaps[:end]:
        if gap == 2:
            n += 1
        else:
            runs.append(n)
            rests.append(gap - 2)
            n = 1
    return runs, rests


def said(word):
    """(PL of an endless pattern, PL of a whole flyer), None if a rest is too short for a shot: those rhythms are mostly far heavier."""
    runs, rests = look(word)
    if min(rests) < 4:
        return None
    regular, n = len(set(runs)) == len(set(rests)) == 1, max(runs)
    # The best regular flyers are at 4n - 2, never more than 2 off up to n = 13 and lighter than that from n = 14 on. That mixed ones weigh as much more as their middles is a guess: there is one flyer, PL21 where this says 20.
    return (REGULAR if regular else MIXED) * n, (4 * n - 2) * (1 if regular else MIXED / REGULAR)


def rhythm(moves, cycle, runs):
    """The word with so many runs, as equal as they can be and mixed as evenly as they can be, and the same for the rests."""
    still = cycle - 2 * moves
    parts = [((i + 1) * moves // runs - i * moves // runs, (i + 1) * still // runs - i * still // runs) for i in range(runs)][::-1]
    return ''.join('10' * n + '0' * rest for n, rest in parts)


def best(moves, cycle):
    """The word that should be lightest, None if no piston has time to fire."""
    return min((rhythm(moves, cycle, runs) for runs in range(1, min(moves, (cycle - 2 * moves) // 4) + 1)), key=said, default=None)


def main(args):
    if args[0] == '--grid':
        longest, low, high = int(args[1]), float(args[2]), float(args[3])
        args = [f'{m}/{c}' for c in range(6, longest + 1) for m in range(1, c // 2) if low <= 10 * m / c <= high and best(m, c)]
        args.sort(key=fractions.Fraction)
    for a in args:
        word = best(*map(int, a.split('/'))) if '/' in a else a
        if not word:
            print(f'{a}: no piston has time to fire')
            continue
        runs, rests = look(word)
        pls = said(word)
        print(f"{sum(runs)}/{len(word)}: {10 * sum(runs) / len(word):.3f} bps,", f'middle about PL{pls[0]:.1f}, whole about PL{pls[1]:.0f},' if pls else 'a rest too short for a shot: far heavier than it has to be,', f"runs {' '.join(map(str, runs))}, {word}")


if __name__ == '__main__':
    main(sys.argv[1:] or sys.exit(__doc__))
