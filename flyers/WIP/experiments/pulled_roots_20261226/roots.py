"""Flyers without any loop of pushes, for any speed (moves in a row): `roots` segments at the back that are only pulled, each of which begins a chain of pushes, and whoever is far enough in front pulls. roots.py EXE MOVES CYCLE LONG STEPS SEEDS [spread|near]
A push comes from one that starts 4 ticks later, a pull of move k from one that starts 2 k ticks later. So a chain of pushes runs through CYCLE / gcd(4, CYCLE) starts; if these are not all, there have to be more roots, each 2 ticks later. LONG: segments per chain, the root counted. In a chain a segment is pushed by the one before it, and pulled by any
segment that starts at the right time; the builder chooses who and how often. near: only by segments up to 6 places away along the chains. Prints the loads along each chain, root first."""
import itertools, math, os, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
here = os.path.dirname(os.path.abspath(__file__)); sys.path.append(os.path.join(here, '..', 'joined_engines_20261225')); import screen
def graph(m, C, long, near=0):
    count = 1 if C % 2 else math.gcd(4, C) // 2; count = max(1, count); S = {(r, i): (2 * r - 4 * i) % C for r in range(count) for i in range(long)}; at = {k: n for n, k in enumerate(S)}; word = lambda s: ''.join('1' if (t - s) % C in range(0, 2 * m, 2) else '0' for t in range(C)); lines = [f'word {word(s)}' for s in S.values()]
    for (r, i), s in S.items():
        if i: lines.append(f'arrow {at[r, i]} push {at[r, i - 1]}')
        for (q, j), z in S.items():
            if (q, j) != (r, i) and (z - s) % C in range(2, 2 * m + 1, 2) and (not near or 0 <= j - i <= near): lines.append(f'arrow {at[r, i]} pull {at[q, j]}')
    return '\n'.join(lines) + '\n', count
def main():
    exe, m, C, long, steps, seeds = os.path.abspath(sys.argv[1]), *map(int, sys.argv[2:7]); near = 6 if 'near' in sys.argv else 0; t, count = graph(m, C, long, near); f = os.path.join(here, 'out', f'r{m}_{C}_{long}{"n" if near else ""}'); open(f + '.t', 'w').write(t)
    def one(s): said = subprocess.run([exe, 'build', '--timing', f + '.t', '--steps', str(steps), '--seed', str(s), '-o', f'{f}_{s}.flyer'], capture_output=True, text=True); r = re.search(r'loads \[(.*?)\]', said.stdout); return s, [int(x) for x in r[1].split(',')] if r and '(0 problems)' in said.stdout else (said.stdout + said.stderr).strip()[-150:]
    with ThreadPoolExecutor(2) as pool: got = list(pool.map(one, range(1, seeds + 1)))
    print(f'{10 * m / C:.2f} bps, {count} roots, {count * long} segments:', 'PLs', sorted(max(l) for _, l in got if isinstance(l, list)) or got[0][1])
    ok = [g for g in got if isinstance(g[1], list)]
    if ok: s, l = min(ok, key=lambda g: screen.worth(g[1])); print(f'   best (seed {s}, worth {screen.worth(l):.2f}):', ' | '.join(' '.join(map(str, l[r * long:(r + 1) * long])) for r in range(count)), flush=True)
main()
