"""Rings in which every segment plays the same part: which of the four moves are pushes, which are pulls (reach_table.py says who can do that)? first_pull.py EXE STEPS SEEDS [N,N] [PATTERN..]
N segments, each starts 2 ticks after the last one (6: one lap, 12: two). A pattern like LPPP: the first move is a pull (by the one 2 ticks later), the others are pushes (by the one 4 ticks later); a pull of move k comes from 2 k ticks later."""
import itertools, json, os, re, statistics as st, subprocess, sys, tempfile, collections
from concurrent.futures import ThreadPoolExecutor
exe, steps, seeds = os.path.abspath(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]); sizes = [int(x) for x in (sys.argv[4:] or ['6'])[0].split(',')]; only = sys.argv[5:]
word = lambda s: ''.join('1' if (t - s) % 12 in (0, 2, 4, 6) else '0' for t in range(12))
def one(job):
    n, p = job; a = collections.Counter()
    for v in range(n):
        for k, c in enumerate(p, 1): a[v, 'push' if c == 'P' else 'pull', (v + (2 if c == 'P' else k)) % n] += 1
    arrows = ''.join(f'arrow {v} {k} {s} {m}\n' for (v, k, s), m in a.items()); words = [word(2 * v % 12) for v in range(n)]
    e = json.loads(subprocess.run([exe, 'estimate'], input=f'graph {n} 4 12\n{arrows}steps 300\nprefer ' + ' '.join(words) + '\n', capture_output=True, text=True).stdout)
    with tempfile.TemporaryDirectory() as d:
        open(d + '/t', 'w').write(''.join(f'word {w}\n' for w in words) + arrows); L = []
        for s in range(1, seeds + 1):
            said = subprocess.run([exe, 'build', '--timing', d + '/t', '--steps', str(steps * n // 6), '--seed', str(s), '-o', d + '/f'], capture_output=True, text=True).stdout; m = re.search(r'loads \[(.*?)\]', said)
            if m and '(0 problems)' in said: L.append([int(x) for x in m[1].split(',')])
            elif s == 1: why = said.strip()[-120:]
    b = min(L, key=lambda l: (max(l), sum(l))) if L else None
    return f"{n:2} {p}: estimate mean {st.mean(e['loads']):.1f}, extra length {sum(e['extra']) / n:.1f}, usual PL {e['expected']} | " + (f"built mean {st.mean(sum(l) / n for l in L):.1f}, PL {[max(l) for l in L]}, best {b}" if L else 'not built: ' + why)
with ThreadPoolExecutor(3) as pool:
    for line in pool.map(one, [(n, ''.join(p)) for n in sizes for p in itertools.product('PL', repeat=4) if not only or ''.join(p) in only]): print(line, flush=True)
