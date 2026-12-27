"""What does a branch cost? fork.py MOVES "PULLS" LENGTH STEPS SEEDS: the flyer of strands.py, and the same with a side chain of LENGTH segments that grows out of one segment, for every segment that can.
The side chain begins where that segment pushes its own next one: pushed m - 1 times by it, last move pulled by the next of the side chain; its last segment is only pushed. So one segment gives m - 1 moves too many."""
import sys; from strands import *
m, pulls, length, steps, seeds = int(sys.argv[1]), list(map(int, sys.argv[2].split(','))), *map(int, sys.argv[3:6]); base = text(m, pulls); n = len(pulls); c = 2 * m + 4
def fork(at):
    words = [l for l in base.splitlines() if l[0] == 'w']; arrows = [l for l in base.splitlines() if l[0] == 'a']; last = at
    for i in range(length):
        s = n + i; k = at + m * (i + 1); words.append('word ' + ''.join('1' if (t - 2 * k) % c in range(0, 2 * m, 2) else '0' for t in range(c))); end = i == length - 1
        arrows.append(f'arrow {s} push {last} {m if end else m - 1}'); arrows += [] if end else [f'arrow {s} pull {s + 1} 1']; last = s
    return '\n'.join(words + arrows) + '\n'
jobs = []
for at in [None, *range(1, n - 1)]:
    name = f'{HERE}/out/fork_{m}_{n}_{length}_{at}'; t = base if at is None else fork(at); open(name + '.t', 'w').write(t); jobs += [(at, name, t, s) for s in range(1, seeds + 1)]
with ThreadPoolExecutor(12) as pool: got = list(pool.map(lambda j: dict(at=j[0], text=j[2], moves=m, steps=steps, seed=j[3], loads=build(j[1], steps, j[3])), jobs))
open(HERE + '/out/fork.jsonl', 'a').writelines(json.dumps(r) + '\n' for r in got)
for at in [None, *range(1, n - 1)]: r = [x['loads'] for x in got if x['at'] == at and x['loads']]; print('no side chain' if at is None else f'side chain from {at}', 'PLs', sorted(map(max, r)), 'the one that branches', [] if at is None else [l[at] for l in r], 'side', [] if at is None else [l[n:] for l in r][:2])
