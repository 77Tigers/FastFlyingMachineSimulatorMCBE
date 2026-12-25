"""Loops of mmmmww segments without any front: rings.py LAPS PULLS STEPS SEEDS [--jobs N]   3 x LAPS segments, each 4 ticks later than the one it pushes. PULLS: for each slot that is a pull (slot:turn, like 4:0 or 4:1,2:1) which segment does it:
of all those with the right timing the one that is TURN laps further on. The other moves are pushes by the next one. Budget: such a loop has 4 pistons per segment, evenly spread, so PL14 leaves 10 blocks."""
import sys, os, re, subprocess, collections
from concurrent.futures import ThreadPoolExecutor
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../../..'); EXE = os.path.abspath(os.path.join(ROOT, 'target/release/graph-construct.exe')); OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out')
def timing(laps, pulls):
    n = 3 * laps; w = lambda i: ''.join('1' if (t - 4 * i) % 12 in (0, 2, 4, 6) else '0' for t in range(12)); lines = ['word ' + w(i) for i in range(n)]
    # slot k is pulled by one that runs 2k ticks later: only slot 2 and 4 have one with the same parity
    for i in range(n):
        lines.append(f'arrow {i} push {(i + 1) % n} {4 - len(pulls)}'); by = collections.Counter((i + k // 2 + 3 * m) % n for k, m in pulls)
        lines += [f'arrow {i} pull {s} {c}' for s, c in sorted(by.items())]
    return '\n'.join(lines) + '\n'
def build(text, name, steps, seed):
    t = os.path.join(OUT, name + '.t'); open(t, 'w').write(text); f = os.path.join(OUT, f'{name}_{seed}.flyer')
    said = subprocess.run([EXE, 'build', '--timing', t, '--steps', str(steps), '--seed', str(seed), '-o', f], capture_output=True, text=True); m = re.search(r'loads \[(.*?)\]', said.stdout)
    return (sorted(map(int, m[1].split(', ')), reverse=True) if m else (said.stdout + said.stderr)[-200:]), f
if __name__ == '__main__':
    jobs = int(sys.argv[sys.argv.index('--jobs') + 1]) if '--jobs' in sys.argv else 1; laps, steps, seeds = int(sys.argv[1]), int(sys.argv[3]), int(sys.argv[4]); pulls = [tuple(map(int, p.split(':'))) for p in sys.argv[2].split(',') if p != '-']
    text = timing(laps, pulls); name = f"ring{3 * laps}_{sys.argv[2].replace(':', '-').replace(',', '_')}"
    with ThreadPoolExecutor(jobs) as pool:
        for seed, (loads, f) in enumerate(pool.map(lambda s: build(text, name, steps, s), range(1, seeds + 1)), 1): print(name, seed, loads, f'mean {sum(loads) / len(loads):.2f}' if isinstance(loads, list) else '', flush=True)
