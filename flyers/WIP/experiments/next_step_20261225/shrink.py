"""Where does the spread of a graph come from? Takes away the ends of its chains, one by one, and builds what is left many times. What an end pulled is pushed once more instead, as the ends themselves are.
    shrink.py peel GRAPH.t DIR    writes DIR/<segments>.t, each with one segment less (the last one first, chains from their ends)
    shrink.py run EXE DIR OUT.jsonl SEEDS STEPS SIZES    shrink.py show OUT.jsonl"""
import collections, json, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
import numpy as np
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import topology as t
from checks import end


def peel(path, folder):
    os.makedirs(folder, exist_ok=True); lines = open(path).read().split('\n'); words = [l.split()[1] for l in lines if l.startswith('word')]; arrows = [l.split() for l in lines if l.startswith('arrow')]; left = list(range(len(words)))
    while True:
        new = {s: i for i, s in enumerate(left)}
        with open(f'{folder}/{len(left)}.t', 'w', newline='\n') as f: f.write(''.join(f'word {words[s]}\n' for s in left) + ''.join(f'arrow {new[int(a[1])]} {a[2]} {new[int(a[3])]} {a[4]}\n' for a in arrows))
        near = {s: {int(a[1]) + int(a[3]) - s for a in arrows if str(s) in (a[1], a[3])} for s in left}; free = [s for s in left if len(near[s]) == 1 and all(any(b[1] == a[1] and b[2] == 'push' and b[3] != a[3] for b in arrows) for a in arrows if int(a[3]) == s)]
        if not free: break
        gone = max(free); left.remove(gone)
        for a in [a for a in arrows if int(a[3]) == gone]: b = next(b for b in arrows if b[1] == a[1] and b[2] == 'push' and b[3] != a[3]); b[4] = str(int(b[4]) + int(a[4]))
        arrows = [a for a in arrows if str(gone) not in (a[1], a[3])]; print(f'{len(left)} left without {gone}', end='; ')
    print(); print(open(f'{folder}/{len(left)}.t').read())


def run(exe, folder, out, seeds, steps, sizes):
    exe = os.path.abspath(exe)
    def one(job):
        n, seed = job; text = open(f'{folder}/{n}.t').read()
        said = subprocess.run([exe, 'build', '--timing', f'{folder}/{n}.t', '--steps', str(int(steps) * n // 10), '--builders', '4', '--seed', str(seed)], capture_output=True, text=True, env={**os.environ, 'LEAN': '2.3', 'END': '1', 'AT': '3'})
        b = [json.loads(x[7:]) for x in said.stderr.splitlines() if x.startswith('BLOCKS')]
        with open(out, 'a') as f: f.write(json.dumps(dict(n=n, seed=seed, text=text, loads=t.graphs.loads_in(said.stdout), flies='(0 problems)' in said.stdout, early=b[0] if len(b) == 2 else None, last=b[-1] if b else None)) + '\n')
    with ThreadPoolExecutor(4) as pool: list(pool.map(one, [(int(n), s) for s in range(1, int(seeds) + 1) for n in sizes.split(',')]))


def show(out):
    by = collections.defaultdict(list)
    for r in t.graphs.rows_of(out):
        if r['flies']: by[r['n']].append(r)
    for n, rows in sorted(by.items(), reverse=True):
        y = np.array([end(r['loads']) for r in rows]); q = np.percentile(y, [10, 50, 90]); heavy = np.mean([np.array(r['loads']) >= max(r['loads']) - 1 for r in rows], 0); print(f'{n:3d} segments, {len(y)} builds: middle {q[1]:.2f}, spread {y.std(ddof=1):.2f}, 10 to 90%: {q[0] - q[1]:+.2f} to {q[2] - q[1]:+.2f}, PL', ' '.join(f'{k}:{v}' for k, v in sorted(collections.Counter(max(r['loads']) for r in rows).items())), '| near the heaviest:', ' '.join(f'{i}:{h:.0%}' for i, h in sorted(enumerate(heavy), key=lambda x: -x[1])[:6]))


if __name__ == '__main__': dict(peel=peel, run=run, show=show)[sys.argv[1]](*sys.argv[2:])
