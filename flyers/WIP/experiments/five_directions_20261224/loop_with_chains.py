"""A loop of pushes with a chain in front of every segment of it, whose first segments pull it (user, 25 Dec, from the 3 bps flyers): does a pull from the front make the loop lighter?
loop_with_chains.py OUT SECONDS STEPS SEEDS MOVES..   MOVES 3 (3 bps, loop of five), 4 (3.33 bps, loop of three) or 4x2 (3.33 bps, loop of six). PULLS: how many moves of every loop segment are pulls, by the first PULLS segments of its chain.
Everybody is pushed by a segment that starts 4 ticks later. Prints the loads of the loop and of the chains."""
import sys, os, re, subprocess, time
from concurrent.futures import ThreadPoolExecutor
exe = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), *['..'] * 4, 'target/release/graph-construct.exe'))
def graph(moves, pulls, length, twice=True):
    """Slots of 2 ticks: a cycle has moves + 2 of them. The loop comes first, then the chains."""
    c = moves + 2; loop = c if twice else c // 2; phase = [2 * i % c for i in range(loop)]; arrows = [(i, 'push', (i + 1) % loop, moves - pulls) for i in range(loop)]
    for i in range(loop):
        before = i
        for k in range(length):
            new = len(phase); phase.append((phase[before] - 2) % c); arrows.append((new, 'push', before, moves)); before = new
            if k < pulls: arrows.append((i, 'pull', new, 1))
    words = [''.join('10' if (s - p) % c < moves else '00' for s in range(c)) for p in phase]
    return loop, '\n'.join([f'word {w}' for w in words] + [f'arrow {v} {k} {s} {n}' for v, k, s, n in arrows if n]) + '\n'
if __name__ == '__main__':
    out, seconds, steps, seeds = sys.argv[1], *map(int, sys.argv[2:5]); os.makedirs(out, exist_ok=True); end = time.time() + seconds
    def build(job):
        size, pulls, length, seed = job; moves = int(size[0])
        if time.time() > end: return None
        loop, text = graph(moves, pulls, length, moves % 2 == 1 or size.endswith("x2")); p = f'{out}/m{size}_pulls{pulls}_chain{length}_{seed}'; open(p + '.t', 'w').write(text)
        said = subprocess.run([exe, 'build', '--timing', p + '.t', '--steps', str(steps), '--seed', str(seed), '-o', p + '.flyer'], capture_output=True, text=True); m = re.search(r'loads \[(.*?)\]', said.stdout)
        if not m: return job, 99, [], (said.stdout or said.stderr).strip()[:100]
        got = list(map(int, m[1].split(', '))); return job, sum(got[:loop]) / loop, got[:loop], got[loop:]
    jobs = [(m, p, l, s) for s in range(1, seeds + 1) for m in sys.argv[5:] for p, l in ((0, 0), (0, 1), (1, 1), (1, 2), (2, 2))]
    with ThreadPoolExecutor(int(os.environ.get('JOBS', 8))) as pool: got = [g for g in pool.map(build, jobs) if g]
    print(len(got), 'of', len(jobs), 'built; moves, pulls, chain, seed | average of the loop | loop | chains')
    for g in sorted(got, key=lambda g: (g[0][:3], g[1])): print(*g[0], '|', f'{g[1]:.1f}', '|', *g[2], '|', g[3])
