"""N2: all words that a ladder (back only pulled, two chains, tip only pushed) can have, built and compared: paths.py LENGTH_A LENGTH_B STEPS SEEDS
Results: out/paths.jsonl; prints the flyers with the fewest blocks above 5."""
import json, os, re, subprocess, sys; from concurrent.futures import ThreadPoolExecutor
from ladders import options; HERE = os.path.dirname(os.path.abspath(__file__)); EXE = os.path.join(HERE, *4 * ['..'], 'target', 'release', 'graph-construct.exe'); M, C = 2, 8
WORDS, BY = options(M, C)
def lines(back, first, length):
    """Every chain of `length` segments and a tip that pulls the back at tick `first`: ([words], the move that the tip gets, how far ahead the tip can be)."""
    out = []
    def go(line, free, ahead):
        s = line[-1]
        for n in WORDS:
            for a in BY.get((n, s, 'pull'), {}).get(free, ()):
                for t, bs in BY.get((s, n, 'push'), {}).items():
                    if len(line) == length + 1: out.append((tuple(line[1:]), n, t, ahead - a))
                    else: go([*line, n], next(x for x in n if x != t), ahead - a)
    go([back], first, 0); return out
def ladders(la, lb):
    for back in WORDS:
        if back[0]: continue
        A, B = lines(back, back[0], la), lines(back, back[1], lb)
        for a in A:
            for b in B:
                if a[1] == b[1] and a[2] != b[2]: yield back, a, b
def text(back, a, b):
    word = lambda w: 'word ' + ''.join('1' if t in w else '0' for t in range(C)); segments = [back, *a[0], *b[0], a[1]]; n = len(segments); la = len(a[0]); arrows = []
    for line in ([0, *range(1, la + 1), n - 1], [0, *range(la + 1, n - 1), n - 1]): arrows += [l for x, y in zip(line, line[1:]) for l in (f'arrow {y} push {x} 1', f'arrow {x} pull {y} 1')]
    return '\n'.join([word(w) for w in segments] + arrows) + '\n'
def build(name, steps, seed):
    said = subprocess.run([EXE, 'build', '--timing', name + '.t', '--steps', str(steps), '--builders', '1', '--seed', str(seed), '-o', f'{name}_{steps}_{seed}.flyer'], capture_output=True, text=True).stdout; r = re.search(r'loads \[([\d, ]+)\]', said); return [int(x) for x in r[1].split(',')] if r else None
over = lambda l, k=5: sum(max(0, x - k) for x in l)
if __name__ == '__main__':
    la, lb, steps, seeds = map(int, sys.argv[1:5]); every = {text(back, a, b): (back, a, b) for back, a, b in ladders(la, lb)}; print(len(every), 'ladders', flush=True)
    def one(j):
        i, t, s = j; name = f'{HERE}/out/path_{la}_{lb}_{i}'; open(name + '.t', 'w').write(t); return dict(name=os.path.basename(name), words=every[t], steps=steps, seed=s, loads=build(name, steps, s))
    with ThreadPoolExecutor(8) as pool: got = list(pool.map(one, [(i, t, s) for i, t in enumerate(every) for s in range(1, seeds + 1)]))
    open(HERE + '/out/paths.jsonl', 'a').writelines(json.dumps(r) + '\n' for r in got); got = [r for r in got if r['loads']]
    for r in sorted(got, key=lambda r: (over(r['loads']), max(r['loads'])))[:12]: print(r['name'], r['seed'], 'PL', max(r['loads']), 'above 5:', over(r['loads']), 'above 6:', over(r['loads'], 6), r['loads'], flush=True)
