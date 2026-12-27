"""Two chains that end in one shared segment at the front: tip.py MOVES LENGTH STEPS SEEDS OUT [HEAVIER]   In each chain a segment is pushed by the one behind it, and its last move is a pull by the one in front.
So every segment brings as many pistons as it gets, also at the front, where one chain alone always has somebody who brings too many."""
import re, subprocess, sys, chain
def text(moves, length, heavier=60):
    c = 2 * moves + 4; word = lambda start: ''.join('1' if (t - start) % c in range(0, 2 * moves, 2) else '0' for t in range(c)); b = next(n for n in range(4, 99) if 4 * n % c == 0)
    start = [-4 * i % c for i in range(b)]; arrows = {(i, 'push', (i + 1) % b): moves for i in range(b)}; chains = []
    for k in range(2):
        line = [next(i for i in range(b) if start[i] == 0)]
        for u in range(length): start.append(-4 * (u + 1) % c); line.append(len(start) - 1)
        chains.append(line)
    start.append(-4 * (length + 1) % c); tip = len(start) - 1
    for line in chains:
        for a, v in zip(line, line[1:]): arrows[a, 'push', v] = moves - 1
        for v, a in zip(line[1:], line[2:] + [tip]): arrows[a, 'pull', v] = 1
    for k, line in enumerate(chains): arrows[line[-1], 'push', tip] = (moves + k) // 2
    lines = [f'word {word(s)}' for s in start] + [f'arrow {v} {way} {a} {n}' for (a, way, v), n in arrows.items()] + [f'extra {i} {heavier}' for i in range(b, len(start))]
    return '\n'.join(lines) + '\n', b, chains, tip
if __name__ == '__main__':
    moves, length, steps, seeds = map(int, sys.argv[1:5]); out = sys.argv[5]; made, b, chains, tip = text(moves, length, *map(int, sys.argv[6:7])); open(out + '.t', 'w').write(made)
    for seed in range(1, seeds + 1):
        said = subprocess.run([chain.EXE, 'build', '--timing', out + '.t', '--steps', str(steps), '--seed', str(seed), '-o', f'{out}_{seed}.flyer'], capture_output=True, text=True).stdout; m = re.search(r'loads \[([\d, ]+)\]', said)
        if not m: print(said[-200:]); break
        l = list(map(int, m[1].split(', '))); print(seed, 'back', l[:b], *('chain ' + ' '.join(str(l[s]) for s in line[1:]) for line in chains), 'tip', l[tip], '| PL without the back', max(l[b:]), flush=True)
