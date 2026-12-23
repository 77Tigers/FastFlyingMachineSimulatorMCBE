"""Random mmwmmw graphs in which segments are only pushed or only pulled, by two others: their pistons can be carried by three segments by turns, four times a stroke
in place of five. pure.py OUT COUNT SHARE   SHARE: so many of the segments are like that, the others get two pushes and two pulls."""
import os, random, sys
out, count, share = sys.argv[1], int(sys.argv[2]), float(sys.argv[3]); os.makedirs(out, exist_ok=True)
W = ['101000101000', '100010100010', '001010001010']
for k in range(count):
    n = random.choice((4, 5, 6, 6, 7, 8, 9, 10, 12)); off = random.randrange(3); words = [W[(i + off) % 3] for i in range(n)]
    lines = [f'word {w}' for w in words]
    for v in range(n):
        near = sorted((s for s in range(n) if s != v and words[s] != words[v]), key=lambda s: min((s - v) % n, (v - s) % n) + 2 * random.random())[:2]
        if random.random() < share: kind = [random.choice(('push', 'pull'))] * 2
        else: kind = random.sample(('push', 'pull'), 2)
        lines += [f'arrow {v} {p} {s} 2' for p, s in zip(kind, near)]
    open(f'{out}/p{k}.t', 'w').write('\n'.join(lines) + '\n')
