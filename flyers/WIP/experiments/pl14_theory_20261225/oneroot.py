"""A loop of six (two laps) of which only one lap pushes a front: oneroot.py STEPS SEED [ONLY]   The graph of loop_of_6_two_at_15 without its second chain; what that pulled is pulled by any other with the right timing.
Budget: 14 x 6 = 84 for the loop; its pistons are then 7 + 3 + 3 and 4 + 3 + 3, so 61 blocks may stay (a lap has 29 to 30 in the known ones)."""
import subprocess, sys, itertools, rings, re, os, collections
from concurrent.futures import ThreadPoolExecutor
W = lambda s: ''.join('1' if (t - s) % 12 in (0, 2, 4, 6) else '0' for t in range(12))
# names: X busy, B pushes X, S pushes B, X pushes the other S; F.. the front
SEG = dict(X=8, B=0, T=4, Y=8, C=0, S=4, F0=4, F1=0, F2=8, F3=4, F4=0)
PUSH = [('X', 'B', 3), ('B', 'T', 3), ('T', 'Y', 3), ('Y', 'C', 3), ('C', 'S', 3), ('S', 'X', 3), ('F0', 'X', 3), ('F1', 'F0', 3), ('F2', 'F1', 3), ('F3', 'F2', 4), ('F4', 'F3', 4)]
PULL = [('X', 'F0'), ('B', 'X'), ('C', 'Y'), ('S', 'F1'), ('F0', 'F1'), ('F1', 'F2'), ('F2', 'F3')]
def text(extra):
    names = list(SEG); at = names.index; a = collections.Counter()
    for v, s, c in PUSH: a[v, 'push', s] += c
    for v, s in PULL + extra:
        if s == 'push': a[v, 'push', dict((x, y) for x, y, _ in PUSH)[v]] += 1  # the fourth move is a push as well
        else: a[v, 'pull', s] += 1
    return '\n'.join(['word ' + W(SEG[n]) for n in names] + [f'arrow {at(v)} {k} {at(s)} {c}' for (v, k, s), c in a.items()]) + '\n'
if __name__ == '__main__':
    steps, seed = int(sys.argv[1]), int(sys.argv[2]); only = sys.argv[3].split(',') if sys.argv[3:] else None
    who = lambda v: [n for n in SEG if n != v and (SEG[n] - SEG[v]) % 12 == 8] + ['push']
    jobs = [(p, q) for p, q in itertools.product(who('Y'), who('T')) if not only or f'{p}-{q}' in only]
    def one(j): return j, rings.build(text([('Y', j[0]), ('T', j[1])]), f'oneroot_{j[0]}_{j[1]}', steps, seed)
    with ThreadPoolExecutor(2) as pool:
        rows = list(pool.map(one, jobs))
    names = list(SEG)
    for (p, q), (l, f) in sorted(rows, key=lambda r: sum(max(0, v - 14) for v in r[1][0]) if isinstance(r[1][0], list) else 999):
        if isinstance(l, list): print(f'Y pulled by {p}, T by {q}: PL {l[0]}, over 14: {sum(max(0, v - 14) for v in l)}, {l}', subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'named.py'), f, os.path.join(rings.OUT, f'oneroot_{p}_{q}.t'), ','.join(SEG)], capture_output=True, text=True).stdout.strip() if len(jobs) < 6 else '')
        else: print(p, q, l)
