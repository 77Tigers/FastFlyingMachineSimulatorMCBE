"""How low can the push limit get at a speed, or with a rhythm?

predict_pl.py MOVES/CYCLE..          from nothing but the moves and the cycle (in rt): a middle that repeats (the back and the front left out), a whole flyer, and the rhythm to try
predict_pl.py RHYTHM..               mmwmmw, mmmmwwv: m is a move (2 rt), w a wait of 2 rt, v one of 1 rt. Also as words of a timing: 101000101000
predict_pl.py --measure RHYTHM..     for any rhythm: has the builder make the middle, with every step between the segments (a minute or so), and goes on from that. Much better where pistons have to change carriers
predict_pl.py --grid LONGEST LOW HIGH    every speed between LOW and HIGH bps with cycles up to LONGEST rt

A piston that fires stands still for 4 rt, and it goes along with every move, 2 rt each: so in a cycle of c rt with m moves it can fire (c - 2m) / 4 times. If all rests are 4 rt or more, a run of n moves needs n
pistons, as each makes one of them. A rhythm is regular if it is one run and one rest, over and over; longer rests then cost nothing. Any other one is mixed, and every piston of it weighs more.
With shorter rests (mmwmmw) a piston stays behind when its segment goes on, and another one takes it along: what that costs differs so much from rhythm to rhythm that it has to be measured.
A whole flyer needs about 1.5 times the PL of its middle, less 1.
How this was measured and how far off it is: flyers/WIP/experiments/weird_timings_20270101/REPORT.md."""
import fractions, math, os, re, subprocess, sys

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


def whole(middle):
    """The PL of a whole flyer that much work was put into, from that of its middle. The records for 1 to 9 moves in a row are within 2 of it, and so is mmwmmw."""
    return 1.5 * middle - 1


def said(word):
    """The PL of an endless pattern, None if a rest is too short for a shot: then only `measured` can tell."""
    runs, rests = look(word)
    if min(rests) < 4:
        return None
    return (REGULAR if len(set(runs)) == len(set(rests)) == 1 else MIXED) * max(runs)


def word_of(text):
    """mmwmmw as a word of a timing, which has a 1 for every rt at which a move starts."""
    return text.replace('m', '10').replace('w', '00').replace('v', '0') if re.fullmatch('[mwv]+', text) else text.replace('m', '1').replace('.', '0')


def letters(word):
    """The other way round, from the longest run on."""
    turns = [word[i:] + word[:i] for i in range(len(word))]
    return ''.join('m' if part == '10' else 'w' * (len(part) // 2) + 'v' * (len(part) % 2) for part in re.findall('10|0+', max(turns)))


def measured(exe, word, long=8, near=3, steps=8000, seeds=3):
    """{step: the lowest PL of some builds} of a chain in which every segment begins so many rt before the one behind it. The two at each end are moved from outside, and who moves whom is free, so that is a middle without a back and a front."""
    found = {}
    for step in range(1 + (len(word) % 2 == 0), min(len(word), 12), 1 + (len(word) % 2 == 0)):
        words = [word[step * k % len(word):] + word[:step * k % len(word)] for k in range(long)]
        arrows = [f'arrow {v} {kind} {s}' for v in range(2, long - 2) for s in range(long) if 0 < abs(s - v) <= near and words[s] != words[v] for kind in ('push', 'pull')]
        text = '\n'.join([*(f'word {w}' for w in words), *arrows, *(f'given {v}' for v in (0, 1, long - 2, long - 1)), 'without rod stone terracotta', ''])
        try:
            out = subprocess.run([exe, 'build', '--steps', str(steps), '--builders', '1', '--seeds', str(seeds)], input=text, capture_output=True, text=True, timeout=120).stdout
        except subprocess.TimeoutExpired:
            continue
        pls = re.search(r'\[([\d, ]+)\] \d+ ms each', out)
        pl = min(map(int, pls[1].split(','))) if pls else 99
        if pl < 99:  # that is how `build` says that nothing was found
            found[step] = pl
    return found


def rhythm(moves, cycle, runs):
    """The word with so many runs, as equal as they can be and mixed as evenly as they can be, and the same for the rests."""
    still = cycle - 2 * moves
    parts = [((i + 1) * moves // runs - i * moves // runs, (i + 1) * still // runs - i * still // runs) for i in range(runs)][::-1]
    return ''.join('10' * n + '0' * rest for n, rest in parts)


def best(moves, cycle):
    """The word that should be lightest, None if no piston has time to fire."""
    return min((rhythm(moves, cycle, runs) for runs in range(1, min(moves, (cycle - 2 * moves) // 4) + 1)), key=said, default=None)


def main(args):
    measure = '--measure' in args
    args = [a for a in args if a != '--measure']
    if args[0] == '--grid':
        longest, low, high = int(args[1]), float(args[2]), float(args[3])
        args = [f'{m}/{c}' for c in range(6, longest + 1) for m in range(1, c // 2) if low <= 10 * m / c <= high and best(m, c)]
        args.sort(key=fractions.Fraction)
    for a in args:
        word = best(*map(int, a.split('/'))) if '/' in a else word_of(a)
        if not word:
            print(f'{a}: no piston has time to fire')
            continue
        name = f"{letters(word)}, {word.count('1')} moves in {len(word)} rt, {10 * word.count('1') / len(word):.3f} bps"
        if measure:
            exe = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'target', 'release', 'graph-construct')
            steps = measured(exe, word)
            print(f'{name}:', f"middle PL{min(steps.values())} (per step between segments: {steps}), whole about PL{whole(min(steps.values())):.0f}" if steps else 'nothing could be built', flush=True)
        else:
            pl = said(word)
            print(f'{name}:', f'middle about PL{pl:.0f}, whole about PL{whole(pl):.0f}' if pl else 'a rest too short for a shot, so this has to be built: --measure')


if __name__ == '__main__':
    main(sys.argv[1:] or sys.exit(__doc__))
