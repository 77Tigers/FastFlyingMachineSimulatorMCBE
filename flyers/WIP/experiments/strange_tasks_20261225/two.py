"""Flyers of exactly two segments, at any speed: every pair of words, everything free. two.py EXE MOVES CYCLE STEPS SEEDS TOP  First the estimate for all pairs (what the words allow is found by the builder), then short builds, then longer ones for the TOP lightest."""
import itertools, json, os, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
exe, m, C, steps, seeds, top = os.path.abspath(sys.argv[1]), *map(int, sys.argv[2:7]); here = os.path.dirname(os.path.abspath(__file__))
W = [''.join('1' if t in p else '0' for t in range(C)) for p in itertools.combinations(range(C), m) if all((b - a) % C >= 2 for a, b in zip(p, p[1:] + p[:1]))]; turn = lambda w, k: w[k:] + w[:k]; first = sorted({max(turn(w, k) for k in range(C)) for w in W}, reverse=True)
pairs = sorted({min((a, b), max((turn(b, k), turn(a, k)) for k in range(C) if turn(b, k) in first) if any(turn(b, k) in first for k in range(C)) else (a, b)) for a in first for b in W if b != a})
def build(j):
    p, s, n = j; f = os.path.join(here, 'out', f'two_{p[0]}_{p[1]}_{s}'); free = subprocess.run([exe, 'free', *p], capture_output=True, text=True).stdout; open(f + '.t', 'w').write(free); said = subprocess.run([exe, 'build', '--timing', f + '.t', '--steps', str(n), '--seed', str(s), '-o', f + '.flyer'], capture_output=True, text=True).stdout; r = re.search(r'loads \[(.*?)\]', said); os.remove(f + '.t')
    return p, [int(x) for x in r[1].split(',')] if r and '(0 problems)' in said else None, f
with ThreadPoolExecutor(4) as pool:
    L = [r for r in pool.map(build, [(p, 1, steps // 10) for p in pairs]) if r[1]]; L.sort(key=lambda r: (max(r[1]), sum(r[1]))); print(f'{10 * m / C:.2f} bps: {len(pairs)} pairs of words, {len(L)} can be built; first', [(r[0], r[1]) for r in L[:5]], flush=True)
    M = [r for r in pool.map(build, [(r[0], s, steps) for r in L[:top] for s in range(2, seeds + 2)]) if r[1]]; b = min(M + L, key=lambda r: (max(r[1]), sum(r[1]))); print(f'{10 * m / C:.2f} bps, two segments: PL{max(b[1])} {b[1]} {b[0]} {os.path.basename(b[2])}', flush=True)
