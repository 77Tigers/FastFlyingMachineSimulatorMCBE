"""One chain in front that pulls every segment of a loop of pushes once (user, 25 Dec): how does its cost spread over longer loops?
shared_chain.py OUT SECONDS STEPS SEEDS DESIGN..   DESIGN: LOOPxCHAINxPUSHERS, like 6x3x2: a loop of 6 (3 per lap), a chain of 3, whose first segment is pushed by 2 segments of the loop.
3.33 bps, mmmmww only. Everybody is pushed by one that starts 4 ticks later and pulled, in the last slot, by one that starts 4 ticks earlier. SEEDS also draw who pulls whom: the pulls are spread evenly over the chain.
Prints per design the best and the middle: all above 14, blocks + pistons of the loop per segment and of the chain per segment."""
import sys, os, re, subprocess, time, random, statistics
from concurrent.futures import ThreadPoolExecutor
exe = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), *['..'] * 4, 'target/release/graph-construct.exe'))
def graph(loop, chain, pushers, seed):
    rng = random.Random(seed); phase = [(-2 * i) % 6 for i in range(loop)]; arrows = [(i, 'push', (i - 1) % loop, 3) for i in range(loop)]
    for j in range(chain):
        phase.append((-2 * (j + 1)) % 6); here = loop + j
        if j: arrows.append((here, 'push', here - 1, 4)); continue
        able = [s for s in range(loop) if phase[s] == 0]; able = [0] + rng.sample(able[1:], pushers - 1)
        for k, s in enumerate(able): arrows.append((here, 'push', s, 4 // pushers + (k < 4 % pushers)))
    given = [0] * len(phase)
    for v in rng.sample(range(loop), loop):
        able = [loop + j for j in range(chain) if phase[loop + j] == (phase[v] - 2) % 6]; low = min(given[s] for s in able); s = rng.choice([s for s in able if given[s] == low]); given[s] += 1; arrows.append((v, 'pull', s, 1))
    return '\n'.join(['word ' + ''.join('10' if (s - p) % 6 < 4 else '00' for s in range(6)) for p in phase] + [f'arrow {v} {k} {s} {n}' for v, k, s, n in arrows]) + '\n'
if __name__ == '__main__':
    out, seconds, steps, seeds = sys.argv[1], *map(int, sys.argv[2:5]); os.makedirs(out, exist_ok=True); end = time.time() + seconds
    def build(job):
        design, seed = job
        if time.time() > end: return None
        loop, chain, pushers = map(int, design.split('x')); p = f'{out}/{design}_{seed}'; open(p + '.t', 'w').write(graph(loop, chain, pushers, seed))
        said = subprocess.run([exe, 'build', '--timing', p + '.t', '--steps', str(steps), '--seed', str(seed), '-o', p + '.flyer'], capture_output=True, text=True); m = re.search(r'loads \[(.*?)\]', said.stdout)
        if not m: print(design, seed, (said.stdout or said.stderr).strip()[:120]); return None
        got = list(map(int, m[1].split(', '))); return design, sum(max(0, l - 14) for l in got), sum(got[:loop]) / loop, sum(got[loop:]) / chain, max(got), seed, got
    with ThreadPoolExecutor(int(os.environ.get('JOBS', 8))) as pool: got = [g for g in pool.map(build, [(d, s) for s in range(1, seeds + 1) for d in sys.argv[5:]]) if g]
    print('design | built | above 14 per lap: best, middle | loop, per segment: best, middle | chain, middle | best PL | the best one')
    for d in sys.argv[5:]:
        g = [x for x in got if x[0] == d]
        if g: laps = int(d.split('x')[0]) / 3; b = min(g, key=lambda x: x[1]); print(d, len(g), '|', f'{b[1] / laps:.1f} {statistics.median(x[1] for x in g) / laps:.1f}', '|', f'{min(x[2] for x in g):.1f} {statistics.median(x[2] for x in g):.1f}', '|', f'{statistics.median(x[3] for x in g):.1f}', '|', min(x[4] for x in g), '|', 'seed', b[5], *b[6])
