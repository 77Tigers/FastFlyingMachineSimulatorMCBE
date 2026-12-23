"""Rings of mmwmmw with leaves: segments that others move and that move nobody. The 3 bps flyer at PL10 has two: they only carry pistons and power for the others.
leaves.py OUT   writes a timing per graph."""
import itertools, os, sys
out = sys.argv[1]; os.makedirs(out, exist_ok=True)
W = ['101000101000', '100010100010', '001010001010']   # each is pushed by the one before in the ring
hosts = {3: [(0,), (0, 1, 2)], 6: [(0,), (0, 3), (0, 2, 4), (0, 1, 2, 3, 4, 5)], 9: [(0, 3, 6), tuple(range(9))]}
# What moves a leaf: (from, pull, moves), 0: its host, 1 and -1: the neighbours of that in the ring.
inputs = {'push4': [(0, 0, 4)], 'pull4': [(0, 1, 4)], 'push2pull2': [(0, 0, 2), (0, 1, 2)], 'push_next': [(0, 0, 2), (1, 0, 2)], 'push_pull_next': [(0, 0, 2), (1, 1, 2)], 'pull_push_next': [(0, 1, 2), (1, 0, 2)]}
for n, d, (kind, into) in itertools.product(hosts, range(3), inputs.items()):
    for at in hosts[n]:
        words = [W[i % 3] for i in range(n)] + [W[(h + d) % 3] for h in at]
        arrows = [a for i in range(n) for a in ((i, 'push', (i - 1) % n, 2), (i, 'pull', (i + 1) % n, 2))]
        arrows += [(n + k, 'pull' if pull else 'push', (h + o) % n, m) for k, h in enumerate(at) for o, pull, m in into]
        with open(f'{out}/r{n}_l{len(at)}_d{d}_{kind}.t', 'w') as f: f.write(''.join(f'word {w}\n' for w in words) + ''.join('arrow %d %s %d %d\n' % a for a in arrows))
