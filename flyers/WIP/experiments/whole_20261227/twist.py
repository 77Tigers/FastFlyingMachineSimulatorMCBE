"""N2 with the known middle (first move pushed by the one behind, last one pulled by the one in front) and no other segments at the back: twist.py STEPS SEEDS LENGTH..
There the last segment of a chain has nobody behind it. Any segment that is in step with the missing one (an odd number of places away) can push it: of its own chain, or of the other one. twist.py builds all ways for chains of n and m segments and prints the lightest. All results: out/twist.jsonl."""
import itertools, json, os, re, subprocess, sys; from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); EXE = os.path.join(HERE, *4 * ['..'], 'target', 'release', 'graph-construct.exe')
def text(n, m, a, b):
    """a: (chain, place counted from the tip) of the one that pushes the last segment of chain 0, b: the same for chain 1. The tip is segment 0."""
    name = lambda k, i: 0 if i == 0 else i if k == 0 else n + i; word = lambda i: ''.join('1' if (t - 4 * i) % 8 in (0, 2) else '0' for t in range(8)); arrows = []
    for k, l in ((0, n), (1, m)):
        for i in range(1, l + 1): arrows += [(name(k, i - 1), 'push', name(k, i)), (name(k, i), 'pull', name(k, i - 1))]
    for (k, l), (kk, i) in zip(((0, n), (1, m)), (a, b)): arrows.append((name(k, l), 'push', name(kk, i)))
    return '\n'.join([f'word {word(i)}' for i in [0, *range(1, n + 1), *range(1, m + 1)]] + [f'arrow {v} {w} {s} 1' for v, w, s in arrows]) + '\n'
def ways(n, m):
    for a in itertools.product((0, 1), range(1, max(n, m) + 1)):
        for b in itertools.product((0, 1), range(1, max(n, m) + 1)):
            if a[1] <= (n, m)[a[0]] and b[1] <= (n, m)[b[0]] and (a[1] - n) % 2 and (b[1] - m) % 2 and a[1] > n - 8 and b[1] > m - 8: yield a, b
def one(job):
    (n, m, a, b), steps, seed = job; f = f'{HERE}/out/twist_{n}_{m}_{a[0]}.{a[1]}_{b[0]}.{b[1]}'; open(f + '.t', 'w').write(text(n, m, a, b)); said = subprocess.run([EXE, 'build', '--timing', f + '.t', '--steps', str(steps), '--builders', '1', '--seed', str(seed), '-o', f'{f}_{steps}_{seed}.flyer'], capture_output=True, text=True).stdout; r = re.search(r'loads \[([\d, ]+)\]', said)
    return dict(graph=(n, m, a, b), steps=steps, seed=seed, loads=[int(x) for x in r[1].split(',')] if r else None)
if __name__ == '__main__':
    steps, seeds = map(int, sys.argv[1:3]); lengths = list(map(int, sys.argv[3:])); jobs = [((n, m, a, b), steps, s) for n in lengths for m in lengths if m <= n for a, b in ways(n, m) for s in range(1, seeds + 1)]; print(len(jobs))
    with ThreadPoolExecutor(8) as pool: got = [r for r in pool.map(one, jobs)]
    open(HERE + '/out/twist.jsonl', 'a').writelines(json.dumps(r) + '\n' for r in got); key = lambda r: (max(r['loads']), r['loads'].count(max(r['loads'])))
    for r in sorted((r for r in got if r['loads']), key=key)[:12]: print(r['graph'], r['seed'], 'PL', max(r['loads']), r['loads'], flush=True)
    print('nothing for', len({str(r['graph']) for r in got} - {str(r['graph']) for r in got if r['loads']}))
