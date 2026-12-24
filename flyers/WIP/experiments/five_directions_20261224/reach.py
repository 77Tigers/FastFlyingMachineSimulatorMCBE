"""How far does a loop have to reach back? reach.py EXE   For every way in which one mmmmww segment moves another: how much further the block that it moves is than the glue with which it brings the piston, as x that is corrected for time
(every segment counted as if it moved evenly). Around a closed loop those steps and what the segments reach themselves add up to zero. So: reach of a loop = the sum of its steps."""
import subprocess, re, sys, tempfile, os, collections
exe = sys.argv[1]; NEAR = re.compile(r'Near \{ segment: (\d+), side: (\w+), dx: (-?\d+) \}'); C = 12; M = 4
word = lambda k: ''.join('10' if (s - k) % 6 < 4 else '00' for s in range(6))
# x at tick 0 plus the mean of what a segment has made over a cycle, less even speed: the same for all phases if they are the same shape at the same place in their own time
def mean(w): return sum(w[:t].count('1') - M * t / C for t in range(C)) / C
for j in range(1, 6):
    with tempfile.TemporaryDirectory() as d:
        f = os.path.join(d, 'a.t'); w = [word(0), word(j)]; free = '\n'.join(f'arrow {v} {k} {s}' for v, s in ((0, 1), (1, 0)) for k in ('push', 'pull')); others = [word(k) for k in range(1, 6) if k != j]
        open(f, 'w').write('\n'.join('word ' + x for x in w + others) + '\n'); said = subprocess.run([exe, 'spots', f], capture_output=True, text=True).stdout
    got = collections.defaultdict(set)
    for m in re.finditer(r'^\d+: (push|pull) 0 fires ([^,]*), contact (-?\d+), covers (.*)$', said, re.M):
        if ' or ' in m[2]: continue
        for s, side, dx in NEAR.findall(m[4]):
            if s == '1': got[m[1]].add((m[2], int(m[3]) - int(dx), 'beside' if side == 'true' else 'in lane'))
    # a loop is closed in time too: a source that runs 2j ticks later stands so much further back by itself
    shift = mean(w[0]) - mean(w[1])
    for k, some in sorted(got.items()):
        print(f'mover {2 * j:2} ticks later, {k}:', ', '.join(f'fires {t}: {side} {step + shift:+.2f}' for t, step, side in sorted(some)))
