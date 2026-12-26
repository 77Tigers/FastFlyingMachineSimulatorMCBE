"""Chains that go backwards and are only pulled: which timings need the fewest partners? partners.py EXE MOVES CYCLE
For every pair of words: the moves of one that pistons of the other can pull, with every kind of piston that there is (`graph-construct behaviours`; neither glue nor power are looked at). Then the largest set of words in which every one can be pulled in all its moves by at most K words of the set: it can go on backwards
for ever, with K partners in front of each segment. The answers are kept in out/."""
import collections, itertools, json, os, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
exe, m, C = os.path.abspath(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]); here = os.path.dirname(os.path.abspath(__file__)); path = os.path.join(here, 'out', f'pulls_{m}_{C}.json')
W = [''.join('1' if t in p else '0' for t in range(C)) for p in itertools.combinations(range(C), m) if all((b - a) % C >= 2 for a, b in zip(p, p[1:] + p[:1]))]; turn = lambda w, k: w[k % C:] + w[:k % C]; kind = lambda w: max(turn(w, k) for k in range(C)); kinds = sorted({kind(w) for w in W}, reverse=True)
def short(w): p = [i for i, c in enumerate(w) if c == '1']; return ''.join('m' + 'w' * ((b - a) % C // 2 - 1) + "'" * ((b - a) % C % 2) for a, b in zip(p, p[1:] + p[:1]))
if os.path.exists(path): got = json.load(open(path))
else:
    def ask(p):
        said = subprocess.run([exe, 'behaviours', *p], capture_output=True, text=True).stdout; return sorted({int(x[1]) for l in said.splitlines() if (x := re.match(r'0 +(\d+) pull: fires (.*), moves', l)) and 'shoves' not in l and ' and ' not in x[2]})
    jobs = [(v, s) for v in kinds for s in W]
    with ThreadPoolExecutor(6) as pool: got = {' '.join(j): r for j, r in zip(jobs, pool.map(ask, jobs))}
    json.dump(got, open(path, 'w'))
moves = lambda w: {i for i, c in enumerate(w) if c == '1'}; by = {v: {s: frozenset(got[f'{v} {s}']) for s in W if got[f'{v} {s}']} for v in kinds}
print(f'{10 * m / C:.2f} bps, {len(W)} words of {len(kinds)} kinds')
for K in range(1, m + 1):
    left = set(kinds)
    while True:
        gone = {v for v in left if not any(frozenset().union(*c) >= moves(v) for c in itertools.combinations_with_replacement({s for w, s in by[v].items() if kind(w) in left}, K))}
        if not gone: break
        left -= gone
    print(f'{K} partners: {[short(k) for k in kinds if k in left]}')
    for v in (k for k in kinds if k in left):
        ways = [c for c in itertools.combinations([s for s in by[v] if kind(s) in left], K) if frozenset().union(*(by[v][s] for s in c)) >= moves(v)]; print('    ', short(v), v, len(ways), 'ways:', '; '.join(' + '.join(f'{short(kind(s))} {next(k for k in range(C) if turn(s, k) == kind(s)) - next(k for k in range(C) if turn(v, k) == v)} later x{len(by[v][s])}' for s in c) for c in ways[:7]))
    if left: break
