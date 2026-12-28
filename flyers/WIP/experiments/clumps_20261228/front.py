"""The user's idea: a front that takes only PUSHES pushes from the back and pulls it once. front.py EXE OUT LONG STEPS SEEDS JOBS. Segment 0 is the root: pulled by the first segment of its only chain, and by three that something outside moves. The first segment of the chain gets PUSHES pushes from the root, and the rest of its moves as pulls from the two segments in front of it.
Prints what the back brings for it, and the loads of the chain."""
import os, subprocess, sys; from concurrent.futures import ThreadPoolExecutor
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), *4 * ['..']); sys.path.append(os.path.join(ROOT, 'tools')); import graphs, next_step
exe, out, long, steps, seeds, jobs = os.path.abspath(sys.argv[1]), sys.argv[2], *map(int, sys.argv[3:]); w = '101010100000'; later = lambda by: w[-(by % 12):] + w[:-(by % 12)] if by % 12 else w; os.makedirs(out, exist_ok=True)
def chain(pushes):
    # Pulls by the next segment make move 4, by the one after that move 2.
    arrows = {(1, 'push', 0): pushes, (0, 'pull', 1): 1}
    if pushes < 4: arrows[1, 'pull', 2] = 1
    if pushes < 3: arrows[1, 'pull', 3] = 1
    for i in range(2, long + 1): arrows[i, 'push', i - 1] = 3 if i < long else 4; i < long and arrows.update({(i, 'pull', i + 1): 1})
    for k, lag in enumerate((2, 4, 6)): arrows[0, 'pull', long + 1 + k] = 1
    return [later(-4 * i) for i in range(long + 1)] + [later(lag) for lag in (2, 4, 6)], arrows
def build(job):
    pushes, seed = job; f = f'{out}/{long}_{pushes}_{seed}'; open(f + '.t', 'w').write(graphs.text(chain(pushes)) + ''.join(f'given {long + 1 + k}\n' for k in range(3)))
    return pushes, graphs.loads_in(subprocess.run([exe, 'build', '--timing', f + '.t', '--steps', str(steps), '--seed', str(seed), '--builders', '1', '-o', f + '.txt'], capture_output=True, text=True).stdout)
with ThreadPoolExecutor(jobs) as pool: got = [g for g in pool.map(build, [(p, s) for p in (2, 3, 4) for s in range(1, seeds + 1)]) if g[1]]
for p in (2, 3, 4):
    rows = sorted((l for q, l in got if q == p), key=lambda l: next_step.level(l[:long + 1])); print(p, 'pushes from the root,', len(rows), 'built;', 'lightest root', min((l[0] for l in rows), default=None), *(f'the root {l[0]}, the chain {l[1:long + 1]}, outside {l[long + 1:]}' for l in rows[:2]), sep='\n  ')
